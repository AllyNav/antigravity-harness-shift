# First Principles of Agent Harnesses

Why does the *same* coding task produce radically different behavior in **Claude Code**, **OpenAI Codex CLI**, **Cursor Agent**, **Aider**, **Devin**, and **Antigravity** — even when underlying models have similar raw coding benchmarks?

Because an AI coding agent is **not a model**. It is a **three-layer cognitive-execution system**:

1. **Layer 1 — Base Model Inductive Biases** (how a model family naturally reasons, narrates, plans, edits, and stops).
2. **Layer 2 — The Agent Harness** (the control loop, context topology, tool affordances, edit semantics, state machine, and verification gates wrapped around the model).
3. **Layer 3 — Runtime Reinforcement** (hooks, state persistence, and loop invariants that prevent behavior from decaying over long multi-turn trajectories).

Most naive "act like X" prompts fail because they only mimic **surface style** ("be concise like Codex") while ignoring **Layers 1–3**. After 6 tool calls, the host model snaps back to its native habits.

`harness-shift` solves this from the bottom up.

---

## 1. How Models Actually Work Inside a Harness

Every frontier coding model runs an autoregressive token-generation loop over a growing trajectory:

```text
[System Prompt + Rules + Skill Metadata]
  + [Conversation History + Past Tool Calls + Tool Outputs]
  + [Latest Observation]
  ──────────────────────────────────────────────────────────▶ Next Reasoning + Tool Call(s) or Final Answer
```

Five fundamental mechanics govern how any model behaves inside this loop:

### 1.1 Tool Affordances Shape Cognition
A model thinks *through* the tools it is given:
- Give a model `Glob`, `Grep`, `Read`, `Edit`, `Bash`, `TodoWrite`, and an isolated `Explore` subagent (Claude Code), and its cognition organizes around **incremental discovery, surgical exact-string edits, and protecting the main context window**.
- Give a model `shell_command`, `apply_patch`, and `update_plan` (Codex CLI), and its cognition organizes around **fast batch shell inspection, atomic unified diffs, terse plan transitions, and tight test-fix loops**.
- Give a model a **Repo Map** plus a two-model **Architect → Editor** split and automatic `git commit` (Aider), and its cognition organizes around **structural graph awareness, clean separation of design from mechanical diffing, and atomic git history**.
- Give a model rich artifacts, multi-step checklists, browser/image subagents, and workflow orchestration (Antigravity), and its cognition naturally leans toward **thorough documentation, structured artifacts, and proactive planning**.

**Implication:** To make Antigravity think like another harness, we must explicitly **map the target harness's tool semantics onto Antigravity's native tools** AND prescribe the exact cadence in which those tools are invoked.

### 1.2 Host-Model Counterweights (Suppressing Native Priors)
When Model A runs inside Harness B's specification, Model A's native priors constantly pull it back:
- **Verbosity prior:** Helpful assistants naturally narrate every step ("Great! Let me now inspect..."). Codex CLI suppresses narration almost completely until a milestone or completion.
- **Artifact / Essay prior:** Antigravity naturally reaches for detailed markdown reports or rich plans. CLI-native harnesses (Claude Code, Codex) prefer terse, scannable terminal output unless the user explicitly asks for a document.
- **Premature-edit prior:** Models often jump to editing after reading 1 file. Claude Code and Devin enforce read-before-write and repro-before-fix gates.
- **Over-refactoring prior:** Models like to "clean up" neighboring code while fixing a bug. Claude Code, Codex, and Cursor strictly forbid unrequested drive-by edits.
- **Plausible-completion prior:** Models naturally declare victory when code *looks* right. Strong harnesses require **empirical exit-code verification** (tests, typechecks, linters, diff review) before stopping.

Every harness playbook in `harness-shift` therefore contains an explicit **Host-Model Counterweight Table**: *what default Antigravity habits to suppress*, and *what target-harness habits to amplify*.

