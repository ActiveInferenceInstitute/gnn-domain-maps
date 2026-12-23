# Introduction

Publish a map of uncertainty and observation age. Repeated imports can create spurious consensus. A later edit informs a model of editing, while physical accuracy needs independent checks.

This paper reports **Collaborative maps and spatial memory** in the GNN program's Adaptive sensing track at stage `Explore`. The motivating question is: **Which part of a map needs another observation?** The study tests the comparison "Compare oldest-first, recent-edit density and uncertainty sampling. Predict future edits in held-out regions. Separately score feature error against an independently audited or simulated map." in a bounded local design.

**Research questions and contributions.** The pilot builds: - Pinned synthetic 12-region grid (4×3), 6 features per region, 30-day edit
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
  report), deterministic repl It retains all local evidence and reports limitations and release boundaries explicitly.

## Relation to prior work

The study is anchored in the sources recorded with the proposal @anchor22x1 and follows simulation-study, preregistration, FAIR-data and software-citation practice [@morris2019simulation; @nosek2018preregistration; @gnnsoftware; @ontologyvfive; @fepsoftware]. These sources provide domain context and methodological discipline; they do not validate the synthetic pilot or imply field performance.

## Design at a glance

The study design is summarized in [@fig:design].

| Element | Choice |
|:---|:---|
| Question | Which part of a map needs another observation? |
| Field / program | Spatial knowledge / Adaptive sensing |
| Mechanism | Infer feature persistence, coverage gaps and source dependence from timestamped edits and independent simulated audits. Revisit, reconcile or defer. Prefer accurate coverage per survey-hour. |
| Comparison | Compare oldest-first, recent-edit density and uncertainty sampling. Predict future edits in held-out regions. Separately score feature error against an independently audited or simulated map. |
| Data | Pinned OpenStreetMap extract and history interval, import markers and a permitted independent audit or generated truth layer for the same features. |

The remainder describes the protocol and methods (Section 2), reports the committed results (Section 3), discusses validity boundaries and next tests (Section 4), and records reproduction and claim provenance (Section 5).
