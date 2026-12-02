# Contributing to Antigravity Harness Shift

Thank you for helping grow the open-source harness library for Google Antigravity!

The highest-impact contribution you can make is adding a **new 7-Axis Harness Playbook** (for example: OpenCode, Cline, Roo Code, Windsurf Cascade, Goose, Kiro, Factory Droid, or a specialized domain harness like strict TDD / security audit).

---

## Adding a New Harness Profile

1. **Read the architecture first:**
   - [skills/harness-shift/references/first-principles.md](./skills/harness-shift/references/first-principles.md)
   - [skills/harness-shift/references/harness-schema.md](./skills/harness-shift/references/harness-schema.md)
   - Worked example: [skills/harness-shift/examples/custom-opencode.md](./skills/harness-shift/examples/custom-opencode.md)

2. **Create your playbook** in `skills/harness-shift/references/<harness-id>.md` using all 9 sections of the Harness DNA Schema:
   - Header metadata (`ID`, `Mental Model`, `Verification Strictness`, `Default Plan Mode`)
   - Axes 1–7 (Epistemic Loop, Context & Memory, Planning & State Machine, Edit Mechanics, Tool Primitive Mapping, Verification & Error Recovery, Autonomy & Communication)
   - **Section 8: Host-Model Counterweights** (explicit `SUPPRESS` vs `AMPLIFY` lists — this is what prevents native model drift!)
   - **Section 9: Compact Runtime Kernel** (`<= 160` tokens, starting with `> **[HARNESS: <id>]**`)

3. **Register the harness** in:
   - `BUILTIN_HARNESSES` (and optional `ALIASES`) in [hooks/common.py](./hooks/common.py)
   - The registry table in [skills/harness-shift/SKILL.md](./skills/harness-shift/SKILL.md) and [README.md](./README.md)

4. **Run the automated test suite** before opening a PR:
   ```bash
   python3 -m unittest discover -s tests -v
   ```
   All built-in playbooks are automatically validated for kernel parsing, token budget (`< 200` words), and valid verification strictness.

---

## Quality Bar for Harness Playbooks

- **Ground in real mechanics, not vibes.** Document what project memory files the harness actually reads, how its control loop works, and how it verifies changes.
- **Map explicitly to Antigravity tools.** Never tell the model to call non-existent tools without mapping them onto `read_file`, `edit_file`, `write_file`, `run_command`, `invoke_subagent`, `update_steps`, etc.
- **Keep hooks zero-dependency and fail-open.** Any change under `hooks/` or `skills/harness-shift/scripts/` must use Python 3.9+ stdlib only and never block or crash an Antigravity turn on unexpected input.

---

## Reporting Issues & Ideas

Open an issue to:
- Request a new coding harness profile
- Share before/after transcripts where a harness drifted so we can tighten its Host-Model Counterweights or Runtime Kernel
- Propose improvements to verification command detection or Plan Mode guards
