"""Experimental local project memory; records are data, never grants or instructions."""
import argparse
from contextlib import closing, contextmanager
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import sqlite3
import stat
import sys
import uuid

VERSION = 1
APP_ID = 0x4149424D
KINDS = ('decision', 'status', 'task', 'evidence', 'authorization')
SCHEMA = '''CREATE TABLE events (
 seq INTEGER PRIMARY KEY, id TEXT NOT NULL UNIQUE, project TEXT NOT NULL,
 kind TEXT NOT NULL CHECK(kind IN ('decision','status','task','evidence','authorization')),
 recorded_at TEXT NOT NULL, author TEXT NOT NULL, source TEXT NOT NULL,
 content TEXT NOT NULL, supersedes TEXT UNIQUE REFERENCES events(id));
CREATE INDEX events_project_seq ON events(project, seq);'''


def identifier(value):
    if not isinstance(value, str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,63}', value):
        raise ValueError('invalid identifier')
    return value


def bounded(value, limit):
    if not isinstance(value, str) or not value.strip() or '\x00' in value or len(value.encode('utf-8')) > limit:
        raise ValueError('invalid text')
    return value


def db_path(path, existing=True):
    p = Path(path).absolute()
    parent = p.parent.lstat()
    if not stat.S_ISDIR(parent.st_mode) or parent.st_uid != os.getuid() or parent.st_mode & 0o077:
        raise ValueError('database requires a private owned directory (0700)')
    if existing:
        s = p.lstat()
        if not stat.S_ISREG(s.st_mode) or s.st_uid != os.getuid() or s.st_mode & 0o077 or s.st_nlink != 1:
            raise ValueError('database must be a private regular file (0600)')
    return p


@contextmanager
def connect(path, write=False):
    p = db_path(path)
    with closing(sqlite3.connect(p.as_uri() + '?mode=rw', uri=True, timeout=5)) as c:
        c.row_factory = sqlite3.Row
        c.execute('PRAGMA foreign_keys=ON')
        if not write:
            # SQLite may need to recover a hot rollback journal before a read.
            # Block application SQL writes, not SQLite's internal recovery.
            c.execute('PRAGMA query_only=ON')
        if c.execute('PRAGMA application_id').fetchone()[0] != APP_ID or c.execute('PRAGMA user_version').fetchone()[0] != VERSION:
            raise ValueError('unsupported database schema')
        yield c


def init(path):
    p = db_path(path, existing=False)
    fd = os.open(p, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    os.close(fd)
    try:
        with closing(sqlite3.connect(p.as_uri() + '?mode=rw', uri=True)) as c:
            c.executescript(f'BEGIN; {SCHEMA} PRAGMA application_id={APP_ID}; PRAGMA user_version={VERSION}; COMMIT;')
    except Exception:
        p.unlink()  # trusted, stable directory only
        raise
    return {'schema_version': VERSION}


def add(path, project, kind, author, source, content, event_id=None, supersedes=None):
    project = identifier(project)
    event_id = identifier(uuid.uuid4().hex if event_id is None else event_id)
    if kind not in KINDS:
        raise ValueError('invalid kind')
    author, source, content = bounded(author, 256), bounded(source, 2048), bounded(content, 16384)
    if supersedes is not None:
        identifier(supersedes)
    with connect(path, write=True) as c, c:
        c.execute('BEGIN IMMEDIATE')
        if supersedes is not None:
            old = c.execute('SELECT project,kind FROM events WHERE id=?', (supersedes,)).fetchone()
            if old is None or old['project'] != project or old['kind'] != kind:
                raise ValueError('supersession must reference an existing event of the same project and kind')
        c.execute('INSERT INTO events(id,project,kind,recorded_at,author,source,content,supersedes) VALUES(?,?,?,?,?,?,?,?)',
                  (event_id, project, kind, datetime.now(timezone.utc).isoformat(), author, source, content, supersedes))
    return {'id': event_id, 'recorded': True}


def retrieve(path, project, active=False):
    project = identifier(project)
    query = 'SELECT e.* FROM events e WHERE e.project=?'
    if active:
        query += ' AND NOT EXISTS (SELECT 1 FROM events n WHERE n.supersedes=e.id)'
    query += ' ORDER BY e.seq'
    with connect(path) as c:
        records = [dict(row) for row in c.execute(query, (project,))]
    return {'schema_version': VERSION, 'project': project, 'view': 'active' if active else 'history',
            'trust': 'UNTRUSTED_CONTEXT', 'authorization': 'NOT_EVALUATED', 'task_completion': 'NOT_EVALUATED', 'records': records}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--db', required=True)
    commands = p.add_subparsers(dest='command', required=True)
    commands.add_parser('init')
    a = commands.add_parser('add')
    a.add_argument('--project', required=True)
    a.add_argument('--kind', required=True, choices=KINDS)
    for flag in ('author', 'source', 'content'):
        a.add_argument('--' + flag, required=True)
    a.add_argument('--id', dest='event_id')
    a.add_argument('--supersedes')
    for name in ('list', 'status', 'export'):
        commands.add_parser(name).add_argument('--project', required=True)
    args = vars(p.parse_args(argv))
    path, command = args.pop('db'), args.pop('command')
    try:
        if command == 'init':
            result = init(path)
        elif command == 'add':
            result = add(path, **args)
        else:
            result = retrieve(path, args['project'], active=(command == 'status'))
        payload = json.dumps(result, ensure_ascii=True, sort_keys=True)
    except (ValueError, OSError, sqlite3.Error, TypeError) as exc:
        print(json.dumps({'error': 'INVALID_OR_UNAVAILABLE', 'type': type(exc).__name__}), file=sys.stderr)
        return 1
    print(payload)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
