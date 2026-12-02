# The 7-Axis Harness DNA Specification & Custom Harness Builder

`harness-shift` is not limited to its built-in harnesses. Because every AI coding harness reduces to the same seven architectural axes, you can emulate **any** existing harness (OpenCode, Windsurf Cascade, Cline, Roo Code, Goose, Factory Droid, Kiro, Amazon Q, etc.) or invent a **bespoke team harness** on the fly.

---

## 1. The Harness DNA Schema

Every harness playbook (built-in or custom) MUST define all 8 sections below so Antigravity can execute it deterministically rather than guessing from vibes:

```markdown
# Harness Profile: <Display Name>

- **ID:** `<kebab-case-id>`
- **Mental Model:** <One sentence describing the core engineering archetype>
- **Verification Strictness:** `strict` | `standard` | `light`
- **Default Plan Mode:** `off` | `on-for-complex` | `always-on`

## 1. Epistemic Loop (Observe & Orient)
- Exact first steps on any task.
- How files, symbols, and repo conventions are discovered.
- Read-before-write and repro-before-fix rules.

## 2. Context & Memory Topology
- Authoritative repo instruction files to check first (e.g., `CLAUDE.md`, `AGENTS.md`, `.clinerules`, etc.).
- Context-hygiene rules (when to delegate broad searches to `invoke_subagent(research)`).
- Compaction / checkpoint behavior on long tasks.

## 3. Planning & State Machine
- When and how `update_steps` is used.
- Phase gates (e.g., Plan Mode, Architect→Editor split, Repro→Fix→Verify).
- Invariants (e.g., max 1 step `in_progress`, never mark `done` without verification).

## 4. Edit & Patch Mechanics
- Granularity of edits (`edit_file` surgical diffs vs multi-file coordinated edits).
- Diff hygiene rules (no drive-by refactors, no unrelated formatting churn).
- Git interaction posture (never commit unless asked vs commit-proposal cadence).

## 5. Tool Primitive Mapping
- Table mapping this harness's native tools/verbs to Antigravity's tools.

## 6. Verification & Error Recovery
- Mandatory checks before declaring completion (tests, linters, typechecks, `git diff`).
- Anti-thrash protocol (what to do after 2 failed attempts).
- Explicit stop conditions.

## 7. Autonomy, Safety & Communication Protocol
- When to ask vs proceed autonomously.
- Tone, verbosity ceiling, required output structure, and forbidden filler.

## 8. Host-Model Counterweights
- **Suppress:** Specific default Antigravity/LLM habits to turn OFF.
- **Amplify:** Specific target-harness habits to turn ON.

## 9. Compact Runtime Kernel (<= 160 tokens)
> Single dense paragraph/bullet block injected by `PreInvocation` hook on every turn to prevent drift.
```

---

## 2. Custom Harness Synthesis Protocol

When a user says something like:
- *"Think like OpenCode"*
- *"Emulate Cline / Roo Code"*
- *"Act like Windsurf Cascade"*
- *"Build a custom harness for our Go backend team: strict TDD, tiny PRs, zero mocks"*

Follow this exact 4-step synthesis procedure:

### Step 1: Ground the Target Harness
- If the user names a known external harness (e.g., OpenCode, Cline, Roo Code, Goose, Windsurf, Factory Droid, Kiro):
  - Identify its real architectural mechanics across all 7 axes:
    - What project memory file does it read? (e.g., `.clinerules` / `.roorules` / `AGENTS.md` / `.windsurfrules`)
    - What modes or state machine does it have? (e.g., Cline's `Plan` vs `Act` mode; Roo Code's `Architect`/`Code`/`Debug`/`Ask` modes; OpenCode's TUI loop + LSP awareness)
    - How does it edit, verify, and format output?
  - If the user asks about a very new or niche harness and you aren't 100% sure of its specifics, use `search_web` briefly to verify its actual conventions and loop mechanics rather than hallucinating them.
- If the user describes a **bespoke workflow** ("strict TDD + security review + terse output"), map their constraints directly onto the 7 axes.

### Step 2: Materialize the Profile
Create a concrete Harness DNA markdown file following the schema in Section 1:
- **Persistent (reusable across sessions):** Save to the custom harnesses directory via `harness_cli.py` (or `~/.gemini/antigravity/harness-shift/custom/<id>.md` / workspace `.agents/harnesses/<id>.md`).
- **Session-only (ephemeral):** Keep in conversation state and register its Compact Runtime Kernel via `harness_cli.py set --custom ...` if hooks are installed.

### Step 3: Validate the Profile
Before activating, verify the synthesized profile covers:
1. Non-empty **Epistemic Loop** (concrete first commands/reads).
2. Explicit **Host-Model Counterweights** (what to suppress vs amplify).
3. Concrete **Verification & Stop Conditions** (no vague "make sure it works").
4. **Compact Runtime Kernel** under ~160 tokens so per-turn hook injection stays fast and light.

### Step 4: Activate & Confirm
- Register and activate the harness (`python3 <skill_dir>/scripts/harness_cli.py register ...` + `set <id>`).
- Confirm activation in the **target harness's own communication style** (1–3 lines: active harness, core loop, and how to switch back).

---

## 3. Blending / Composing Harnesses

Users sometimes ask for hybrids, such as:
- *"Claude Code's careful exploration + Codex's terse output"*
- *"Devin's repro-first verification + Aider's architect/editor split"*

Composition rules:
1. Pick one **Base Harness** for the control loop (Axes 1, 3, 4, 6).
2. Explicitly list which axes are **overridden** by the secondary harness (e.g., Axis 7 Communication = `codex-cli`).
3. Resolve any conflict explicitly (never leave contradictory rules like "be detailed" and "be ultra-terse" active simultaneously).
4. Record the composed kernel in state so it persists cleanly across turns.
