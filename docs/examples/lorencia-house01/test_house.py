from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import geometry
import house


class HousePreviewTests(unittest.TestCase):
    def setUp(self):
        scratch = TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.client = Path(scratch.name).resolve()
        self.objects = self.client / house.OBJECTS
        self.objects.mkdir(parents=True)
        self.model = self.objects / house.MODEL
        original = house.REPO / "src/bin" / house.OBJECTS / house.MODEL
        self.stock = house.checked(original, house.STOCK)
        self.model.write_bytes(self.stock)

    def test_geometry_and_native_hashes(self):
        payload = house.check(house.HERE)
        self.assertEqual(geometry.model(self.stock), payload[house.MODEL])
        meshes, _ = geometry.read(payload[house.MODEL])
        self.assertEqual([part[2] for part in meshes], [2, 65, 5, 104, 80, 468])

    def test_round_trip(self):
        sentinel = self.objects / "other.bin"
        sentinel.write_bytes(b"keep")
        house.install(self.client)
        self.assertEqual(house.check(self.client), house.check(house.HERE))
        house.restore(self.client)
        self.assertEqual(self.model.read_bytes(), self.stock)
        self.assertEqual(sentinel.read_bytes(), b"keep")
        self.assertEqual(set(self.objects.iterdir()), {self.model, sentinel})

    def test_name_collision(self):
        texture = self.objects / "lh1_oak.OZJ"
        texture.write_bytes(b"custom")
        with self.assertRaises(FileExistsError):
            house.install(self.client)
        self.assertEqual(texture.read_bytes(), b"custom")
        self.assertEqual(self.model.read_bytes(), self.stock)

    def test_changed_texture_blocks_restore(self):
        house.install(self.client)
        texture = self.objects / "lh1_oak.OZJ"
        texture.write_bytes(b"custom")
        with self.assertRaises(ValueError):
            house.restore(self.client)
        self.assertEqual(texture.read_bytes(), b"custom")
        self.assertEqual((self.objects / "House01.bmd.stock").read_bytes(), self.stock)
