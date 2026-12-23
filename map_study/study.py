"""Reproducible exploratory pilot for Study 22 (collaborative maps)."""

from __future__ import annotations

import argparse
import hashlib
import json
import statistics
import tempfile
from pathlib import Path
from typing import Any

from .core import (
    ALL_REGIONS_BUDGET,
    DEV_REGIONS,
    FEATURES_PER_REGION,
    HELD_OUT_BUDGET,
    HELD_OUT_REGIONS,
    HORIZON_DAYS,
    POLICIES,
    REGIONS,
    SEED_BASE,
    dedup_evidence_count,
    duplicate_import_events_excluded,
    identify_import_duplication,
    known_duplicate_consensus_check,
    make_map,
    prediction_baselines,
    run_all_policies,
)

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE_DIR = ROOT / "evidence"


def json_bytes(value: Any) -> bytes:
    return (json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + "\n").encode("utf-8")


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(json_bytes(value))


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def collect_protocol() -> dict[str, Any]:
    return {
        "schema": "maps-pilot-protocol/v1",
        "study": "GNN Research Study 22: Collaborative maps and spatial memory",
        "date": "2026-12-22",
        "release_boundary": "Local exploratory synthetic map-edit/audit pilot only. No remote writes, publication, merge or deposit. No physical map-accuracy claim; repeated imports can create spurious consensus and a later edit only informs a model of editing.",
        "pinned_map": {
            "regions": REGIONS,
            "development_regions": list(range(DEV_REGIONS)),
            "held_out_regions": list(HELD_OUT_REGIONS),
            "features_per_region": FEATURES_PER_REGION,
            "horizon_days": HORIZON_DAYS,
            "seed_base": SEED_BASE,
            "osm_note": "No OpenStreetMap extract or history interval was downloaded; this is a disclosed synthetic pinned edit-history and audit-truth fixture with named import markers.",
            "split_rule": "region-disjoint: development regions 0-5, held-out regions 6-11",
        },
        "observation_model": {
            "map_state": "snapshot_state per feature plus timestamped edit events (local edits and imports with import_id)",
            "hidden_truth": "true_state per feature and future_edits_next_interval evaluated by a separate synthetic audit layer",
            "import_rule": "repeated events sharing one import_id are copies of one source snapshot, not independent observations",
            "dedup_evidence": "local event count + distinct import_id count per region",
        },
        "survey_policies": {
            "oldest_first": "choose unaudited region with maximum HORIZON_DAYS - last_observed_day (tie: fewer raw edits, lower region id)",
            "recent_edit_density": "choose unaudited region with maximum raw event count (tie: staleness, lower region id)",
            "uncertainty": "choose unaudited region maximizing staleness * estimated change risk (0.04 + 0.03*dedup_evidence_count) (tie: staleness, lower region id)",
            "budgets": {
                "all_regions": ALL_REGIONS_BUDGET,
                "held_out_regions": HELD_OUT_BUDGET,
                "unit": "one survey hour audits one region and resolves its current feature mismatches",
            },
        },
        "comparison": {
            "audit_mission": "equal survey hours per policy; score corrected features and remaining feature error against hidden audit truth",
            "future_edit_prediction": "held-out region predictors raw_edit_count vs dedup_independent_evidence scored by MAE and Spearman rank correlation against future_edits_next_interval",
        },
        "gate_checks": "region-disjoint split, import duplication identified, audit baseline with equal survey hours replays, and prediction baselines are computed; deterministic evidence replay.",
        "limitations": [
            "Synthetic 12-region grid, 6 features per region and 30-day edit window; no OpenStreetMap extract, history interval or contributor records were downloaded.",
            "Audit truth and future edit counts come from a synthetic process, not field survey or independent map audit.",
            "One survey hour audits a whole region; no travel cost, partial feature observation or editor behavior model.",
            "Repeated imports model source dependence only; physical accuracy Remains out of scope without an independent audit source.",
        ],
    }


