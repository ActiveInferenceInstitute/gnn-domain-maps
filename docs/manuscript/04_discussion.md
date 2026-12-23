# Discussion

## What the evidence supports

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

The comparison is bounded by the recorded gate and release boundary: Publish a map of uncertainty and observation age. Repeated imports can create spurious consensus. A later edit informs a model of editing, while physical accuracy needs independent checks.

## Relation to prior work and program context

The anchors recorded for this study @anchor22x1 provide the domain framing; methodological and provenance practice follows [@morris2019simulation; @nosek2018preregistration; @gnnsoftware; @ontologyvfive; @fepsoftware]. The pilot does not claim empirical or field validation beyond its synthetic or constructed fixtures.

## Threats to validity and limitations

Synthetic edit history, named import markers and hidden audit truth; **no
OpenStreetMap extract, history interval, contributor records or field audit was
downloaded**. A later edit informs a model of editing, not physical map
accuracy; repeated imports can create spurious consensus and no geographic
claim follows. See docs/review.md (`docs/review.md`).

## Implications and next tests

The study's scale path is: Start with changes in one neighborhood and scale to an atlas of regions updated by contributors with different coverage. Separate change in the world from change in its record. Next tests should preserve the committed gate, separate synthetic fixtures from empirical data, and evaluate acquisition, inference or policy alternatives under matched budgets.

## Conclusion

Collaborative maps and spatial memory is a verified, reproducible local study. Its headline results, gate checks and limitations are recorded in the committed evidence and summarized in the results; empirical and deployment claims remain outside this pilot unless independently validated.