### 1.3 Context Entropy & Attention Decay ("Persona Drift")
In a 30-turn coding session, tool outputs (stack traces, file contents, `git diff`, test logs) quickly account for >90% of the context window. Instructions read on turn 1 lose relative attention weight by turn 15.

Real harnesses counteract context entropy through three mechanisms:
1. **Context Hygiene / Offloading:** Broad codebase searches run inside disposable subagents (`invoke_subagent(TypeName="research")`) so raw grep noise never pollutes the main thread.
2. **Externalized State Machines:** Plans (`update_steps`) and scratchpads live outside ephemeral prose so the agent always sees its exact current state.
3. **Turn-Level Reinforcement (Hooks):** When installed as a plugin, `harness-shift`'s `PreInvocation` hook injects a compact (~120-token) **Active Harness Kernel** before each model call, anchoring the loop invariants at the freshest edge of the context window.

### 1.4 Verification Is a Loop Invariant, Not a Suggestion
The single biggest reliability gap between toy agents and top coding harnesses is **closed-loop empirical verification**:
- **Open-loop agent:** Guess → Edit → Claim success.
- **Closed-loop harness:** Inspect → Hypothesize → Edit → Execute verifier (test/build/lint/repro) → Inspect exit code & diff → Repeat until green or blocked.

When hooks are enabled, `harness-shift`'s `Stop` hook tracks whether files were modified without a subsequent verification command and (once per turn, guarded by `continuationActive`) nudges the agent to verify before terminating.

### 1.5 Separation of Modes Prevents Irreversible Mistakes
Top harnesses separate **epistemic work** (understanding, designing, planning) from **mutating work** (editing files, running state-changing commands):
- Claude Code: **Plan Mode** (strict read-only exploration → concrete plan → explicit approval → execution).
- Aider: **Architect / Editor split** (high-level design reasoning first → mechanical patch generation second).
- Devin: **Repro-First** (prove the bug with an automated failing reproduction before touching production code).

---

## 2. The 7-Axis Harness DNA Model

Every coding harness — existing or future — can be decomposed completely along seven orthogonal axes:

| Axis | Core Question | What It Controls |
| :--- | :--- | :--- |
| **1. Epistemic Loop** | How does it gather ground truth before acting? | Search order, read-before-write rules, repro-first vs inspect-first, subagent offloading. |
| **2. Context & Memory** | What project files & memory rules govern it? | Discovery order (`CLAUDE.md`, `AGENTS.md`, `.cursor/rules`, `git log`), context-window hygiene, compaction rules. |
| **3. Planning & State Machine** | How does it represent and transition through work? | Plan Mode gates, checklist invariants (`update_steps`), Architect/Editor phases, hypothesis logs. |
| **4. Edit & Patch Mechanics** | How does it mutate code? | Minimal surgical edits vs unified-patch mindset vs atomic commit-per-step, strict diff hygiene. |
| **5. Tool Primitive Mapping** | How do its native tools map onto Antigravity? | Exact translation table from target harness tools to `read_file`, `edit_file`, `run_command`, `invoke_subagent`, etc. |
| **6. Verification & Recovery** | What proves "done", and what happens on failure? | Mandatory test/lint/diff checks, anti-thrash retry limits (root-cause after 2 failures), stop gates. |
| **7. Autonomy & Communication** | When does it ask vs act, and how does it talk? | Risk boundaries, destructive-action confirmations, prose density, citation & evidence format. |

---

## 3. Side-by-Side Comparison of Built-In Harnesses

