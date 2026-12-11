import sys
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"tools"))
from mpfb_target_inventory import inventory

class InventoryTest(unittest.TestCase):
    def test_pair_and_hint(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            for name in ["nose/nose-width-decr.target.gz","nose/nose-width-incr.target.gz",
                         "body/height-min.target.gz","body/height-max.target.gz",
                         "eye/eye-height-up.target.gz","eye/ignore.txt"]:
                p=root/name
                p.parent.mkdir(parents=True,exist_ok=True)
                p.touch()
            r=inventory(root)
            self.assertEqual(r["targets"],5)
            self.assertEqual(len(r["pairs"]),2)
            self.assertEqual(sum(p["head_name_hint"] for p in r["pairs"]),1)
    def test_cross_directory_never_paired(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            for name in ["eye/x-decr.target.gz","nose/x-incr.target.gz"]:
                p=root/name
                p.parent.mkdir()
                p.touch()
            self.assertEqual(inventory(root)["pairs"],[])
    def test_empty_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError):
                inventory(d)

if __name__=="__main__":
    unittest.main()
