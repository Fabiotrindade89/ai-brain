import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from validator import verify


class EvidenceTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        (self.root / "ok.txt").write_bytes(b"synthetic")
        self.digest = hashlib.sha256(b"synthetic").hexdigest()

    def manifest(self, path="ok.txt", digest=None):
        return json.dumps({"version": "0.1", "artifacts": [
            {"path": path, "sha256": self.digest if digest is None else digest}]}).encode()

    def check(self, raw, expected):
        r = verify(self.root, raw)
        self.assertEqual(r["integrity"], expected)
        for field in ("execution", "authorization", "task_completion"):
            self.assertEqual(r[field], "NOT_TESTED")

    def test_valid(self):
        self.check(self.manifest(), "PASS")

    def test_tampered(self):
        (self.root / "ok.txt").write_bytes(b"changed")
        self.check(self.manifest(), "FAIL")

    def test_missing(self):
        self.check(self.manifest("missing"), "FAIL")

    def test_nested(self):
        (self.root / "sub").mkdir()
        (self.root / "sub/ok.txt").write_bytes(b"synthetic")
        self.check(self.manifest("sub/ok.txt"), "PASS")

    def test_bad_paths(self):
        for path in ("../ok.txt", "/ok.txt", "./ok.txt", "sub//ok.txt", "x\\y", "x\x00y"):
            with self.subTest(path=path):
                self.check(self.manifest(path), "FAIL")

    def test_symlink(self):
        (self.root / "link").symlink_to(self.root / "ok.txt")
        self.check(self.manifest("link"), "FAIL")

    def test_symlink_directory(self):
        (self.root / "link").symlink_to(self.root, target_is_directory=True)
        self.check(self.manifest("link/ok.txt"), "FAIL")

    def test_hardlink(self):
        os.link(self.root / "ok.txt", self.root / "alias")
        self.check(self.manifest("alias"), "FAIL")

    def test_fifo(self):
        os.mkfifo(self.root / "pipe")
        self.check(self.manifest("pipe"), "FAIL")

    def test_duplicate_keys(self):
        self.check(b'{"version":"0.1","version":"0.1","artifacts":[]}', "FAIL")

    def test_duplicate_paths(self):
        m = json.loads(self.manifest())
        m["artifacts"] *= 2
        self.check(json.dumps(m).encode(), "FAIL")

    def test_malformed(self):
        for raw in (b"{", b"\xff", b"null", b'{"version":"0.1","artifacts":[]}', self.manifest(digest="a")):
            with self.subTest(raw=raw):
                self.check(raw, "FAIL")

    def test_claim_injection(self):
        m = json.loads(self.manifest())
        m["task_completion"] = "PASS"
        self.check(json.dumps(m).encode(), "FAIL")

    def test_size_limits(self):
        self.check(b" " * 65537, "FAIL")
        with patch("validator.MAX_BYTES", 2):
            self.check(self.manifest(), "FAIL")

    def test_cli_exit(self):
        manifest = self.root / "manifest.json"
        manifest.write_bytes(self.manifest())
        cmd = [sys.executable, str(Path(__file__).with_name("validator.py")), str(self.root), str(manifest)]
        p = subprocess.run(cmd, capture_output=True, check=False, timeout=5)
        self.assertEqual(p.returncode, 0)
        self.assertEqual(json.loads(p.stdout)["task_completion"], "NOT_TESTED")
        (self.root / "ok.txt").write_bytes(b"wrong")
        p = subprocess.run(cmd, capture_output=True, check=False, timeout=5)
        self.assertEqual(p.returncode, 1)


if __name__ == "__main__":
    unittest.main()
