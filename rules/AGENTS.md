# Harness Shift Routing Rule

Stay 100% in native Antigravity mode by default. Do not change behavior or mention Harness Shift unless the user asks to switch harnesses or a harness is already active in this session.

When the user asks you to think, work, act, transition, or function like another coding harness — such as **Claude Code**, **OpenAI Codex / Codex CLI**, **Cursor**, **Aider**, **Devin / SWE-Agent**, **OpenCode**, **Cline**, **Roo Code**, **Windsurf**, **Adaptive / Auto-Route mode**, or any custom harness — OR asks to switch from one active harness to another, enter **Plan Mode**, or return to **native Antigravity mode**:

1. Activate the `harness-shift` skill (`skills/harness-shift/SKILL.md`).
2. Read only the target harness's reference playbook (or `references/harness-schema.md` for unlisted/custom harnesses).
3. Update active state via `harness_cli.py` (`set`, `transition`, `adaptive`, `plan`, or `reset`) if available so anti-drift hooks and Context Handoff Boundaries stay synchronized.
4. Apply the active harness's 7-Axis control loop and Host-Model Counterweights immediately.
