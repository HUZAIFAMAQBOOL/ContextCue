# Evaluation Sets and Measured Results

This folder keeps our testing honest and reproducible.

## Subfolders

- `dev/` — **Development set** (at least 20 questions and non-questions). Used during Phases 1–4 to tune question detection and retrieval thresholds.
- `held-out/` — **Held-out set** (never used for tuning). Run **once** in Phase 5 for final grading numbers. If anything is fixed afterward, keep the original run and disclose any rerun.
- `results/` — Raw, measured outputs (latency, precision/recall, abstention counts, RAM/VRAM).

## Honesty Rules

- Never invent or estimate accuracy or speed numbers.
- Record **local mode** and **optional API mode** (if built) in separate result tables.
- Always record the machine specs (CPU-only Ubuntu vs. Windows RTX 3060) next to every timing measurement.
