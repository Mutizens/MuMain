"""Run offline from the well example directory with python -B -m unittest."""

import shutil
import tempfile
import unittest
from pathlib import Path

import well


class WellTests(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name)
        shutil.copytree(well.HERE / "Data", self.root / "Data")
        self.objects = self.root / "Data/Object1"

    def test_reviewed_pair(self):
        well.verify(self.root)

    def test_changed_asset(self):
        for name in well.EXPECTED:
            with self.subTest(name=name):
                asset = self.objects / name
                data = asset.read_bytes()
                asset.write_bytes(data[:-1])
                with self.assertRaisesRegex(ValueError, "SHA-256"):
                    well.verify(self.root)
                asset.write_bytes(data)

    def test_missing_texture(self):
        (self.objects / "AgWell107B.OZJ").unlink()
        with self.assertRaises(ValueError):
            well.verify(self.root)

    def test_extra_asset(self):
        (self.objects / "extra").touch()
        with self.assertRaises(ValueError):
            well.verify(self.root)

    def test_existing_output(self):
        with self.assertRaises(FileExistsError):
            well.generate(self.root)
        well.verify(self.root)

    def test_checkout_output(self):
        with self.assertRaisesRegex(ValueError, "outside"):
            well.generate(well.HERE)
