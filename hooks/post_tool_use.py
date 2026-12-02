#!/usr/bin/env python3
"""Antigravity PostToolUse hook: tracks code edits vs verification commands per session."""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common  # noqa: E402

NON_CODE_EXTENSIONS = {".md", ".txt", ".rst", ".svg", ".png", ".jpg", ".jpeg", ".webp"}


def _is_code_path(path_str: str) -> bool:
    if not path_str:
        return False
    p = Path(path_str)
    # Ignore artifact/scratch/state files
    parts_lower = {part.lower() for part in p.parts}
    if "brain" in parts_lower or "harness-shift" in str(p).lower():
        if p.name == "state.json":
            return False
    if p.suffix.lower() in NON_CODE_EXTENSIONS:
        return False
    return True


def main() -> None:
    try:
        raw = sys.stdin.read().strip()
        payload = json.loads(raw) if raw else {}
    except Exception:
        print("{}")
        return

    try:
        state = common.load_state()
        binding = common.resolve_active_binding(
            state,
            conversation_id=payload.get("conversationId"),
            workspace_paths=payload.get("workspacePaths"),
            cwd=payload.get("cwd"),
        )
        # Fast no-op when native Antigravity is active
        if common.normalize_id(str(binding.get("harness", "native"))) == "native":
            print("{}")
            return

        tool_call = payload.get("toolCall") or {}
        tool_name = str(tool_call.get("name", "")).lower()
        args = tool_call.get("args") or {}
        error = str(payload.get("error") or "").strip()

        tkey = common.telemetry_key(payload.get("conversationId"), payload.get("cwd"))
        entry = state.setdefault("telemetry", {}).get(
            tkey,
            {
                "dirty_since_verify": False,
                "modified_files": [],
                "last_verify_cmd": "",
                "updated_at": 0,
            },
        )

        changed = False
        if tool_name in ("edit_file", "write_file") and not error:
            target_path = str(args.get("Path", ""))
            if _is_code_path(target_path):
                entry["dirty_since_verify"] = True
                files = list(entry.get("modified_files", []))
                if target_path and target_path not in files:
                    files.append(target_path)
                entry["modified_files"] = files[-20:]
                changed = True

        elif tool_name == "run_command" and not error:
            cmd = str(args.get("CommandLine", ""))
            if common.is_verification_command(cmd):
                entry["dirty_since_verify"] = False
                entry["last_verify_cmd"] = cmd[:200]
                changed = True

        if changed:
            entry["updated_at"] = common.now_ts()
            state["telemetry"][tkey] = entry
            common.save_state(state)
    except Exception:
        pass

    print("{}")


if __name__ == "__main__":
    main()
