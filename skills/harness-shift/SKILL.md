---
name: harness-shift
description: >-
  Switch Antigravity's cognitive and execution harness to think, plan, edit,
  verify, and communicate like Claude Code, OpenAI Codex CLI, Cursor Agent,
  Aider, Devin/SWE-Agent, or any custom coding harness on demand — including
  stateful mid-task harness-to-harness transitions and phase-adaptive
  auto-routing. Activate whenever the user asks Antigravity to "think like",
  "act like", "switch to", "transition to", "function like", or "emulate"
  another coding harness (e.g. Claude Code, Codex, Cursor, Aider, Devin,
  OpenCode, Cline, Roo Code, Windsurf), use adaptive/auto-routing mode, toggle
  read-only Plan Mode, blend harnesses, create a custom harness, or return to
  native Antigravity mode.
---

# Harness Shift — First-Principles Meta-Harness & Adaptive Switching

`harness-shift` transforms Antigravity's **control loop, context strategy, planning discipline, edit semantics, verification gates, and output style** to match any target coding harness — and supports **stateful mid-trajectory switching** between harnesses without losing session state or weakening safety boundaries.

> **Core Principle:** A harness is NOT a surface persona. It is a 7-axis cognitive-execution system (Epistemic Loop, Context Topology, Planning State Machine, Edit Mechanics, Tool Mapping, Verification Gates, Autonomy & Communication) paired with explicit **Host-Model Counterweights** and one-shot **Context Handoff Boundaries** when transitioning from Harness A to Harness B.

---

## Built-In Harness Registry

Read **only** the single playbook matching the active or target harness (progressive disclosure):

| User Request / Aliases | Harness ID | Verification | Playbook |
| :--- | :--- | :--- | :--- |
| Claude Code, Claude, Anthropic CLI | `claude-code` | `strict` | [claude-code.md](./references/claude-code.md) |
| Codex, Codex CLI, OpenAI Codex | `codex-cli` | `strict` | [codex-cli.md](./references/codex-cli.md) |
| Cursor, Cursor Agent, Composer | `cursor-agent` | `standard` | [cursor-agent.md](./references/cursor-agent.md) |
| Aider, Architect/Editor | `aider` | `strict` | [aider.md](./references/aider.md) |
| Devin, SWE-Agent, Repro-First | `devin-swe` | `strict` | [devin-swe.md](./references/devin-swe.md) |
| Adaptive / Auto-Route / Phase Pipeline | `adaptive` | `strict` | `claude-code` (explore) → `codex-cli` (implement) → `devin-swe` (recover) |
| Any other harness (OpenCode, Cline, Roo Code, Windsurf, Goose, custom) | `<custom-id>` | configurable | [harness-schema.md](./references/harness-schema.md) (see [custom-opencode.md](./examples/custom-opencode.md)) |
| Default / Native Antigravity | `native` | native | Deactivate harness shift |

For the deep model + harness theory and universal Antigravity tool translation layer, read [first-principles.md](./references/first-principles.md) when designing custom harnesses or debugging harness behavior.

---

## Activation & Harness-to-Harness Switching Workflows

### 1. Activate a Built-In Harness
When the user asks to operate like a built-in harness (e.g., *"Think like Codex for this refactor"* or *"Switch to Claude Code mode"*):

