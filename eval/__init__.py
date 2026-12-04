"""Harness Shift Research Evaluation & Ablation Suite.

Supports controlled experiments holding the base LLM constant while varying:
  - C0_native:         Baseline host agent (no harness emulation)
  - C1_persona:        Naive 1-sentence persona prompt
  - C2_playbook:       7-Axis Playbook only (no counterweights, no hooks)
  - C3_counterweights: 7-Axis Playbook + Host-Model Counterweights (no hooks)
  - C4_full:           Full harness-shift (+ PreInvocation kernel + PostToolUse/Stop gates)
  - C5_adaptive:       Dynamic mid-trajectory harness switching (phase-adaptive routing)
"""

__version__ = "0.1.0"
