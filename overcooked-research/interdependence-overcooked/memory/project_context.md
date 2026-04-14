---
name: interdependence-overcooked project context
description: Post-hoc interdependence analysis module for Collab-Overcooked LLM agent experiments
type: project
---

Building a standalone interdependence analysis module at `/Users/ashishrajshekhar/Desktop/interdependence-overcooked/`.

**Why:** Collab-Overcooked evaluates LLM agent teamwork with F1/TES metrics but has no structural measure of whether agents actually enable each other. Upasana et al.'s `coop-eval-user-study` repo has the interdependence detection algorithm (detect_int_user.py) adapted for human-AI overcooked, but uses an older stack. This module ports the algorithm to work on Collab-Overcooked JSON logs.

**How to apply:** When adding features, keep the module standalone (no modifications to Collab-Overcooked source). Scope is Level 1 tasks only for now.

**Key design decisions:**
- Object tracking simulated from `total_action_list` action strings (no grid state needed)
- Counter is the only shared space between agents; all handoffs go through it
- FIFO queue per object type on counter (handles multiple same-type objects)
- ACCEPTED_DEPENDENCY_WINDOW = 10 timesteps (documented in detect_interdependence.py)
- Output: separate `interdependence_results.csv` (not merged into Collab's CSV)

**Repos cloned:**
- `/Users/ashishrajshekhar/Desktop/Collab-Overcooked` — LLM agent benchmark
- `/Users/ashishrajshekhar/Desktop/coop-eval-user-study` — Upasana's interdependence pipeline

**Real logs:** Need OpenAI key added to Collab-Overcooked to generate. Point `run_analysis.py --log_dir` at `Collab-Overcooked/src/data/`.
