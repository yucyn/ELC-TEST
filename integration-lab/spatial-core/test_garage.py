"""Tests covering the locked migration and unsafe scene rejection."""
from copy import deepcopy
import json
import unittest

from gate import evaluate
from migrate import migrate
from run_garage import BENCHMARK, LOCKED
from validate import validate


class GarageContractTests(unittest.TestCase):
    def setUp(self):
        self.profile = json.loads((BENCHMARK / "garage-profile.json").read_text())
        self.scene = migrate(LOCKED / "scene-v0.1.json", self.profile)

    def test_migration_and_reference_scene(self):
        validate(self.scene)
        self.assertEqual(self.scene["schema_version"], "1.0")
        self.assertEqual(self.scene["calculation"]["points"][4]["position_m"], [3.2258, 3.175, 0.8])

    def test_reject_invalid_fields(self):
        for field, value, error in (
            ("normal", [0, 0, 2], "unit vector"),
            ("position_m", [10, 10, 10], "outside"),
            ("id", "L01", "Duplicate"),
        ):
            with self.subTest(field=field):
                scene = deepcopy(self.scene)
                scene["calculation"]["points"][0][field] = value
                with self.assertRaisesRegex(ValueError, error):
                    validate(scene)

    def test_reject_outward_face(self):
        self.scene["spaces"][0]["surfaces"][0]["vertices_m"].reverse()
        with self.assertRaisesRegex(ValueError, "face inward"):
            validate(self.scene)

    def test_reject_unreviewed_face(self):
        self.scene["spaces"][0]["surfaces"][0]["provenance"]["status"] = "pending_review"
        with self.assertRaisesRegex(ValueError, "unresolved lineage"):
            validate(self.scene)

    def test_reject_changed_reference_before_reading_candidate(self):
        with self.assertRaisesRegex(ValueError, "locked benchmark"):
            evaluate(self.profile, LOCKED / "scene-v0.1.json",
                     LOCKED / "scene-v0.1.json", LOCKED / "dialux.csv")


if __name__ == "__main__":
    unittest.main()
