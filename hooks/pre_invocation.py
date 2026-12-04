#!/usr/bin/env python3
"""Antigravity PreInvocation hook: injects Active Harness Kernel & one-shot Handoff Boundary."""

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
        conv_id = payload.get("conversationId")
        cwd = payload.get("cwd")
        binding, scope, scope_key = common.resolve_active_binding_with_ref(
            state,
            conversation_id=conv_id,
            workspace_paths=payload.get("workspacePaths"),
            cwd=cwd,
        )
        tkey = common.telemetry_key(conv_id, cwd)
        telemetry_entry = state.get("telemetry", {}).get(tkey)

        msg = common.build_runtime_injection(binding, state, telemetry_entry)
        if not msg:
            print("{}")
            return

        # Consume one-shot Context Handoff Boundary after injecting it
        if isinstance(binding.get("pending_handoff"), dict) and scope != "none":
            binding = dict(binding)
            binding.pop("pending_handoff", None)
            binding["updated_at"] = common.now_ts()
            common.write_binding_to_state(state, scope, scope_key, binding)
            common.save_state(state)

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
