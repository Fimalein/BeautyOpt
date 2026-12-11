import sys
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
from facefit_preflight import audit,git_blob_sha

class TestPreflight(unittest.TestCase):
    def test_git_empty_blob(self):
        self.assertEqual(git_blob_sha(b""),"e69de29bb2d1d6434b8b29ae775ad8c2e48c5391")
    def test_match_change_missing(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"file"
            p.write_bytes(b"x")
            m={"file":git_blob_sha(b"x")}
            self.assertEqual(audit(d,m),{"file":"match"})
            p.write_bytes(b"y")
            self.assertEqual(audit(d,m),{"file":"mismatch"})
            p.unlink()
            self.assertEqual(audit(d,m),{"file":"missing_or_not_regular"})
    def test_reject_parent_path(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError):
                audit(d,{"../file":"0"*40})
    def test_symlink(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            (root/"target").write_bytes(b"x")
            (root/"link").symlink_to(root/"target")
            self.assertEqual(audit(root,{"link":git_blob_sha(b"x")}),{"link":"symlink"})
if __name__=="__main__":
    unittest.main()
