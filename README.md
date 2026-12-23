# Collaborative maps and spatial memory: which part of a map needs another observation?

**Status: unreleased research preprint; no DOI assigned.** Publication-ready manuscript for Collaborative maps and spatial memory in the Active Inference Institute GNN domain series, with the verified pilot code, pinned evidence, tests, historical receipt, six-chapter manuscript and tracked PDF, HTML and offline receipt.

## Question

Which part of a map needs another observation?

## Findings

- **Gate passes:** region split disjoint; import duplication identified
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

## Reproduce

```sh
PYTHON=python3.15 sh run.sh check
PYTHON=python3.14 sh run.sh check
PYTHON=python3.15 sh run.sh evidence
PYTHON=python3.15 sh run.sh paper   # requires TEMPLATE_ROOT pinned Template checkout
```

`sh run.sh check` runs the pilot tests plus publication checks. `sh run.sh evidence` verifies the committed evidence manifest and source hashes. The tracked artifacts are `paper/gnn-domain-maps.pdf`, `paper/gnn-domain-maps.html` and `paper/receipt.json`.

## Scope and boundary

Publish a map of uncertainty and observation age. Repeated imports can create spurious consensus. A later edit informs a model of editing, while physical accuracy needs independent checks.

See `docs/review.md` and `docs/claims.md` for limitations and claim provenance. Data and software provenance follow citation and FAIR-data practice.
