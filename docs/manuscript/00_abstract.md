# Abstract

**Context.** Collaborative maps and spatial memory: which part of a map needs another observation? This study addresses **Which part of a map needs another observation?** within the Active Inference Institute GNN program, field: Spatial knowledge.

**Approach.** - Pinned synthetic 12-region grid (4×3), 6 features per region, 30-day edit
  window, with a region-disjoint split: development regions 0–5, held-out
  regions 6–11.
- Timestamped edit events per region: local edits plus import events carrying
  `import_id`; repeated events sharing one `import_id` copy the same source
  snapshot and are not independent observations. Hidden audit truth
  (`true_state`, mismatch count) and `future_edits_next_interval` are stored
  separately in `map-data.json`.
- Dedup evidence count = local edits + distinct `import_id`s. Known fixture
  (4 copies sharing one import marker + 1 local edit) yields 2 independent
  observations and 3 excess duplicates.
- Equal survey-hour audit policies (1 hour audits 1 region and resolves its
  current mismatches): budget 5 hours over all 12 regions, 3 hours over the 6
  held-out regions.
  - `oldest_first`: maximum staleness `30 − last_observed_day`.
  - `recent_edit_density`: maximum raw event count (imports included).
  - `uncertainty`: staleness × estimated change risk
    `(0.04 + 0.03 × dedup_evidence_count)`.
- 8 tests, 5 evidence files (protocol, map data, mission results, analysis,
  report), deterministic replay manifest.

**Findings.** - **Gate passes:** region split disjoint; import duplication identified
  (**22** duplicate import events excluded across 5 regions); audit accounting
  closes for every run; equal survey hours per universe; prediction baselines
  computed; dedup evidence beats raw edits.
- **Audit mission (initial hidden feature error 48 all regions / 17 held-out):**
  all regions — `oldest_first` corrected 23 (remaining 25), `recent_edit_density`
  corrected 24 (remaining 24), `uncertainty` corrected 24 (remaining 24);
  held-out regions — `oldest_first` corrected 10 / remaining 7, `uncertainty`
  9 / 8, `recent_edit_density` 8 / 9. Oldest-first is strongest on held-out
  audit targeting; dedup-aware uncertainty is competitive but not dominant on
  this fixture.
- **Held-out future-edit prediction (19 actual future edits over 6 regions):**
  raw edit count MAE **2.167**, Spearman **0.525**; dedup independent evidence
  MAE **0.833**, Spearman **0.656**. Repeated imports create spurious consensus
  in raw counts while deduplicated evidence improves both error and rank
  ordering.
- Full tables: evidence/report.md (`evidence/report.md`), analysis.json (`evidence/analysis.json`).

**Scope.** Synthetic edit history, named import markers and hidden audit truth; **no
OpenStreetMap extract, history interval, contributor records or field audit was
downloaded**. A later edit informs a model of editing, not physical map
accuracy; repeated imports can create spurious consensus and no geographic
claim follows. See docs/review.md (`docs/review.md`).

**Outlook.** The verified pilot and manuscript provide a reproducible baseline for follow-up analyses under the stated gate and release boundary. See [@fig:design], [@fig:results], [@fig:sensitivity] and [@fig:checks].

**Keywords:** spatial knowledge; paired simulation; evidence registry; reproducibility