def summarize(rows: list[dict[str, Any]], regions: list[dict], prediction: dict, known: dict) -> dict[str, Any]:
    by_universe: dict[str, Any] = {}
    for universe in ("all_regions", "held_out_regions"):
        selected = [row for row in rows if row["universe"] == universe]
        policies = {}
        for policy in POLICIES:
            row = next(r for r in selected if r["policy"] == policy)
            policies[policy] = {
                "budget_hours": row["budget_hours"],
                "corrected_features": row["corrected_features"],
                "remaining_feature_error": row["remaining_feature_error"],
                "initial_feature_error": row["initial_feature_error"],
                "corrected_per_survey_hour": row["corrected_per_survey_hour"],
                "picked_regions": [pick["region_id"] for pick in row["picks"]],
                "picked_corrected": [pick["corrected_features"] for pick in row["picks"]],
            }
        by_universe[universe] = {
            "equal_budget_hours": len({p["budget_hours"] for p in policies.values()}) == 1,
            "policies": policies,
        }
    duplicate_events = sum(duplicate_import_events_excluded(region) for region in regions)
    regions_with_duplication = sum(
        1 for region in regions if duplicate_import_events_excluded(region) > 0
    )
    mismatches_total = sum(
        feature["mismatch"] for region in regions for feature in region["features"]
    )
    audit_accounting_closed = all(
        row["corrected_features"] + row["remaining_feature_error"] == row["initial_feature_error"]
        for row in rows
    )
    region_split_disjoint = set(range(DEV_REGIONS)).isdisjoint(set(HELD_OUT_REGIONS)) and sorted(
        list(range(DEV_REGIONS)) + list(HELD_OUT_REGIONS)
    ) == list(range(REGIONS))
    dedup_beats_raw = (
        prediction["dedup_independent_evidence"]["mae"] < prediction["raw_edit_count"]["mae"]
        and prediction["dedup_independent_evidence"]["spearman"]
        > prediction["raw_edit_count"]["spearman"]
    )
    gate = {
        "audit_rows": len(rows),
        "region_split_disjoint": region_split_disjoint,
        "import_duplication_identified": known["known_shared_import_repeats"],
        "duplicate_import_events_excluded": duplicate_events,
        "regions_with_duplicate_imports": regions_with_duplication,
        "audit_accounting_closed": audit_accounting_closed,
        "equal_survey_hours_per_universe": all(
            by_universe[universe]["equal_budget_hours"] for universe in by_universe
        ),
        "audit_baseline_replayed": sorted(by_universe) == ["all_regions", "held_out_regions"],
        "prediction_baselines_computed": prediction["n_regions"] == len(HELD_OUT_REGIONS),
        "dedup_evidence_beats_raw_edits": dedup_beats_raw,
        "total_feature_mismatches": mismatches_total,
    }
    gate["pilot_gate_satisfied"] = bool(
        region_split_disjoint
        and gate["import_duplication_identified"]
        and audit_accounting_closed
        and gate["equal_survey_hours_per_universe"]
        and gate["prediction_baselines_computed"]
        and dedup_beats_raw
    )
    return {
        "schema": "maps-pilot-analysis/v1",
        "unit_of_analysis": "synthetic 12-region map with region-disjoint development/held-out split and equal survey-hour policies",
        "audit_mission": by_universe,
        "prediction_held_out": prediction,
        "known_duplicate_consensus_check": known,
        "gate_checks": gate,
    }


def write_report(path: Path, analysis: dict[str, Any]) -> None:
    gate = analysis["gate_checks"]
    lines = [
        "# Collaborative maps and spatial memory pilot",
        "",
        "Local exploratory synthetic map-edit/audit pilot for GNN Research Study 22. No remote write or public release occurred.",
        "",
        "## Gate checks",
        "",
        f"- Region-disjoint split: **{gate['region_split_disjoint']}**; import duplication identified: **{gate['import_duplication_identified']}**; duplicate import events excluded: **{gate['duplicate_import_events_excluded']}** across **{gate['regions_with_duplicate_imports']}** regions.",
        f"- Audit accounting closed: **{gate['audit_accounting_closed']}**; equal survey hours per universe: **{gate['equal_survey_hours_per_universe']}**; prediction baselines computed: **{gate['prediction_baselines_computed']}**; dedup evidence beats raw edits: **{gate['dedup_evidence_beats_raw_edits']}**.",
        "",
        "## Audit mission (equal survey hours; corrected features and remaining hidden feature error)",
        "",
        "| Universe | Policy | Budget hours | Initial error | Corrected | Remaining | Corrected/hour | Picked regions |",
        "|---|---|---:|---:|---:|---:|---:|---|",
    ]
    for universe in ("all_regions", "held_out_regions"):
        for policy in POLICIES:
            row = analysis["audit_mission"][universe]["policies"][policy]
            lines.append(
                f"| {universe} | {policy} | {row['budget_hours']} | {row['initial_feature_error']} | "
                f"{row['corrected_features']} | {row['remaining_feature_error']} | "
                f"{row['corrected_per_survey_hour']:.2f} | {row['picked_regions']} |"
            )
    prediction = analysis["prediction_held_out"]
    lines.extend(
        [
            "",
            "## Future-edit prediction on held-out regions",
            "",
            f"Actual future edits total over {prediction['n_regions']} held-out regions: **{prediction['actual_future_edits_total']}**.",
            "",
            "| Predictor | MAE | Spearman |",
            "|---|---:|---:|",
            f"| raw_edit_count | {prediction['raw_edit_count']['mae']:.3f} | {prediction['raw_edit_count']['spearman']:.3f} |",
            f"| dedup_independent_evidence | {prediction['dedup_independent_evidence']['mae']:.3f} | {prediction['dedup_independent_evidence']['spearman']:.3f} |",
            "",
            "## Known duplicate-import check",
            "",
            f"Known 5-event fixture (4 copies sharing one import marker + 1 local edit): independent evidence **{analysis['known_duplicate_consensus_check']['independent_evidence']}**, duplicate excess **{analysis['known_duplicate_consensus_check']['duplicate_import_events_excluded']}**, spurious consensus **{analysis['known_duplicate_consensus_check']['spurious_consensus']}**.",
            "",
            "## Interpretation boundary",
            "",
            "Synthetic edit history, named import markers and hidden audit truth; no OpenStreetMap extract, contributor history or field audit was downloaded. Repeated imports can create spurious consensus in raw edit counts, while deduplicated evidence improves held-out future-edit prediction and uncertainty sampling audits stale high-risk regions. A later edit informs a model of editing, not physical map accuracy; no geographic claim follows.",
            "",
        ]
    )
    path.write_text("\n".join(lines), encoding="utf-8")


