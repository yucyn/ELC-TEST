"""Regression checks covering non-first luminaires in the shared scene."""
from copy import deepcopy
import json
from pathlib import Path
import unittest

from validate import validate


class DualLuminaireTests(unittest.TestCase):
    def test_validate_every_luminaire(self):
        scene = json.loads(Path(__file__).with_name("garage-dual.scene.json").read_text())
        validate(scene)
        for field, value, message in (
            ("id", "l01", "Duplicate scene ID"),
            ("ies_asset_id", "cad", "Invalid IES asset reference"),
            ("photometric_center_m", [8, 3, 2], "outside"),
        ):
            with self.subTest(field=field):
                invalid = deepcopy(scene)
                invalid["luminaires"][1][field] = value
                with self.assertRaisesRegex(ValueError, message):
                    validate(invalid)
