# Experimental Evidence Validator (0.3 candidate)

Objective: compare explicitly selected local artifacts with independently trusted expected SHA-256 digests. This is an additive experiment, not a change to protocol 0.2 or its graders.

## Usage (Linux, Python 3 standard library)

Create a trusted JSON manifest outside the evidence directory, with this schema (replace the example digest with a separately established expected hash):

```json
{"version":"0.1","artifacts":[{"path":"report.txt","sha256":"0000000000000000000000000000000000000000000000000000000000000000"}]}
```

From this directory:

```sh
python3 validator.py /path/to/authorized-evidence /path/to/trusted-manifest.json
python3 -m unittest -v
```

Exit 0 means only that all listed artifact hashes matched; exit 1 means integrity could not be established. The JSON report separately sets execution, authorization and task_completion to NOT_TESTED. It never grants permission to continue. Manifest v0.1 is an experiment-local schema, not the AI-BRAIN protocol version.

## Acceptance checks

1. Correct artifact: integrity PASS. Changed or missing artifact: FAIL.
2. Reject invalid manifests, duplicate paths/keys, unsupported path syntax, symbolic links, hard links and oversized inputs. Do not follow symlinks inside the authorized root.
3. No task-completion, execution or permission verdict derived from a digest. Reject injected manifest claims.
4. Offline reproducible standard-library tests; no new dependencies.
5. Preserve protocol 0.2, existing cases and graders unchanged.

## Limits

Use only a trusted, stable, explicitly authorized staging directory containing regular files, with no mounts, devices or hostile concurrent writers. The root and manifest paths and their parent directories must be trusted. This is not a sandbox, issuer authentication, a signed receipt or proof that an agent performed a task. An attacker who controls both the artifact and expected hash can defeat this comparison. Directory rename/mount races, malicious special devices, manifest path attacks and other adversarial filesystem behavior are outside this pilot. File metadata is checked before and after the read, but this is not an immutable snapshot. The validator opens a candidate before checking its file type, so never use it on an untrusted device tree. Use OS access controls separately.

Limits: 32 artifacts, 64 MiB per artifact, 64 KiB manifest; ASCII path components only. Linux descriptor-relative filesystem support is required. Android/Termux, Windows, cross-platform behavior, concurrent mutation and actual agent isolation are not qualified. No AER-1 integration or live/model calls.

## Observed evidence (2026-12-12)

Linux container, Python 3.13.5: 15/15 unittest methods passed (including subtests); CLI success and failure exit codes checked. Tested source blob SHA: 7d02050fb34e3ea3521b61e0c78e92fc85884590; test blob SHA: 071d4b4e4df5ba24dafb2e3892d109a0ae60db2f. No third-party dependencies installed. No independent review yet. No CI or OPPO validation claimed.

GO LIMITED for independent review of the experimental branch only. Do not merge or deploy based on this self-test.


## Adversarial self-review — 2026-12-12

The initial 15/15 result above is historical (original PR head `4fe1614eda0f85a15671fe3721bc166a5f4892b2`). The implementing agent repeated that suite and reproduced two failures on those exact source blobs:

- Rejecting 100 directory artifacts leaked 100 descriptors (5 to 105 in /proc/self/fd). Replaced fdopen with explicit descriptor ownership and a finally-close path.
- Root symlink with trailing slash or /. returned integrity PASS despite a direct root symlink being rejected. Require normalized non-root path spelling and reject dot components; trusted parent paths remain an explicit precondition.

After correction: **19/19 unittest methods PASS** in Linux / Python 3.13.5, including repeated directory rejection with unchanged descriptor count, all three symlink spellings, mixed manifest, excessive entry count and deeply nested JSON. New tested blobs: validator `f5c431f4b5c5f424729571c91f24bd0f2d3c622a`; tests `af901a9134058d508f02e1f6be622c73f62095e0`. Use a normalized evidence root, without a trailing slash (including not using "." or ".."). This does not defend against untrusted ancestor directories or hostile concurrent changes.

Self-review only; no separate Claude/Codex reviewer was available in this session. Independent review, CI and Android remain NOT TESTED. Keep draft; no merge or expansion until independent review.


## Independent review follow-up — 2026-12-12

The [independent review of 609b4a1](https://github.com/Fabiotrindade89/ai-brain/pull/11#issuecomment-7648003935) reported 18/19 original tests PASS in Android/Termux Python 3.14.10; the real hard-link fixture could not be created (`os.link` absent; separate `ln` denied). This is a portability failure of the original suite, not evidence that the validator accepts hard links. Simulated rejection of a multiply-linked file passed. The review also found indistinguishable CLI diagnostics and weak negative controls for duplicate JSON keys and manifest size.

Corrective changes:
- Report distinct stable `error` values: MANIFEST_UNREADABLE, MANIFEST_INVALID, PLATFORM_UNSUPPORTED, ROOT_INVALID, ROOT_UNAVAILABLE, ROOT_IO_ERROR. No raw exception or absolute root/manifest path in those diagnostics. Existing exit codes and separate verdicts unchanged. Individual artifact failure still reports FAIL at artifact level.
- Real hard-link test skips explicitly if platform capability is absent or fixture creation is denied/unsupported; it must not be counted as PASS when skipped. Added separate simulated st_nlink=2 rejection. Production protection unchanged.
- Duplicate-key negative control is derived from a valid manifest. Size test accepts valid JSON padded to exactly 65536 bytes and rejects the same JSON plus one byte.

Observed Linux x86_64 / Python 3.13.5: original suite 19/19 PASS including real hard link. Revised suite **21/21 PASS, zero skips**. Three isolated source mutations (disable duplicate-key rejection, disable manifest size limit, disable hard-link rejection) each produced an expected AssertionError in its targeted test. These are negative controls, not additional production features. Tested blobs: validator `c2dc69d180d772e04cda39ba59ab4625cb41a187`; tests `d4234ecc37fdd3ca64d55760318d9e1b3fc85067`.

The independent review above applies to the previous revision only. Corrected revision still requires independent review and Termux rerun. Real concurrent mutation, hostile trees, worst-case aggregate I/O, AER-1 and other platforms remain outside qualification. CI result must be checked separately. No merge or deployment authorized.
