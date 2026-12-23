import unittest

from map_study.core import (
    ALL_REGIONS_BUDGET,
    DEV_REGIONS,
    FEATURES_PER_REGION,
    HELD_OUT_BUDGET,
    HELD_OUT_REGIONS,
    POLICIES,
    REGIONS,
    dedup_evidence_count,
    duplicate_import_events_excluded,
    identify_import_duplication,
    known_duplicate_consensus_check,
    make_map,
    policy_score,
    prediction_baselines,
    raw_edit_count,
    run_all_policies,
    run_policy,
)


class MapsCoreTests(unittest.TestCase):
    def test_map_pinned_and_region_disjoint(self):
        first = make_map()
        second = make_map()
        self.assertEqual(first, second)
        regions = first["regions"]
        self.assertEqual(len(regions), REGIONS)
        self.assertEqual(len({region["region_id"] for region in regions}), REGIONS)
        dev = {region["region_id"] for region in regions if region["split"] == "development"}
        held = {region["region_id"] for region in regions if region["split"] == "held_out"}
        self.assertEqual(dev, set(range(DEV_REGIONS)))
        self.assertEqual(held, set(HELD_OUT_REGIONS))
        self.assertTrue(dev.isdisjoint(held))
        for region in regions:
            self.assertEqual(len(region["features"]), FEATURES_PER_REGION)
            for feature in region["features"]:
                self.assertEqual(feature["mismatch"], int(feature["snapshot_state"] != feature["true_state"]))
            for event in region["events"]:
                if event["source"] == "import":
                    self.assertIsNotNone(event["import_id"])
                else:
                    self.assertIsNone(event["import_id"])

    def test_import_duplication_identification(self):
        events = [
            {"source": "import", "import_id": "I1"},
            {"source": "import", "import_id": "I1"},
            {"source": "import", "import_id": "I1"},
            {"source": "import", "import_id": "I2"},
            {"source": "local", "import_id": None},
            {"source": "local", "import_id": None},
        ]
        result = identify_import_duplication(events)
        self.assertEqual(result["raw_events"], 6)
        self.assertEqual(result["local_events"], 2)
        self.assertEqual(result["import_markers"], 2)
        self.assertEqual(result["duplicate_import_events_excluded"], 2)
        self.assertEqual(result["independent_evidence"], 4)
        self.assertTrue(result["spurious_consensus"])
        clean = identify_import_duplication([{"source": "local", "import_id": None}])
        self.assertFalse(clean["spurious_consensus"])
        known = known_duplicate_consensus_check()
        self.assertTrue(known["known_shared_import_repeats"])
        self.assertEqual(known["duplicate_import_events_excluded"], 3)

    def test_dedup_counts_on_map(self):
        regions = make_map()["regions"]
        for region in regions:
            self.assertLessEqual(dedup_evidence_count(region), raw_edit_count(region))
            self.assertEqual(
                duplicate_import_events_excluded(region),
                raw_edit_count(region) - dedup_evidence_count(region),
            )
            local = sum(1 for event in region["events"] if event["source"] == "local")
            self.assertGreaterEqual(dedup_evidence_count(region), local)

    def test_audit_policies_respect_budget_and_accounting(self):
        regions = make_map()["regions"]
        for universe, budget in (("all_regions", ALL_REGIONS_BUDGET), ("held_out_regions", HELD_OUT_BUDGET)):
            for policy in POLICIES:
                run = run_policy(regions, policy, universe, budget)
                self.assertEqual(run, run_policy(regions, policy, universe, budget))
                self.assertEqual(run["budget_hours"], budget)
                self.assertEqual(len(run["picks"]), budget)
                picked = [item["region_id"] for item in run["picks"]]
                self.assertEqual(len(picked), len(set(picked)))
                self.assertEqual(
                    run["corrected_features"] + run["remaining_feature_error"],
                    run["initial_feature_error"],
                )
                if universe == "held_out_regions":
                    self.assertTrue(all(region_id in HELD_OUT_REGIONS for region_id in picked))
        with self.assertRaises(ValueError):
            run_policy(regions, "unknown", "all_regions", 5)

    def test_policy_score_ordering(self):
        region = {
            "region_id": 0,
            "last_observed_day": 5,
            "events": [
                {"source": "import", "import_id": "A"},
                {"source": "import", "import_id": "A"},
                {"source": "import", "import_id": "A"},
                {"source": "local", "import_id": None},
            ],
        }
        self.assertEqual(policy_score(region, "oldest_first")[0], 25)
        self.assertEqual(policy_score(region, "recent_edit_density")[0], 4)
        self.assertGreater(policy_score(region, "uncertainty")[0], 0.0)
        with self.assertRaises(ValueError):
            policy_score(region, "unknown")

    def test_prediction_baselines_and_all_policies(self):
        regions = make_map()["regions"]
        prediction = prediction_baselines(regions)
        self.assertEqual(prediction["n_regions"], len(HELD_OUT_REGIONS))
        self.assertLess(
            prediction["dedup_independent_evidence"]["mae"],
            prediction["raw_edit_count"]["mae"],
        )
        self.assertGreater(
            prediction["dedup_independent_evidence"]["spearman"],
            prediction["raw_edit_count"]["spearman"],
        )
        rows = run_all_policies(regions)
        self.assertEqual(len(rows), len(POLICIES) * 2)
        self.assertEqual({row["universe"] for row in rows}, {"all_regions", "held_out_regions"})


if __name__ == "__main__":
    unittest.main()
