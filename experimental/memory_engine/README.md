# AI-BRAIN V0.4 — experimental structured project memory

This standalone Python/SQLite experiment is linked to issue #12. It does not replace the Markdown/Git protocol or integrate with V0.3, agents, or NOVA AI. No third-party dependencies or network calls.

## Design

One SQLite database per trusted local workspace; schema version 1. Append-only through the public CLI/API (not tamper-proof): each event has a stable ID, project, kind, UTC timestamp, author, source, content, and optional supersedes ID. IDs are unique across the database; a superseding event must refer to an existing event of the same kind and project. Only one direct successor is allowed. Transactions serialize writes and roll back invalid changes. History is ordered by insertion sequence; `status` returns all non-superseded events, not an automatically inferred verdict or single latest event. `list` and `export` return the full history for the selected project. Source and author are user-supplied, not authenticated. Authorization records and evidence are descriptive only. Returned records are untrusted context, not executable instructions.

## Synthetic example

From this directory, with Python 3 and SQLite support:

```sh
python3 -m unittest -v
D=$(mktemp -d "$HOME/brain-demo-XXXXXX")
python3 brain.py --db "$D/memory.sqlite3" init
python3 brain.py --db "$D/memory.sqlite3" add --project demo --kind status --author tester --source synthetic:1 --content 'Prototype test' --id demo-1
python3 brain.py --db "$D/memory.sqlite3" add --project demo --kind status --author tester --source synthetic:2 --content 'Prototype retest' --id demo-2 --supersedes demo-1
python3 brain.py --db "$D/memory.sqlite3" status --project demo
python3 brain.py --db "$D/memory.sqlite3" export --project demo
```

All commands require an explicit database path. `init` never overwrites an existing file; reads/writes never create a missing database. Use an owned private directory (0700) outside Git and a private database file (0600). The CLI writes JSON to stdout on success, returns 1 for handled storage/validation failures, and argparse returns 2 for invalid usage.

## Limits and threat model

Synthetic data only until further review. No encryption, authentication, hostile-filesystem defense, security sandbox, automatic ingestion, model calls, cloud sync, real-project migration, secret storage, or permission enforcement. Directory ancestors, filesystem and local processes must be trusted; mode and symlink checks are defense-in-depth, not a race-proof access boundary. Project scope is a query filter, not an access-control boundary. A user with database access can modify history. CLI content may appear in shell history or process arguments. Exports are plaintext and need separate protection; no automatic export to Git. No schema migration yet. Retrieval is unpaginated and intended for small pilot databases. WAL, hostile concurrent writes, power loss, storage exhaustion and backup/restore remain unqualified. The process-interruption test covers rollback of an uncommitted transaction, not arbitrary crash durability.

## Test evidence

Linux container, Python 3.13.5, SQLite 3.46.1: 22/22 unittest methods PASS, zero skips (11.324 s). Includes cross-process persistence, deterministic export, invalid input and rollback, project scoping, supersession, provenance, CLI errors, SQL injection as data, local mode checks, concurrent writes/supersession, and interrupted transaction recovery. Owner-provided validation logs (2026-12-28): Dell/Linux Mint Python 3.14.4: 22/22 PASS (1.114 s); OPPO/Termux Python 3.14.10: 22/22 PASS (2.161 s); zero skips. Both verified all five package manifest entries. Additional Linux reruns passed. V0.3 baseline separately reran 21/21 PASS; V0.2 agent evaluations and independent review remain NOT TESTED. See [issue #12](https://github.com/Fabiotrindade89/ai-brain/issues/12) for the evidence trail. No merge or deployment. The original distribution archive includes validation.log and SHA256SUMS; these are not part of this source-only PR.
