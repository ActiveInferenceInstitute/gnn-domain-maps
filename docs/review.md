# Protocol, review and gate disposition

- **Question:** Which part of a map needs another observation?
- **Pinned synthetic protocol:** 12 regions (4×3), 6 features/region, 30-day
  edit history; development regions 0–5, held-out regions 6–11. Import events
  share named `import_id` markers; dedup evidence = local edits + distinct
  import markers. Hidden audit truth gives per-feature mismatches and future
  edit counts. Equal-hour audit policies (`oldest_first`,
  `recent_edit_density`, `uncertainty`) with budget 5 hours over all regions
  and 3 over held-out regions; held-out future-edit predictors raw edit count
  vs dedup evidence (MAE and Spearman).
- **Gate satisfied locally:** region split disjoint; import duplication
  identified (22 duplicate import events excluded across 5 regions; known
  fixture 4 copies + 1 local → 2 independent, excess 3); audit accounting
  closed; equal survey hours; prediction baselines computed; dedup beats raw
  on MAE and Spearman; deterministic replay.
- **Findings:** held-out future-edit prediction improves with dedup evidence
  (MAE 0.833 vs 2.167; Spearman 0.656 vs 0.525). Audit correction: all-region
  budgets correct 24 features for density/uncertainty vs 23 oldest-first;
  held-out budgets correct 10 (oldest), 9 (uncertainty), 8 (density). Raw edit
  density is misled by duplicated imports; no single policy dominates both
  universes.
- **Out of scope:** real OpenStreetMap extract/history, contributor and import
  metadata, independent physical audit truth, travel-time survey costs and
  editor behavior.
- **Boundary:** synthetic protocol only; no remote/public/archive action; prior
  receipts preserved; physical map accuracy Remains out of scope.
