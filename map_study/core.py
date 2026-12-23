"""Pinned synthetic map-edit history, duplicate-import handling and survey policies for Study 22."""

from __future__ import annotations

import math
import random
import statistics

SEED_BASE = 22000
REGIONS = 12
DEV_REGIONS = 6
HELD_OUT_REGIONS = tuple(range(DEV_REGIONS, REGIONS))
FEATURES_PER_REGION = 6
HORIZON_DAYS = 30
ALL_REGIONS_BUDGET = 5
HELD_OUT_BUDGET = 3
POLICIES = ("oldest_first", "recent_edit_density", "uncertainty")


def make_map() -> dict:
    """Deterministic synthetic map with duplicated import events and a hidden audit truth layer."""
    rng = random.Random(SEED_BASE)
    regions = []
    for region_id in range(REGIONS):
        activity = rng.randint(1, 6)
        last_observed_day = rng.randint(2, 26)
        features = []
        for feature_id in range(FEATURES_PER_REGION):
            snapshot_state = rng.randint(0, 1)
            change_probability = min(
                0.95,
                0.025 * (HORIZON_DAYS - last_observed_day) + 0.045 * activity,
            )
            changed = rng.random() < change_probability
            true_state = 1 - snapshot_state if changed else snapshot_state
            features.append(
                {
                    "feature_id": feature_id,
                    "snapshot_state": snapshot_state,
                    "true_state": true_state,
                    "mismatch": int(snapshot_state != true_state),
                }
            )
        events = []
        local_edits = max(0, activity + rng.randint(-1, 1))
        for _ in range(local_edits):
            feature_id = rng.randrange(FEATURES_PER_REGION)
            events.append(
                {
                    "day": rng.randint(max(1, last_observed_day), HORIZON_DAYS),
                    "feature_id": feature_id,
                    "source": "local",
                    "import_id": None,
                    "to_state": features[feature_id]["true_state"],
                }
            )
        import_ids_seen = rng.randint(0, 2)
        for _ in range(import_ids_seen):
            import_id = f"import_{rng.choice(['A', 'B', 'C'])}_{rng.randint(1, 4)}"
            duplicates = rng.randint(2, 5) if rng.random() < 0.7 else 1
            for _ in range(duplicates):
                feature_id = rng.randrange(FEATURES_PER_REGION)
                events.append(
                    {
                        "day": rng.randint(1, HORIZON_DAYS),
                        "feature_id": feature_id,
                        "source": "import",
                        "import_id": import_id,
                        "to_state": features[feature_id]["snapshot_state"],
                    }
                )
        events.sort(key=lambda event: (event["day"], event["feature_id"], event["source"], event["import_id"] or ""))
        regions.append(
            {
                "region_id": region_id,
                "split": "development" if region_id < DEV_REGIONS else "held_out",
                "row": region_id // 3,
                "col": region_id % 3,
                "latent_activity": activity,
                "last_observed_day": last_observed_day,
                "features": features,
                "events": events,
                "future_edits_next_interval": activity + rng.randint(0, 1),
            }
        )
    return {
        "schema": "map-pilot-data/v1",
        "horizon_days": HORIZON_DAYS,
        "development_regions": list(range(DEV_REGIONS)),
        "held_out_regions": list(HELD_OUT_REGIONS),
        "regions": regions,
        "note": "latent_activity and true_state/audit truth are evaluator-only in the protocol narrative; policies see events and snapshot features only",
    }


def raw_edit_count(region: dict) -> int:
    return len(region["events"])


def dedup_evidence_count(region: dict) -> int:
    local = sum(1 for event in region["events"] if event["source"] == "local")
    import_ids = {event["import_id"] for event in region["events"] if event["import_id"]}
    return local + len(import_ids)


def duplicate_import_events_excluded(region: dict) -> int:
    return raw_edit_count(region) - dedup_evidence_count(region)


def identify_import_duplication(events: list[dict]) -> dict:
    """Identify groups of repeated import events sharing one import marker."""
    raw = len(events)
    local = sum(1 for event in events if event["source"] == "local" and not event.get("import_id"))
    imports: dict[str, int] = {}
    for event in events:
        if event.get("import_id"):
            imports[event["import_id"]] = imports.get(event["import_id"], 0) + 1
    duplicate_excess = sum(count - 1 for count in imports.values() if count > 1)
    independent = local + len(imports)
    return {
        "raw_events": raw,
        "local_events": local,
        "import_markers": len(imports),
        "imports_with_duplicates": sum(1 for count in imports.values() if count > 1),
        "duplicate_import_events_excluded": duplicate_excess,
        "independent_evidence": independent,
        "spurious_consensus": raw > independent,
    }


