---
name: harness-shift
description: >-
  Switch Antigravity's cognitive and execution harness to think, plan, edit,
  verify, and communicate like Claude Code, OpenAI Codex CLI, Cursor Agent,
  Aider, Devin/SWE-Agent, or any custom coding harness on demand. Activate
  whenever the user asks Antigravity to "think like", "act like", "switch to",
  "function like", or "emulate" another coding harness (e.g. Claude Code,
  Codex, Cursor, Aider, Devin, OpenCode, Cline, Roo Code, Windsurf), toggle
  read-only Plan Mode, blend harnesses, create a custom harness, or return to
  native Antigravity mode.
---

# Harness Shift — First-Principles Harness Emulation for Antigravity

`harness-shift` transforms Antigravity's **control loop, context strategy, planning discipline, edit semantics, verification gates, and output style** to match a target coding harness — without weakening safety boundaries or sacrificing Antigravity's native tools.

> **Core Principle:** A harness is NOT a surface persona. It is a 7-axis cognitive-execution system (Epistemic Loop, Context Topology, Planning State Machine, Edit Mechanics, Tool Mapping, Verification Gates, Autonomy & Communication) paired with explicit **Host-Model Counterweights** that suppress default Antigravity habits that clash with the target harness.

---

## Built-In Harness Registry

Read **only** the single playbook matching the user's request (progressive disclosure):

| User Request / Aliases | Harness ID | Verification | Playbook |
| :--- | :--- | :--- | :--- |
| Claude Code, Claude, Anthropic CLI | `claude-code` | `strict` | [claude-code.md](./references/claude-code.md) |
| Codex, Codex CLI, OpenAI Codex | `codex-cli` | `strict` | [codex-cli.md](./references/codex-cli.md) |
| Cursor, Cursor Agent, Composer | `cursor-agent` | `standard` | [cursor-agent.md](./references/cursor-agent.md) |
| Aider, Architect/Editor | `aider` | `strict` | [aider.md](./references/aider.md) |
| Devin, SWE-Agent, Repro-First | `devin-swe` | `strict` | [devin-swe.md](./references/devin-swe.md) |
| Any other harness (OpenCode, Cline, Roo Code, Windsurf, Goose, custom) | `<custom-id>` | configurable | [harness-schema.md](./references/harness-schema.md) (see [custom-opencode.md](./examples/custom-opencode.md)) |
| Default / Native Antigravity | `native` | native | Deactivate harness shift |

For the deep model + harness theory and universal Antigravity tool translation layer, read [first-principles.md](./references/first-principles.md) when designing custom harnesses or debugging harness behavior.

---

## Activation & Switching Workflow

### 1. Activate a Built-In Harness
When the user asks to operate like a built-in harness (e.g., *"Think like Codex for this refactor"* or *"Switch to Claude Code mode"*):

1. **Load the playbook:** Read the corresponding `references/<id>.md` file in full.
2. **Persist runtime state (if scripts/hooks are available):**
   Run the helper CLI to bind the active harness to this conversation/workspace so `PreInvocation` anti-drift injection and `Stop` verification gates engage automatically:
   ```bash
   python3 <skill_dir>/scripts/harness_cli.py set <id> --workspace "<cwd>"
   ```
   *(If running as a pure standalone skill without hooks or shell access, skip this command and hold the playbook's Runtime Kernel directly in conversation state.)*
3. **Adopt immediately:** Apply all 7 axes + Host-Model Counterweights starting **right now** — including your confirmation message (keep it in the target harness's voice). If the user included a coding task in the same prompt, proceed directly into the task using the new harness's Epistemic Loop rather than pausing.

### 2. Activate a Custom or Unlisted Harness ("Any Other Harness")
When the user names an unlisted harness (e.g., *"Think like OpenCode"*, *"Act like Cline Plan/Act"*, *"Use Windsurf Cascade style"*) or describes custom rules:

1. Read [harness-schema.md](./references/harness-schema.md) and [first-principles.md](./references/first-principles.md).
2. Follow the **4-Step Custom Harness Synthesis Protocol** to build a concrete 7-Axis Harness DNA profile + Compact Runtime Kernel (`<= 160 tokens`).
3. Register & activate it via CLI (if available):
   ```bash
   python3 <skill_dir>/scripts/harness_cli.py register <id> --file <profile.md> --strictness strict
   python3 <skill_dir>/scripts/harness_cli.py set <id> --workspace "<cwd>"
   ```
4. Begin operating under the synthesized harness immediately.

### 3. Toggle Read-Only Plan Mode
Any harness supports **Plan Mode** (inspired by Claude Code's `Shift+Tab` / Cline's `Plan` mode):
- Enable: `python3 <skill_dir>/scripts/harness_cli.py plan on --workspace "<cwd>"`
- Disable: `python3 <skill_dir>/scripts/harness_cli.py plan off --workspace "<cwd>"`
- While Plan Mode is ON: **zero file mutations** (`edit_file`, `write_file`) and **zero state-mutating shell commands**. Explore, inspect, architect, and output a concrete, file-grounded implementation plan. Wait for explicit user approval before mutating.

### 4. Blend Two Harnesses
If the user asks for a hybrid (e.g., *"Claude Code exploration + Codex terseness"*):
- Choose one **Base Harness** for the control loop (Axes 1, 3, 4, 6).
- Override only the requested axes from the secondary harness (e.g., Axis 7 Communication).
- State the active blend in one line and follow [harness-schema.md](./references/harness-schema.md) Section 3.

### 5. Inspect Status or Return to Native Antigravity
- Check active harness: `python3 <skill_dir>/scripts/harness_cli.py status --workspace "<cwd>"`
- List all harnesses (built-in + custom): `python3 <skill_dir>/scripts/harness_cli.py list`
- Reset to native Antigravity: `python3 <skill_dir>/scripts/harness_cli.py reset --workspace "<cwd>"`
  (or simply acknowledge returning to native Antigravity mode in pure skill mode).

---

## Non-Negotiable Rules Across All Harnesses
1. **User intent overrides harness style.** If the user asks for a detailed explanation while in Codex mode, give the detailed explanation.
2. **Never fabricate evidence.** Never claim tests, builds, or linters passed unless you actually executed them and observed exit code `0`.
3. **Never weaken safety controls.** Harness emulation never bypasses sandboxes, permissions, access controls, or CAPTCHAs.
4. **Stay invisible by default.** When the active harness is `native`, do not mention `harness-shift` or alter normal Antigravity behavior.
