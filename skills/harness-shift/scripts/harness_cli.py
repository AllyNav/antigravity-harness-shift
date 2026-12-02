#!/usr/bin/env python3
"""Zero-dependency CLI for managing Antigravity Harness Shift state & custom harnesses."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict

SCRIPT_PATH = Path(__file__).resolve()
REPO_ROOT = SCRIPT_PATH.parents[3]
HOOKS_DIR = REPO_ROOT / "hooks"
if HOOKS_DIR.is_dir():
    sys.path.insert(0, str(HOOKS_DIR))
else:
    # Fallback when installed standalone without plugin hooks directory
    sys.path.insert(0, str(SCRIPT_PATH.parent))

import common  # noqa: E402


def _target_scope(args: argparse.Namespace) -> str:
    if getattr(args, "conversation", None):
        return "conversation"
    if getattr(args, "global_scope", False):
        return "global"
    return "workspace"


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
            "id": "native",
            "display_name": "Native Antigravity",
            "strictness": "native",
            "source": "builtin",
        }
    )
    print(json.dumps({"harnesses": rows}, indent=2))
    return 0


def cmd_set(args: argparse.Namespace) -> int:
    state = common.load_state()
    hid = common.normalize_id(args.harness)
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

    scope = _target_scope(args)
    binding: Dict[str, Any] = {
        "harness": hid,
        "plan_mode": bool(args.plan),
        "updated_at": common.now_ts(),
    }
    if args.blend:
        binding["blend_note"] = args.blend.strip()

    if scope == "conversation":
        state["conversations"][args.conversation] = binding
        scope_key = args.conversation
    elif scope == "global":
        state["global"] = binding
        scope_key = "global"
    else:
        ws = common.canonical_path(args.workspace or ".")
        assert ws is not None
        state["workspaces"][ws] = binding
        scope_key = ws

    saved_path = common.save_state(state)
    print(
        json.dumps(
            {
                "ok": True,
                "scope": scope,
                "scope_key": scope_key,
                "harness": hid,
                "display_name": spec["display_name"],
                "strictness": spec["strictness"],
                "plan_mode": binding["plan_mode"],
                "state_file": str(saved_path),
            },
            indent=2,
        )
    )
    return 0


def cmd_plan(args: argparse.Namespace) -> int:
    state = common.load_state()
    scope = _target_scope(args)
    ws = common.canonical_path(args.workspace or ".") if scope == "workspace" else None

    if scope == "conversation":
        current = dict(
            state["conversations"].get(args.conversation)
            or {"harness": "native", "plan_mode": False}
        )
        current["plan_mode"] = args.mode == "on"
        current["updated_at"] = common.now_ts()
        state["conversations"][args.conversation] = current
    elif scope == "global":
        current = dict(state.get("global") or {"harness": "native", "plan_mode": False})
        current["plan_mode"] = args.mode == "on"
        current["updated_at"] = common.now_ts()
        state["global"] = current
    else:
        assert ws is not None
        current = dict(
            state["workspaces"].get(ws) or {"harness": "native", "plan_mode": False}
        )
        current["plan_mode"] = args.mode == "on"
        current["updated_at"] = common.now_ts()
        state["workspaces"][ws] = current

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
    hid = common.normalize_id(str(binding.get("harness", "native")))
    spec = common.resolve_harness_spec(hid, state)
    kernel = common.build_runtime_injection(binding, state)
    print(
        json.dumps(
            {
                "harness": hid,
                "display_name": spec["display_name"] if spec else hid,
                "strictness": spec["strictness"] if spec else "standard",
                "plan_mode": bool(binding.get("plan_mode", False)),
                "blend_note": binding.get("blend_note"),
                "kernel_preview": kernel or "(native Antigravity — no injection)",
            },
            indent=2,
        )
    )
    return 0


def cmd_reset(args: argparse.Namespace) -> int:
    state = common.load_state()
    scope = _target_scope(args)
    ws = common.canonical_path(args.workspace or ".")

    if scope == "conversation":
        state["conversations"].pop(args.conversation, None)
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
    if hid in ("native", "") or hid in common.BUILTIN_HARNESSES:
        print(
            json.dumps(
                {
                    "ok": False,
                    "error": f"Cannot overwrite built-in harness ID '{hid}'. Choose a custom ID.",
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
        description="Manage Antigravity Harness Shift active harness, Plan Mode, and custom harnesses.",
    )
    sub = p.add_subparsers(dest="command", required=True)

    p_list = sub.add_parser("list", help="List all built-in and custom harnesses")
    p_list.set_defaults(func=cmd_list)

    p_set = sub.add_parser("set", help="Activate a harness")
    p_set.add_argument("harness", help="Harness ID or alias (e.g. claude-code, codex, cursor, aider, devin, native)")
    p_set.add_argument("--plan", action="store_true", help="Also enable strict read-only Plan Mode")
    p_set.add_argument("--blend", help="Optional secondary axis override note for blended harnesses")
    _add_scope_flags(p_set)
    p_set.set_defaults(func=cmd_set)

    p_plan = sub.add_parser("plan", help="Toggle read-only Plan Mode")
    p_plan.add_argument("mode", choices=["on", "off"], help="Turn Plan Mode on or off")
    _add_scope_flags(p_plan)
    p_plan.set_defaults(func=cmd_plan)

    p_status = sub.add_parser("status", help="Inspect the active harness and runtime kernel")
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