| Dimension | Claude Code | OpenAI Codex CLI | Cursor Agent | Aider | Devin / SWE-Agent |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Mental Model** | Careful senior peer engineer in your terminal | Autonomous patch engine inside a sandbox | Fast IDE-native multi-file surgeon | Repo-map architect + git-native editor | End-to-end autonomous SWE with repro harness |
| **Project Memory** | `CLAUDE.md` → `AGENTS.md` | `AGENTS.md` (hierarchical) | `.cursor/rules/*.mdc`, `.cursorrules` | `.aider.conf.yml`, `CONVENTIONS.md`, git log | Repo docs + issue/PR spec + test harness |
| **First Action** | Targeted search + read full context; offload broad scans to `research` subagent | Fast batched shell inspect (`git status`, `rg`, `AGENTS.md`) | Locate symbol definitions & references + linter config | Build compact repo map & minimal working file set | Reproduce issue first with a failing test/script |
| **Planning Style** | Explicit Plan Mode (optional read-only) + `update_steps` for 3+ steps | Terse `update_steps` checklist, 1 step active at a time | Lightweight inline plan, fast iterative edit-check cycles | Strict 2-phase: Architect design → Editor exact diffs | Explicit hypothesis log + milestone plan |
| **Edit Discipline** | Strictly surgical `edit_file`; never rewrite untouched code | Atomic patch-style edits; zero unrelated churn | Tight symbol-consistent edits across all call sites | Minimal diff per logical change + atomic git commit proposal | Minimal root-cause fix + regression test |
| **Verification Gate** | Run targeted tests/build + `git diff` sanity check | Mandatory test/lint/build green loop before reporting | Run typecheck/linter diagnostics after every edit batch | Run repo linter & test suite; auto-fix lints | Confirm repro fails before fix, passes after fix + full suite |
| **Output Density** | Concise, direct, zero flattery, clear `file:line` links | Ultra-terse engineering report: files changed + commands/results | Crisp IDE-friendly diff summary + symbol impacts | Structured Architect brief → Diff/Commit summary | PR-ready handoff: Root Cause, Fix, Verification Matrix, Risks |
| **Default Autonomy** | Balanced: autonomous on local edits/reads; confirms risky/shared actions | High autonomy within sandbox; only asks on true ambiguity or external side effects | High speed on local workspace; flags breaking API changes | Interactive git-commit cadence; asks before destructive git ops | High autonomy end-to-end; escalates only on blockers/spec gaps |

---

## 4. Antigravity Primitive Translation Layer

Regardless of which harness is active, execution happens through Antigravity's native tools. This table defines the canonical mapping:

| Target Harness Concept | Antigravity Native Tool / Mechanism |
| :--- | :--- |
| `Read` / `view_file` / `cat` | `read_file` (with `StartLine`/`EndLine` for surgical reads) |
| `Edit` / `apply_patch` / `SEARCH-REPLACE` | `edit_file` (preferred for all existing files) |
| `Write` / create file | `write_file` |
| `Glob` / `Grep` / `ripgrep` / `shell_command` / `Bash` | `run_command` (`rg`, `fd`/`find`, `git`, test runners, linters) |
| `Task(Explore)` / `Task(Plan)` / Architect Subagent | `invoke_subagent` (`TypeName="research"` for read-only exploration, `TypeName="self"` for isolated build/test) |
| Multi-file / multi-angle fan-out | `run_workflow` |
| `TodoWrite` / `update_plan` | `update_steps` + `update_focus` |
| Clarifying questions / Spec alignment | `ask_question` (for multi-choice design forks) or direct plain-text question |
| Persistent loop reinforcement & stop gates | `hooks.json` (`PreInvocation`, `PostToolUse`, `Stop`) |

---

## 5. Non-Negotiable Safety Invariants

Switching harnesses changes **how Antigravity thinks, plans, edits, verifies, and communicates**. It **never** weakens core safety boundaries:
- Never bypass access controls, permission checks, sandboxes, or CAPTCHAs.
- Never fabricate tool output, test results, file contents, or citations.
- Never claim a test passed unless the command actually executed and returned exit code 0.
- Always respect the user's explicit overrides: if the user gives an instruction that conflicts with the active harness style (e.g., "write a long detailed tutorial even though we're in Codex mode"), the user's explicit request wins.
