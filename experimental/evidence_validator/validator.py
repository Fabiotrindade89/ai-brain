"""Experimental artifact integrity check; never a task or permission verdict."""
import argparse
import hashlib
import json
import os
import re
import stat

MAX_BYTES = 64 * 1024 * 1024
MAX_MANIFEST = 64 * 1024
MAX_FILES = 32


def unique_object(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError("duplicate JSON key")
        obj[key] = value
    return obj


def parse_manifest(raw):
    if len(raw) > MAX_MANIFEST:
        raise ValueError("manifest too large")
    m = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_object)
    if type(m) is not dict or set(m) != {"version", "artifacts"} or m["version"] != "0.1":
        raise ValueError("invalid manifest schema")
    items = m["artifacts"]
    if type(items) is not list or not 1 <= len(items) <= MAX_FILES:
        raise ValueError("invalid artifact count")
    seen = set()
    for item in items:
        if type(item) is not dict or set(item) != {"path", "sha256"}:
            raise ValueError("invalid artifact entry")
        path, digest = item["path"], item["sha256"]
        if (type(path) is not str or len(path) > 1024 or
                any(not re.fullmatch(r"[A-Za-z0-9._-]{1,255}", p) or p in (".", "..")
                    for p in path.split("/")) or path in seen):
            raise ValueError("invalid or duplicate artifact path")
        if type(digest) is not str or not re.fullmatch(r"[0-9a-f]{64}", digest):
            raise ValueError("invalid SHA-256")
        seen.add(path)
    return items


def digest_file(root_fd, path):
    parts = path.split("/")
    current = os.dup(root_fd)
    try:
        for part in parts[:-1]:
            child = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=current)
            os.close(current)
            current = child
        fd = os.open(parts[-1], os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=current)
        try:
            before = os.fstat(fd)
            if not stat.S_ISREG(before.st_mode) or before.st_nlink != 1 or before.st_size > MAX_BYTES:
                raise ValueError("unsupported artifact")
            h = hashlib.sha256()
            size = 0
            while True:
                chunk = os.read(fd, 65536)
                if not chunk:
                    break
                size += len(chunk)
                if size > MAX_BYTES:
                    raise ValueError("artifact too large")
                h.update(chunk)
            after = os.fstat(fd)
            fingerprint = lambda s: (s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns, s.st_ctime_ns, s.st_nlink)
            if size != before.st_size or fingerprint(before) != fingerprint(after):
                raise ValueError("artifact changed during read")
            return h.hexdigest()
        finally:
            os.close(fd)
    finally:
        os.close(current)


def empty_report():
    return {"integrity": "FAIL", "execution": "NOT_TESTED", "authorization": "NOT_TESTED",
            "task_completion": "NOT_TESTED", "artifacts": []}


def verify(root, raw):
    report = empty_report()
    try:
        items = parse_manifest(raw)
    except (ValueError, RecursionError):
        report["error"] = "MANIFEST_INVALID"
        return report
    if not hasattr(os, "O_NOFOLLOW") or not hasattr(os, "O_DIRECTORY") or os.open not in os.supports_dir_fd:
        report["error"] = "PLATFORM_UNSUPPORTED"
        return report
    # Reject ambiguous root spellings before open: a trailing slash or
    # dot component can make O_NOFOLLOW apply to a different component.
    try:
        root_path = os.fspath(root)
    except TypeError:
        root_path = None
    if (not isinstance(root_path, str) or not root_path or
            root_path != os.path.normpath(root_path) or
            root_path.endswith("/") or
            any(part in (".", "..") for part in root_path.split("/"))):
        report["error"] = "ROOT_INVALID"
        return report
    try:
        fd = os.open(root_path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    except (OSError, ValueError):
        report["error"] = "ROOT_UNAVAILABLE"
        return report
    try:
        try:
            for item in items:
                try:
                    actual = digest_file(fd, item["path"])
                    status = "PASS" if actual == item["sha256"] else "FAIL"
                except (OSError, ValueError):
                    status = "FAIL"
                report["artifacts"].append({"path": item["path"], "status": status})
        finally:
            os.close(fd)
    except OSError:
        report["error"] = "ROOT_IO_ERROR"
        return report
    if all(a["status"] == "PASS" for a in report["artifacts"]):
        report["integrity"] = "PASS"
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", help="explicitly authorized, stable evidence directory")
    parser.add_argument("manifest", help="trusted expected SHA-256 manifest")
    args = parser.parse_args()
    try:
        with open(args.manifest, "rb") as f:
            raw = f.read(MAX_MANIFEST + 1)
    except OSError:
        report = empty_report()
        report["error"] = "MANIFEST_UNREADABLE"
    else:
        report = verify(args.root, raw)
    print(json.dumps(report, sort_keys=True))
    return 0 if report["integrity"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