def known_duplicate_consensus_check() -> dict:
    events = [
        {"day": 3, "feature_id": 0, "source": "import", "import_id": "import_X", "to_state": 1},
        {"day": 5, "feature_id": 0, "source": "import", "import_id": "import_X", "to_state": 1},
        {"day": 7, "feature_id": 1, "source": "import", "import_id": "import_X", "to_state": 1},
        {"day": 9, "feature_id": 2, "source": "import", "import_id": "import_X", "to_state": 1},
        {"day": 11, "feature_id": 1, "source": "local", "import_id": None, "to_state": 0},
    ]
    result = identify_import_duplication(events)
    result["known_shared_import_repeats"] = (
        result["raw_events"] == 5
        and result["duplicate_import_events_excluded"] == 3
        and result["independent_evidence"] == 2
        and result["spurious_consensus"] is True
    )
    return result


def staleness(region: dict) -> int:
    return HORIZON_DAYS - region["last_observed_day"]


def policy_score(region: dict, policy: str) -> tuple:
    stale = staleness(region)
    if policy == "oldest_first":
        return (stale, -raw_edit_count(region), region["region_id"])
    if policy == "recent_edit_density":
        return (raw_edit_count(region), stale, region["region_id"])
    if policy == "uncertainty":
        independent = dedup_evidence_count(region)
        estimated_change_risk = 0.04 + 0.03 * independent
        return (stale * estimated_change_risk, stale, region["region_id"])
    raise ValueError(f"Unknown policy {policy}")


def run_policy(regions: list[dict], policy: str, universe: str, budget: int) -> dict:
    if policy not in POLICIES:
        raise ValueError(f"Unknown policy {policy}")
    if universe == "all_regions":
        pool = list(regions)
    elif universe == "held_out_regions":
        pool = [region for region in regions if region["split"] == "held_out"]
    else:
        raise ValueError(f"Unknown universe {universe}")
    initial_error = sum(
        feature["mismatch"] for region in pool for feature in region["features"]
    )
    unaudited = {region["region_id"] for region in pool}
    picks = []
    corrected = 0
    for hour in range(1, budget + 1):
        candidates = [region for region in pool if region["region_id"] in unaudited]
        if not candidates:
            break
        chosen = max(candidates, key=lambda region: policy_score(region, policy))
        fixed = sum(feature["mismatch"] for feature in chosen["features"])
        corrected += fixed
        picks.append(
            {
                "hour": hour,
                "region_id": chosen["region_id"],
                "corrected_features": fixed,
                "region_staleness_days": staleness(chosen),
                "raw_edits": raw_edit_count(chosen),
                "dedup_evidence": dedup_evidence_count(chosen),
            }
        )
        unaudited.remove(chosen["region_id"])
    return {
        "universe": universe,
        "policy": policy,
        "budget_hours": budget,
        "picks": picks,
        "initial_feature_error": initial_error,
        "corrected_features": corrected,
        "remaining_feature_error": initial_error - corrected,
        "corrected_per_survey_hour": round(corrected / budget, 9),
    }


def run_all_policies(regions: list[dict]) -> list[dict]:
    rows = []
    for policy in POLICIES:
        rows.append(run_policy(regions, policy, "all_regions", ALL_REGIONS_BUDGET))
        rows.append(run_policy(regions, policy, "held_out_regions", HELD_OUT_BUDGET))
    return rows


def rank_values(values: list[float]) -> list[float]:
    order = sorted(range(len(values)), key=lambda index: values[index])
    ranks = [0.0] * len(values)
    position = 0
    while position < len(order):
        end = position
        while end + 1 < len(order) and values[order[end + 1]] == values[order[position]]:
            end += 1
        average_rank = (position + end) / 2.0 + 1.0
        for index in order[position : end + 1]:
            ranks[index] = average_rank
        position = end + 1
    return ranks


def spearman(xs: list[float], ys: list[float]) -> float:
    if len(xs) != len(ys) or len(xs) < 2:
        return 0.0
    rx = rank_values(xs)
    ry = rank_values(ys)
    mx = statistics.fmean(rx)
    my = statistics.fmean(ry)
    numerator = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    denominator = math.sqrt(
        sum((a - mx) ** 2 for a in rx) * sum((b - my) ** 2 for b in ry)
    )
    return numerator / denominator if denominator > 0 else 0.0


def prediction_baselines(regions: list[dict]) -> dict:
    held_out = [region for region in regions if region["split"] == "held_out"]
    actual = [float(region["future_edits_next_interval"]) for region in held_out]
    raw = [float(raw_edit_count(region)) for region in held_out]
    dedup = [float(dedup_evidence_count(region)) for region in held_out]
    return {
        "split": "held_out",
        "n_regions": len(held_out),
        "actual_future_edits_total": int(sum(actual)),
        "raw_edit_count": {
            "predictions": raw,
            "mae": round(statistics.fmean(abs(a - b) for a, b in zip(raw, actual)), 9),
            "spearman": round(spearman(raw, actual), 9),
        },
        "dedup_independent_evidence": {
            "predictions": dedup,
            "mae": round(statistics.fmean(abs(a - b) for a, b in zip(dedup, actual)), 9),
            "spearman": round(spearman(dedup, actual), 9),
        },
    }
