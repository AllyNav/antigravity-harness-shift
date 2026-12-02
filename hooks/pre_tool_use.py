#!/usr/bin/env python3
"""Optional Antigravity PreToolUse hook: enforces strict read-only Plan Mode.

Disabled by default in hooks.json because PreToolUse must return an explicit
decision. Enable `harness-shift-plan-mode-guard` in hooks.json only if you want
hard programmatic blocking of write_file / edit_file while Plan Mode is ON.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common  # noqa: E402


def main() -> None:
    try:
        raw = sys.stdin.read().strip()
        payload = json.loads(raw) if raw else {}
    except Exception:
        print(json.dumps({"decision": "ask", "reason": "Could not parse hook payload."}))
        return

    try:
        state = common.load_state()
        binding = common.resolve_active_binding(
            state,
            conversation_id=payload.get("conversationId"),
            workspace_paths=payload.get("workspacePaths"),
            cwd=payload.get("cwd"),
        )
        plan_mode = bool(binding.get("plan_mode", False))
        tool_call = payload.get("toolCall") or {}
        tool_name = str(tool_call.get("name", "")).lower()
        args = tool_call.get("args") or {}

        if plan_mode:
            if tool_name in ("write_file", "edit_file"):
                print(
                    json.dumps(
                        {
                            "decision": "deny",
                            "reason": (
                                "[harness-shift Plan Mode] File mutations are blocked while "
                                "Plan Mode is ON. Present your plan and wait for approval, "
                                "then turn Plan Mode off before editing."
                            ),
                        }
                    )
                )
                return

            if tool_name == "run_command":
                cmd = str(args.get("CommandLine", ""))
                if common.is_mutating_shell_command(cmd):
                    print(
                        json.dumps(
                            {
                                "decision": "deny",
                                "reason": (
                                    "[harness-shift Plan Mode] State-mutating shell commands "
                                    "are blocked while Plan Mode is ON."
                                ),
                            }
                        )
                    )
                    return

        print(json.dumps({"decision": "allow"}))
    except Exception:
        print(json.dumps({"decision": "ask", "reason": "Plan Mode guard fallback."}))


if __name__ == "__main__":
    main()
