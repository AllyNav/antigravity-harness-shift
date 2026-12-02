#!/usr/bin/env python3
"""Antigravity Stop hook: enforces empirical verification gate for strict harnesses.

Safely bounded to at most 1 continuation per turn via `continuationActive`.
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
        print(json.dumps({"decision": "stop"}))
        return

    try:
        # Never loop on continuation, errors, cancellations, or non-idle runs.
        if payload.get("continuationActive"):
            print(json.dumps({"decision": "stop"}))
            return

        if payload.get("terminationReason") != "NO_TOOL_CALL":
            print(json.dumps({"decision": "stop"}))
            return

        if payload.get("fullyIdle") is False:
            print(json.dumps({"decision": "stop"}))
            return

        state = common.load_state()
        binding = common.resolve_active_binding(
            state,
            conversation_id=payload.get("conversationId"),
            workspace_paths=payload.get("workspacePaths"),
            cwd=payload.get("cwd"),
        )
        hid = common.normalize_id(str(binding.get("harness", "native")))
        if hid == "native" or binding.get("plan_mode"):
            print(json.dumps({"decision": "stop"}))
            return

        spec = common.resolve_harness_spec(hid, state)
        if not spec or spec.get("strictness") != "strict":
            print(json.dumps({"decision": "stop"}))
            return

        tkey = common.telemetry_key(payload.get("conversationId"), payload.get("cwd"))
        entry = state.get("telemetry", {}).get(tkey)
        if isinstance(entry, dict) and entry.get("dirty_since_verify"):
            files = entry.get("modified_files") or []
            sample = ", ".join(Path(f).name for f in files[-5:])
            reason = (
                f"[harness-shift:{hid} verification gate] Code files were modified "
                f"({sample}) with no subsequent test, lint, or typecheck command detected. "
                "Run the relevant verification command (and audit `git diff`) before finishing, "
                "or explicitly state why verification could not be executed."
            )
            print(json.dumps({"decision": "continue", "reason": reason}))
            return

        print(json.dumps({"decision": "stop"}))
    except Exception:
        print(json.dumps({"decision": "stop"}))


if __name__ == "__main__":
    main()
