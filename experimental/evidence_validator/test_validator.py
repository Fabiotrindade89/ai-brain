import errno
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from types import SimpleNamespace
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
        if not hasattr(os, "link"):
            self.skipTest("os.link unavailable; real hard link NOT TESTED")
        try:
            os.link(self.root / "ok.txt", self.root / "alias")
        except OSError as exc:
            if exc.errno in (errno.EPERM, errno.EACCES, errno.ENOSYS, errno.EOPNOTSUPP):
                self.skipTest("hard links unavailable in test directory; real hard link NOT TESTED")
            raise
        self.assertEqual((self.root / "ok.txt").stat().st_nlink, 2)
        self.check(self.manifest("alias"), "FAIL")

    def test_hardlink_simulated(self):
        self.check(self.manifest(), "PASS")
        actual = (self.root / "ok.txt").stat()
        simulated = SimpleNamespace(st_mode=actual.st_mode, st_nlink=2, st_size=actual.st_size)
        with patch("validator.os.fstat", return_value=simulated) as fstat:
            self.check(self.manifest(), "FAIL")
            fstat.assert_called_once()

    def test_fifo(self):
        os.mkfifo(self.root / "pipe")
        self.check(self.manifest("pipe"), "FAIL")

    def test_duplicate_keys(self):
        valid = self.manifest()
        self.check(valid, "PASS")
        duplicate = valid.replace(b'"version": "0.1"', b'"version": "0.1", "version": "0.1"', 1)
        self.assertNotEqual(duplicate, valid)
        self.check(duplicate, "FAIL")
        self.assertEqual(verify(self.root, duplicate)["error"], "MANIFEST_INVALID")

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
        valid = self.manifest().ljust(65536, b" ")
        self.assertEqual(len(valid), 65536)
        self.check(valid, "PASS")
        self.check(valid + b" ", "FAIL")
        self.assertEqual(verify(self.root, valid + b" ")["error"], "MANIFEST_INVALID")
        with patch("validator.MAX_BYTES", 2):
            self.check(self.manifest(), "FAIL")

    def test_directory_rejection_does_not_leak_descriptors(self):
        (self.root / "directory").mkdir()
        fd_dir = Path("/proc/self/fd")
        if not fd_dir.is_dir():
            self.skipTest("Linux procfs required")
        before = len(list(fd_dir.iterdir()))
        for _ in range(100):
            self.check(self.manifest("directory"), "FAIL")
        self.assertEqual(len(list(fd_dir.iterdir())), before)

    def test_root_symlink_variants(self):
        (self.root / "alias").symlink_to(self.root, target_is_directory=True)
        for suffix in ("", "/", "/."):
            with self.subTest(suffix=suffix):
                result = verify(str(self.root / "alias") + suffix, self.manifest())
                self.assertEqual(result["integrity"], "FAIL")

    def test_mixed_manifest(self):
        m = json.loads(self.manifest())
        m["artifacts"].append({"path": "missing", "sha256": self.digest})
        self.check(json.dumps(m).encode(), "FAIL")

    def test_deep_json_and_excess_entries(self):
        self.check(b"[" * 2000 + b"]" * 2000, "FAIL")
        m = json.loads(self.manifest())
        m["artifacts"] = [{"path": str(i), "sha256": self.digest} for i in range(33)]
        self.check(json.dumps(m).encode(), "FAIL")

    def test_cli_diagnostics(self):
        manifest = self.root / "manifest.json"
        cmd = [sys.executable, str(Path(__file__).with_name("validator.py"))]

        def check_error(root, expected):
            p = subprocess.run(cmd + [str(root), str(manifest)], capture_output=True, check=False, timeout=5)
            self.assertEqual(p.returncode, 1)
            self.assertEqual(p.stderr, b"")
            report = json.loads(p.stdout)
            self.assertEqual(report["error"], expected)
            self.assertEqual(report["integrity"], "FAIL")
            self.assertEqual(report["artifacts"], [])
            for field in ("execution", "authorization", "task_completion"):
                self.assertEqual(report[field], "NOT_TESTED")
            self.assertNotIn(str(self.root), p.stdout.decode())

        check_error(self.root, "MANIFEST_UNREADABLE")
        manifest.write_bytes(b"{")
        check_error(self.root, "MANIFEST_INVALID")
        manifest.write_bytes(self.manifest())
        check_error(self.root / "missing", "ROOT_UNAVAILABLE")
        check_error(str(self.root) + "/", "ROOT_INVALID")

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