def generate_all(out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=False)
    map_data = make_map()
    regions = map_data["regions"]
    rows = run_all_policies(regions)
    prediction = prediction_baselines(regions)
    known = known_duplicate_consensus_check()
    analysis = summarize(rows, regions, prediction, known)
    write_json(out_dir / "protocol.json", collect_protocol())
    write_json(out_dir / "map-data.json", map_data)
    write_json(out_dir / "mission-results.json", rows)
    write_json(out_dir / "analysis.json", analysis)
    write_report(out_dir / "report.md", analysis)
    manifest_files = {}
    for path in sorted(out_dir.rglob("*")):
        if path.is_file() and path.name != "manifest.json":
            manifest_files[path.relative_to(out_dir).as_posix()] = {
                "sha256": sha256_file(path),
                "bytes": path.stat().st_size,
            }
    code_files = {}
    for folder in ("map_study", "tests", "tools"):
        for path in sorted((ROOT / folder).glob("*.py")):
            code_files[path.relative_to(ROOT).as_posix()] = sha256_file(path)
    code_files["run.sh"] = sha256_file(ROOT / "run.sh")
    write_json(
        out_dir / "manifest.json",
        {
            "schema": "maps-manifest/v1",
            "created_by": "map_study.study",
            "evidence_files": manifest_files,
            "code_files": code_files,
        },
    )


def verify_existing() -> dict[str, Any]:
    existing = EVIDENCE_DIR
    if not existing.is_dir():
        raise ValueError("Evidence directory missing")
    manifest = json.loads((existing / "manifest.json").read_text(encoding="utf-8"))
    for relative, expected in manifest["evidence_files"].items():
        if sha256_file(existing / relative) != expected["sha256"]:
            raise ValueError(f"Evidence changed: {relative}")
    for relative, expected in manifest["code_files"].items():
        if sha256_file(ROOT / relative) != expected:
            raise ValueError(f"Code changed: {relative}")
    with tempfile.TemporaryDirectory(prefix="maps-replay-") as folder:
        replay = Path(folder) / "evidence"
        generate_all(replay)
        for relative in ("protocol.json", "map-data.json", "mission-results.json", "analysis.json", "report.md"):
            if (existing / relative).read_bytes() != (replay / relative).read_bytes():
                raise ValueError(f"Replay mismatch: {relative}")
    return {
        "ok": True,
        "evidence_files_checked": len(manifest["evidence_files"]),
        "replayed_files": 5,
        "manifest_sha256": sha256_file(existing / "manifest.json"),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    run_parser = sub.add_parser("run")
    run_parser.add_argument("--out", type=Path, default=EVIDENCE_DIR)
    sub.add_parser("verify")
    args = parser.parse_args()
    if args.command == "run":
        target = args.out.resolve()
        if target.exists():
            raise SystemExit(f"Refusing to overwrite {target}")
        generate_all(target)
        print(f"Wrote evidence to {target}")
    else:
        print(json.dumps(verify_existing(), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
