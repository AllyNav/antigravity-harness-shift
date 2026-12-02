#!/usr/bin/env python3
"""Antigravity PreInvocation hook: injects compact Active Harness Kernel to prevent drift."""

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
        msg = common.build_runtime_injection(binding, state)
        if not msg:
            print("{}")
            return

        output = {
            "injectSteps": [
                {
                    "systemMessage": {
                        "systemMessage": msg,
                    }
                }
            ],
            "terminationBehavior": "",
        }
        print(json.dumps(output))
    except Exception:
        # Fail-open: never break an Antigravity turn on hook error.
        print("{}")


if __name__ == "__main__":
    main()
