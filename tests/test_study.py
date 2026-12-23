import json
import tempfile
import unittest
from pathlib import Path

from map_study import study
from map_study.core import HELD_OUT_REGIONS, POLICIES, REGIONS


class MapsStudyTests(unittest.TestCase):
    def test_protocol_declares_disjoint_split_and_synthetic_boundary(self):
        protocol = study.collect_protocol()
        self.assertEqual(protocol["pinned_map"]["regions"], REGIONS)
        self.assertEqual(protocol["pinned_map"]["held_out_regions"], list(HELD_OUT_REGIONS))
        self.assertEqual(set(protocol["survey_policies"]), set(POLICIES) | {"budgets"})
        self.assertIn("OpenStreetMap", " ".join(protocol["limitations"]))
        self.assertIn("No remote", protocol["release_boundary"])
        self.assertIn("spurious consensus", protocol["release_boundary"])

    def test_generate_and_verify_evidence(self):
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / "evidence"
            study.generate_all(target)
            analysis = json.loads((target / "analysis.json").read_text())
            rows = json.loads((target / "mission-results.json").read_text())
            gate = analysis["gate_checks"]
            self.assertTrue(gate["pilot_gate_satisfied"])
            self.assertTrue(gate["region_split_disjoint"])
            self.assertTrue(gate["import_duplication_identified"])
            self.assertTrue(gate["audit_accounting_closed"])
            self.assertTrue(gate["equal_survey_hours_per_universe"])
            self.assertTrue(gate["dedup_evidence_beats_raw_edits"])
            self.assertEqual(gate["audit_rows"], len(rows))
            self.assertEqual(set(analysis["audit_mission"]), {"all_regions", "held_out_regions"})
            self.assertEqual(analysis["prediction_held_out"]["n_regions"], len(HELD_OUT_REGIONS))
            old = study.EVIDENCE_DIR
            try:
                study.EVIDENCE_DIR = target
                result = study.verify_existing()
                self.assertTrue(result["ok"])
                self.assertEqual(result["replayed_files"], 5)
            finally:
                study.EVIDENCE_DIR = old


if __name__ == "__main__":
    unittest.main()
