# Results

Primary evidence is shown in [@fig:results], secondary comparison in [@fig:sensitivity] and gate verification in [@fig:checks].

Local exploratory synthetic map-edit/audit pilot for GNN Research Study 22. No remote write or public release occurred.

## Gate checks

- Region-disjoint split: **True**; import duplication identified: **True**; duplicate import events excluded: **22** across **5** regions.
- Audit accounting closed: **True**; equal survey hours per universe: **True**; prediction baselines computed: **True**; dedup evidence beats raw edits: **True**.

## Audit mission (equal survey hours; corrected features and remaining hidden feature error)

| Universe | Policy | Budget hours | Initial error | Corrected | Remaining | Corrected/hour | Picked regions |
|---|---|---:|---:|---:|---:|---:|---|
| all_regions | oldest_first | 5 | 48 | 23 | 25 | 4.60 | [11, 5, 1, 8, 2] |
| all_regions | recent_edit_density | 5 | 48 | 24 | 24 | 4.80 | [4, 5, 9, 2, 3] |
| all_regions | uncertainty | 5 | 48 | 24 | 24 | 4.80 | [5, 3, 8, 2, 1] |
| held_out_regions | oldest_first | 3 | 17 | 10 | 7 | 3.33 | [11, 8, 9] |
| held_out_regions | recent_edit_density | 3 | 17 | 8 | 9 | 2.67 | [9, 8, 10] |
| held_out_regions | uncertainty | 3 | 17 | 9 | 8 | 3.00 | [8, 11, 10] |

## Future-edit prediction on held-out regions

Actual future edits total over 6 held-out regions: **19**.

| Predictor | MAE | Spearman |
|---|---:|---:|
| raw_edit_count | 2.167 | 0.525 |
| dedup_independent_evidence | 0.833 | 0.656 |

## Known duplicate-import check

Known 5-event fixture (4 copies sharing one import marker + 1 local edit): independent evidence **2**, duplicate excess **3**, spurious consensus **True**.

## Interpretation boundary

Synthetic edit history, named import markers and hidden audit truth; no OpenStreetMap extract, contributor history or field audit was downloaded. Repeated imports can create spurious consensus in raw edit counts, while deduplicated evidence improves held-out future-edit prediction and uncertainty sampling audits stale high-risk regions. A later edit informs a model of editing, not physical map accuracy; no geographic claim follows.