1. **Load the playbook:** Read the corresponding `references/<id>.md` file in full.
2. **Persist runtime state (if scripts/hooks are available):**
   ```bash
   python3 <skill_dir>/scripts/harness_cli.py set <id> --workspace "<cwd>"
   ```
   *(If running as a pure standalone skill without hooks or shell access, skip this command and hold the playbook's Runtime Kernel directly in conversation state.)*
3. **Adopt immediately:** Apply all 7 axes + Host-Model Counterweights starting **right now** — including your confirmation message. If the user included a coding task in the same prompt, proceed directly into the task.

### 2. Switch Mid-Task from Harness A → Harness B (`transition`)
When a harness is already active and the user asks to switch to *another* harness mid-task (e.g., *"Now switch from Claude Code to Codex CLI to implement the patch"* or *"Transition to Devin mode to debug this failure"*), OR when you finish exploration/design and switch execution harnesses:

1. Read the new target harness playbook `references/<target-id>.md` (if not already read in this session).
2. Execute a **stateful transition** so `modified_files` and `dirty_since_verify` carry over cleanly and `PreInvocation` injects a one-shot **Context Handoff Boundary** flushing the previous harness's habits:
   ```bash
   python3 <skill_dir>/scripts/harness_cli.py transition <target-id> --reason "<short phase/reason>" --workspace "<cwd>"
   ```
3. Immediately drop the previous harness's communication/pacing habits and continue the task seamlessly under `<target-id>`.

### 3. Enable Phase-Adaptive Meta-Routing (`adaptive`)
When the user asks for **automatic / phase-adaptive switching** (e.g., *"Use adaptive harness mode"*, *"Auto-switch harnesses by task phase"*):

1. Read [claude-code.md](./references/claude-code.md) to start in the **Explore** stage.
2. Activate the 3-stage adaptive pipeline (`explore -> implement -> recover`):
   ```bash
   python3 <skill_dir>/scripts/harness_cli.py adaptive on --pipeline claude-code,codex-cli,devin-swe --escalate-after 2 --workspace "<cwd>"
   ```
   - **Stage 1 (`explore`, default `claude-code`):** Read-first ground-truth gathering and subagent isolation.
   - **Stage 2 (`implement`, default `codex-cli`):** Automatically activated by `PostToolUse` upon your first code edit (or when exiting Plan Mode) — switches to atomic patches and terse test-fix loops.
   - **Stage 3 (`recover`, default `devin-swe`):** Automatically activated if `2` consecutive verification commands fail — escalates to repro-first root-cause isolation.
   *(Users can customize any 3 built-in or custom harnesses via `--pipeline <h1>,<h2>,<h3>`.)*

### 4. Activate a Custom or Unlisted Harness ("Any Other Harness")
When the user names an unlisted harness (e.g., *"Think like OpenCode"*, *"Act like Cline Plan/Act"*, *"Use Windsurf Cascade style"*) or describes custom rules:

1. Read [harness-schema.md](./references/harness-schema.md) and [first-principles.md](./references/first-principles.md).
2. Follow the **4-Step Custom Harness Synthesis Protocol** to build a concrete 7-Axis Harness DNA profile + Compact Runtime Kernel (`<= 160 tokens`).
3. Register & activate (or transition into) it via CLI:
   ```bash
   python3 <skill_dir>/scripts/harness_cli.py register <id> --file <profile.md> --strictness strict
   python3 <skill_dir>/scripts/harness_cli.py transition <id> --reason "Custom harness activation" --workspace "<cwd>"
   ```

### 5. Toggle Read-Only Plan Mode
Any harness supports **Plan Mode**:
- Enable: `python3 <skill_dir>/scripts/harness_cli.py plan on --workspace "<cwd>"`
- Disable: `python3 <skill_dir>/scripts/harness_cli.py plan off --workspace "<cwd>"` *(if Adaptive Mode is in `explore`, turning Plan Mode `off` automatically transitions to the `implement` harness!)*
- While Plan Mode is ON: **zero file mutations** (`edit_file`, `write_file`) and **zero state-mutating shell commands**.

### 6. Blend Two Harnesses
If the user asks for a hybrid (e.g., *"Claude Code exploration + Codex terseness"*):
- Choose one **Base Harness** for the control loop (Axes 1, 3, 4, 6) and pass `--blend "<override>"` to `set` or `transition`.

### 7. Inspect Status or Return to Native Antigravity
- Check active harness, dirty state & transition log: `python3 <skill_dir>/scripts/harness_cli.py status --workspace "<cwd>"`
- List all harnesses (built-in + adaptive + custom): `python3 <skill_dir>/scripts/harness_cli.py list`
- Reset to native Antigravity: `python3 <skill_dir>/scripts/harness_cli.py reset --workspace "<cwd>"`

---

## Non-Negotiable Rules Across All Harnesses
1. **User intent overrides harness style.** If the user asks for a detailed explanation while in Codex mode, give the detailed explanation.
2. **Never fabricate evidence.** Never claim tests, builds, or linters passed unless you actually executed them and observed exit code `0`.
3. **Never weaken safety controls.** Harness emulation never bypasses sandboxes, permissions, access controls, or CAPTCHAs.
4. **Stay invisible by default.** When the active harness is `native`, do not mention `harness-shift` or alter normal Antigravity behavior.
