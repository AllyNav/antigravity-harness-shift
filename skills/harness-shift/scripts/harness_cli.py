#!/usr/bin/env python3
"""Zero-dependency CLI for managing Antigravity Harness Shift state, transitions & adaptive routing."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

SCRIPT_PATH = Path(__file__).resolve()
REPO_ROOT = SCRIPT_PATH.parents[3]
HOOKS_DIR = REPO_ROOT / "hooks"
if HOOKS_DIR.is_dir():
    sys.path.insert(0, str(HOOKS_DIR))
else:
    # Fallback when installed standalone without plugin hooks directory
    sys.path.insert(0, str(SCRIPT_PATH.parent))

import common  # noqa: E402


def _resolve_scope_target(args: argparse.Namespace) -> Tuple[str, Optional[str], Optional[str]]:
    """Return (scope_name, scope_key, canonical_ws)."""
    ws = common.canonical_path(getattr(args, "workspace", None) or ".")
    if getattr(args, "conversation", None):
        return "conversation", str(args.conversation), ws
    if getattr(args, "global_scope", False):
        return "global", "global", ws
    return "workspace", ws, ws


def _read_existing_scope_binding(
    state: Dict[str, Any], scope: str, scope_key: Optional[str], conv_id: Optional[str], ws: Optional[str]
) -> Dict[str, Any]:
    if scope == "conversation" and scope_key:
        b = state.get("conversations", {}).get(scope_key)
        if isinstance(b, dict):
            return dict(b)
    elif scope == "global":
        b = state.get("global")
        if isinstance(b, dict):
            return dict(b)
    elif scope == "workspace" and scope_key:
        b = state.get("workspaces", {}).get(scope_key)
        if isinstance(b, dict):
            return dict(b)
    return dict(common.resolve_active_binding(state, conversation_id=conv_id, workspace_paths=[ws] if ws else None, cwd=ws))


def _parse_pipeline(raw: Optional[str], state: Dict[str, Any]) -> Tuple[Optional[List[str]], Optional[str]]:
    if not raw:
        return list(common.DEFAULT_ADAPTIVE_PIPELINE), None
    parts = [common.normalize_id(p) for p in raw.split(",") if p.strip()]
    if len(parts) != 3:
        return None, "Pipeline must specify exactly 3 comma-separated harnesses: explore,implement,recover"
    for hid in parts:
        if hid == "native" or not common.resolve_harness_spec(hid, state):
            return None, f"Unknown harness '{hid}' in adaptive pipeline."
    return parts, None


def cmd_list(_args: argparse.Namespace) -> int:
    state = common.load_state()
    rows = []
    for hid, meta in sorted(common.BUILTIN_HARNESSES.items()):
        spec = common.resolve_harness_spec(hid, state)
        rows.append(
            {
                "id": hid,
                "display_name": meta["display_name"],
                "strictness": spec["strictness"] if spec else meta["strictness"],
                "source": "builtin",
            }
        )
    for hid, meta in sorted(state.get("custom_harnesses", {}).items()):
        rows.append(
            {
                "id": hid,
                "display_name": meta.get("display_name", hid),
                "strictness": meta.get("strictness", "standard"),
                "source": "custom",
            }
        )
    rows.append(
        {
            "id": "adaptive",
            "display_name": "Phase-Adaptive Meta-Harness (claude-code -> codex-cli -> devin-swe)",
            "strictness": "strict",
            "source": "meta",
        }
    )
    rows.append(
        {
            "id": "native",
            "display_name": "Native Antigravity",
            "strictness": "native",
            "source": "builtin",
        }
    )
    print(json.dumps({"harnesses": rows}, indent=2))
    return 0


def cmd_set(args: argparse.Namespace) -> int:
    hid = common.normalize_id(args.harness)
    if hid == "adaptive":
        # Delegate `set adaptive` seamlessly to `adaptive on`
        adaptive_ns = argparse.Namespace(
            mode="on",
            pipeline=None,
            escalate_after=2,
            workspace=getattr(args, "workspace", None),
            conversation=getattr(args, "conversation", None),
            global_scope=getattr(args, "global_scope", False),
        )
        return cmd_adaptive(adaptive_ns)

    state = common.load_state()
    spec = common.resolve_harness_spec(hid, state)
    if not spec:
        print(
            json.dumps(
                {
                    "ok": False,
                    "error": f"Unknown harness '{args.harness}'. Run `list` or `register` it first.",
                }
            ),
            file=sys.stderr,
        )
        return 1

    scope, scope_key, ws = _resolve_scope_target(args)
    prev_binding = _read_existing_scope_binding(
        state, scope, scope_key, getattr(args, "conversation", None), ws
    )
    prev_hid = common.normalize_id(str(prev_binding.get("harness", "native")))
    tkey = common.telemetry_key(getattr(args, "conversation", None), ws)

    binding: Dict[str, Any] = {
        "harness": hid,
        "plan_mode": bool(args.plan),
        "updated_at": common.now_ts(),
    }
    if args.blend:
        binding["blend_note"] = args.blend.strip()

    transitioned_from: Optional[str] = None
    if prev_hid not in ("native", "", hid) and hid != "native":
        common.record_transition(
            state,
            binding,
            tkey,
            from_harness=prev_hid,
            to_harness=hid,
            reason="Manual mid-session harness switch",
        )
        transitioned_from = prev_hid

    common.write_binding_to_state(state, scope, scope_key, binding)
    saved_path = common.save_state(state)
    out: Dict[str, Any] = {
        "ok": True,
        "scope": scope,
        "scope_key": scope_key,
        "harness": hid,
        "display_name": spec["display_name"],
        "strictness": spec["strictness"],
        "plan_mode": binding["plan_mode"],
        "state_file": str(saved_path),
    }
    if transitioned_from:
        out["transitioned_from"] = transitioned_from
    print(json.dumps(out, indent=2))
    return 0


def cmd_transition(args: argparse.Namespace) -> int:
    """Explicit stateful mid-trajectory transition from current harness -> target harness."""
    state = common.load_state()
    to_hid = common.normalize_id(args.target)
    if to_hid == "adaptive":
        return cmd_set(
            argparse.Namespace(
                harness="adaptive",
                plan=args.plan,
                blend=args.blend,
                workspace=args.workspace,
                conversation=args.conversation,
                global_scope=args.global_scope,
            )
        )

    spec = common.resolve_harness_spec(to_hid, state)
    if not spec:
        print(
            json.dumps(
                {
                    "ok": False,
                    "error": f"Unknown target harness '{args.target}'. Run `list` or `register` first.",
                }
            ),
            file=sys.stderr,
        )
        return 1

    scope, scope_key, ws = _resolve_scope_target(args)
    current = _read_existing_scope_binding(state, scope, scope_key, args.conversation, ws)
    from_hid = common.normalize_id(str(current.get("harness", "native")))
    tkey = common.telemetry_key(args.conversation, ws)
    entry = common.ensure_telemetry_entry(state, tkey)

    binding: Dict[str, Any] = dict(current)
    binding["harness"] = to_hid
    if args.plan is not None:
        binding["plan_mode"] = bool(args.plan)
    if args.blend:
        binding["blend_note"] = args.blend.strip()
    elif "blend_note" in binding and not args.keep_blend:
        binding.pop("blend_note", None)

    # Disable automatic stage overriding if user manually transitions unless --keep-adaptive
    if not args.keep_adaptive and "adaptive" in binding:
        binding.pop("adaptive", None)

    reason = (args.reason or f"Mid-task handoff from {from_hid} to {to_hid}").strip()
    handoff = common.record_transition(
        state,
        binding,
        tkey,
        from_harness=from_hid,
        to_harness=to_hid,
        reason=reason,
    )

    common.write_binding_to_state(state, scope, scope_key, binding)
    saved_path = common.save_state(state)
    print(
        json.dumps(
            {
                "ok": True,
                "scope": scope,
                "scope_key": scope_key,
                "from_harness": from_hid,
                "to_harness": to_hid,
                "display_name": spec["display_name"],
                "strictness": spec["strictness"],
                "reason": reason,
                "carried_modified_files": entry.get("modified_files", []),
                "dirty_since_verify": bool(entry.get("dirty_since_verify", False)),
                "handoff_preview": common.format_handoff_boundary(handoff, entry),
                "state_file": str(saved_path),
            },
            indent=2,
        )
    )
    return 0


def cmd_adaptive(args: argparse.Namespace) -> int:
    """Enable or disable Phase-Adaptive Meta-Routing (explore -> implement -> recover)."""
    state = common.load_state()
    scope, scope_key, ws = _resolve_scope_target(args)
    current = _read_existing_scope_binding(state, scope, scope_key, args.conversation, ws)
    prev_hid = common.normalize_id(str(current.get("harness", "native")))
    tkey = common.telemetry_key(args.conversation, ws)

    if args.mode == "off":
        current.pop("adaptive", None)
        current["updated_at"] = common.now_ts()
        common.write_binding_to_state(state, scope, scope_key, current)
        saved_path = common.save_state(state)
        print(
            json.dumps(
                {
                    "ok": True,
                    "scope": scope,
                    "adaptive": False,
                    "harness": current.get("harness", "native"),
                    "state_file": str(saved_path),
                },
                indent=2,
            )
        )
        return 0

    pipeline, err = _parse_pipeline(args.pipeline, state)
    if err or not pipeline:
        print(json.dumps({"ok": False, "error": err}), file=sys.stderr)
        return 1

    explore_h = pipeline[0]
    escalate_after = max(1, int(args.escalate_after))
    binding: Dict[str, Any] = dict(current)
    binding["harness"] = explore_h
    binding["adaptive"] = {
        "enabled": True,
        "stage": "explore",
        "pipeline": pipeline,
        "escalate_after": escalate_after,
    }
    binding["updated_at"] = common.now_ts()

    if prev_hid not in ("native", "", explore_h):
        common.record_transition(
            state,
            binding,
            tkey,
            from_harness=prev_hid,
            to_harness=explore_h,
            reason="Activated Phase-Adaptive Meta-Harness (explore stage)",
        )

    common.write_binding_to_state(state, scope, scope_key, binding)
    saved_path = common.save_state(state)
    print(
        json.dumps(
            {
                "ok": True,
                "scope": scope,
                "scope_key": scope_key,
                "adaptive": True,
                "stage": "explore",
                "active_harness": explore_h,
                "pipeline": pipeline,
                "escalate_after": escalate_after,
                "state_file": str(saved_path),
            },
            indent=2,
        )
    )
    return 0


def cmd_plan(args: argparse.Namespace) -> int:
    state = common.load_state()
    scope, scope_key, ws = _resolve_scope_target(args)
    current = _read_existing_scope_binding(state, scope, scope_key, args.conversation, ws)
    current.setdefault("harness", "native")
    current["plan_mode"] = args.mode == "on"
    current["updated_at"] = common.now_ts()

    # If exiting Plan Mode while in Adaptive explore stage, advance cleanly to implement stage
    adaptive_cfg = current.get("adaptive")
    if (
        args.mode == "off"
        and isinstance(adaptive_cfg, dict)
        and adaptive_cfg.get("enabled")
        and adaptive_cfg.get("stage") == "explore"
    ):
        pipeline = list(adaptive_cfg.get("pipeline") or common.DEFAULT_ADAPTIVE_PIPELINE)
        implement_h = common.normalize_id(pipeline[1])
        prev_hid = common.normalize_id(str(current.get("harness", "native")))
        adaptive_next = dict(adaptive_cfg)
        adaptive_next["stage"] = "implement"
        current["adaptive"] = adaptive_next
        if prev_hid != implement_h:
            tkey = common.telemetry_key(args.conversation, ws)
            common.record_transition(
                state,
                current,
                tkey,
                from_harness=prev_hid,
                to_harness=implement_h,
                reason="Exited Plan Mode -> advancing adaptive pipeline to implementation phase",
            )

    common.write_binding_to_state(state, scope, scope_key, current)
    saved_path = common.save_state(state)
    print(
        json.dumps(
            {
                "ok": True,
                "scope": scope,
                "harness": current["harness"],
                "plan_mode": current["plan_mode"],
                "state_file": str(saved_path),
            },
            indent=2,
        )
    )
    return 0


def cmd_status(args: argparse.Namespace) -> int:
    state = common.load_state()
    ws = common.canonical_path(args.workspace or ".")
    binding = common.resolve_active_binding(
        state,
        conversation_id=args.conversation,
        workspace_paths=[ws] if ws else None,
        cwd=ws,
    )
    tkey = common.telemetry_key(args.conversation, ws)
    telemetry_entry = state.get("telemetry", {}).get(tkey) or {}
    hid = common.normalize_id(str(binding.get("harness", "native")))
    spec = common.resolve_harness_spec(hid, state)
    kernel = common.build_runtime_injection(binding, state, telemetry_entry)
    print(
        json.dumps(
            {
                "harness": hid,
                "display_name": spec["display_name"] if spec else hid,
                "strictness": spec["strictness"] if spec else "standard",
                "plan_mode": bool(binding.get("plan_mode", False)),
                "blend_note": binding.get("blend_note"),
                "adaptive": binding.get("adaptive"),
                "pending_handoff": binding.get("pending_handoff"),
                "dirty_since_verify": bool(telemetry_entry.get("dirty_since_verify", False)),
                "modified_files": telemetry_entry.get("modified_files", []),
                "transitions": telemetry_entry.get("transitions", []),
                "kernel_preview": kernel or "(native Antigravity — no injection)",
            },
            indent=2,
        )
    )
    return 0


def cmd_reset(args: argparse.Namespace) -> int:
    state = common.load_state()
    scope, scope_key, ws = _resolve_scope_target(args)

    if scope == "conversation" and scope_key:
        state["conversations"].pop(scope_key, None)
    elif scope == "global":
        state["global"] = None
    else:
        if ws:
            state["workspaces"].pop(ws, None)

    tkey = common.telemetry_key(args.conversation, ws)
    state["telemetry"].pop(tkey, None)

    saved_path = common.save_state(state)
    print(
        json.dumps(
            {
                "ok": True,
                "scope": scope,
                "harness": "native",
                "plan_mode": False,
                "state_file": str(saved_path),
            },
            indent=2,
        )
    )
    return 0


def cmd_register(args: argparse.Namespace) -> int:
    state = common.load_state()
    hid = common.normalize_id(args.id)
    if hid in ("native", "adaptive", "") or hid in common.BUILTIN_HARNESSES:
        print(
            json.dumps(
                {
                    "ok": False,
                    "error": f"Cannot overwrite reserved/built-in harness ID '{hid}'. Choose a custom ID.",
                }
            ),
            file=sys.stderr,
        )
        return 1

    kernel = (args.kernel or "").strip()
    strictness = args.strictness
    file_path_str = None

    if args.file:
        fp = Path(args.file).expanduser().resolve()
        if not fp.is_file():
            print(
                json.dumps({"ok": False, "error": f"Profile file not found: {fp}"}),
                file=sys.stderr,
            )
            return 1
        extracted_kernel, extracted_strict = common.extract_kernel_from_markdown(fp)
        if not kernel and extracted_kernel:
            kernel = extracted_kernel
        if not strictness and extracted_strict:
            strictness = extracted_strict
        file_path_str = str(fp)

    if not kernel:
        print(
            json.dumps(
                {
                    "ok": False,
                    "error": "Provide --kernel or a markdown --file with a `## 9. Compact Runtime Kernel` section.",
                }
            ),
            file=sys.stderr,
        )
        return 1

    state["custom_harnesses"][hid] = {
        "display_name": args.name or hid,
        "strictness": strictness or "standard",
        "kernel": kernel,
        "file": file_path_str,
        "updated_at": common.now_ts(),
    }
    saved_path = common.save_state(state)
    print(
        json.dumps(
            {
                "ok": True,
                "registered": hid,
                "display_name": state["custom_harnesses"][hid]["display_name"],
                "strictness": state["custom_harnesses"][hid]["strictness"],
                "state_file": str(saved_path),
            },
            indent=2,
        )
    )
    return 0


def cmd_unregister(args: argparse.Namespace) -> int:
    state = common.load_state()
    hid = common.normalize_id(args.id)
    removed = state["custom_harnesses"].pop(hid, None)
    if removed is None:
        print(
            json.dumps({"ok": False, "error": f"Custom harness '{hid}' not found."}),
            file=sys.stderr,
        )
        return 1
    saved_path = common.save_state(state)
    print(json.dumps({"ok": True, "unregistered": hid, "state_file": str(saved_path)}, indent=2))
    return 0


def _add_scope_flags(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--workspace", help="Workspace directory path (default: current directory)")
    parser.add_argument("--conversation", help="Scope strictly to a specific Antigravity conversationId")
    parser.add_argument(
        "--global",
        dest="global_scope",
        action="store_true",
        help="Apply as machine-wide default across workspaces",
    )


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="harness_cli.py",
        description="Manage Antigravity Harness Shift active harness, mid-task transitions, adaptive routing, Plan Mode, and custom harnesses.",
    )
    sub = p.add_subparsers(dest="command", required=True)

    p_list = sub.add_parser("list", help="List all built-in, adaptive, and custom harnesses")
    p_list.set_defaults(func=cmd_list)

    p_set = sub.add_parser("set", help="Activate a harness (or 'adaptive')")
    p_set.add_argument(
        "harness",
        help="Harness ID or alias (e.g. claude-code, codex, cursor, aider, devin, adaptive, native)",
    )
    p_set.add_argument("--plan", action="store_true", help="Also enable strict read-only Plan Mode")
    p_set.add_argument("--blend", help="Optional secondary axis override note for blended harnesses")
    _add_scope_flags(p_set)
    p_set.set_defaults(func=cmd_set)

    p_trans = sub.add_parser(
        "transition",
        help="Statefully switch mid-task from the active harness to another harness with a Context Handoff Boundary",
    )
    p_trans.add_argument("target", help="Target harness ID or alias to switch into")
    p_trans.add_argument("--reason", help="Why the transition is occurring (logged & injected once)")
    p_trans.add_argument(
        "--plan",
        dest="plan",
        action="store_true",
        default=None,
        help="Enable Plan Mode on transition",
    )
    p_trans.add_argument("--blend", help="Optional blend override for target harness")
    p_trans.add_argument("--keep-blend", action="store_true", help="Preserve previous blend_note")
    p_trans.add_argument("--keep-adaptive", action="store_true", help="Keep adaptive pipeline active")
    _add_scope_flags(p_trans)
    p_trans.set_defaults(func=cmd_transition)

    p_adapt = sub.add_parser(
        "adaptive",
        help="Enable/disable Phase-Adaptive Meta-Routing (explore -> implement -> recover)",
    )
    p_adapt.add_argument("mode", choices=["on", "off"], help="Turn adaptive routing on or off")
    p_adapt.add_argument(
        "--pipeline",
        default=None,
        help="Comma-separated 3-stage pipeline: explore,implement,recover (default: claude-code,codex-cli,devin-swe)",
    )
    p_adapt.add_argument(
        "--escalate-after",
        type=int,
        default=2,
        help="Consecutive verification failures before escalating to recover harness (default: 2)",
    )
    _add_scope_flags(p_adapt)
    p_adapt.set_defaults(func=cmd_adaptive)

    p_plan = sub.add_parser("plan", help="Toggle read-only Plan Mode")
    p_plan.add_argument("mode", choices=["on", "off"], help="Turn Plan Mode on or off")
    _add_scope_flags(p_plan)
    p_plan.set_defaults(func=cmd_plan)

    p_status = sub.add_parser("status", help="Inspect active harness, handoff state, and transitions")
    _add_scope_flags(p_status)
    p_status.set_defaults(func=cmd_status)

    p_reset = sub.add_parser("reset", help="Return to native Antigravity mode")
    _add_scope_flags(p_reset)
    p_reset.set_defaults(func=cmd_reset)

    p_reg = sub.add_parser("register", help="Register a custom 7-Axis harness profile")
    p_reg.add_argument("id", help="Unique kebab-case ID (e.g. opencode, cline, windsurf)")
    p_reg.add_argument("--name", help="Human-readable display name")
    p_reg.add_argument("--file", help="Path to markdown playbook containing a Compact Runtime Kernel")
    p_reg.add_argument("--kernel", help="Inline Compact Runtime Kernel (<= 160 tokens)")
    p_reg.add_argument(
        "--strictness",
        choices=["strict", "standard", "light"],
        help="Verification strictness for Stop hook",
    )
    p_reg.set_defaults(func=cmd_register)

    p_unreg = sub.add_parser("unregister", help="Remove a registered custom harness")
    p_unreg.add_argument("id", help="Custom harness ID to remove")
    p_unreg.set_defaults(func=cmd_unregister)

    return p


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
