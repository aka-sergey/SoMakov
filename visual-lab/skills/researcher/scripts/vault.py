"""Small project-local evidence and asset index. Never fetch or execute source files."""
import argparse
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import sqlite3

KINDS = ('fact', 'asset')
STATES = ('verified', 'calculated', 'illustrative', 'unknown')
FIELDS = 'id kind object revision source locator rights status summary'.split()


def encode(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'), allow_nan=False)


def need(ok, message):
    if not ok:
        raise ValueError(message)


def digest(path, cache):
    if path not in cache:
        p = Path(path)
        need(p.is_file(), 'Missing file')
        h = hashlib.sha256()
        with p.open('rb') as f:
            for chunk in iter(lambda: f.read(1024 * 1024), b''):
                h.update(chunk)
        cache[path] = h.hexdigest()
    return cache[path]


def prepare(card, folder, hashes, dbpath):
    need(isinstance(card, dict), 'Expected a card object')
    need(set(card) <= set(FIELDS + ['data', 'file', 'depends', 'review_by']), 'Unexpected card field')
    for key in FIELDS:
        value = card.get(key)
        need(isinstance(value, str) and value.strip() and len(value) <= 1024, 'Invalid ' + key)
    need(card['kind'] in KINDS and card['status'] in STATES, 'Invalid kind/status')
    need(len(encode(card.get('data'))) <= 4096, 'Keep data compact')
    deps = card.get('depends', [])
    need(isinstance(deps, list) and all(isinstance(d, str) and d for d in deps), 'Invalid depends')
    need(len(deps) == len(set(deps)), 'Duplicate dependency')
    if 'review_by' in card:
        need(dt.date.fromisoformat(card['review_by']) >= dt.date.today(), 'Review date has passed')
    if 'file' in card:
        path = (folder / card['file']).resolve(strict=True)
        need(path != dbpath, 'Do not index the database itself')
        card['file'] = str(path)
        card['sha256'] = digest(str(path), hashes)
    else:
        need(card['kind'] == 'fact' and 'review_by' in card, 'Assets need files. Unpinned facts need review_by.')
    return card


def run(args, db):
    hashes, checked = {}, {}
    db.execute('CREATE TABLE IF NOT EXISTS cards(id TEXT PRIMARY KEY, body TEXT, version TEXT, search TEXT)')
    incoming = {}
    if args.cmd == 'put':
        src = Path(args.cards).resolve()
        raw = json.loads(src.read_text(encoding='utf-8-sig'))
        for c in raw if isinstance(raw, list) else [raw]:
            c = prepare(c, src.parent, hashes, Path(args.db).resolve())
            need(c['id'] not in incoming, 'Repeated id')
            incoming[c['id']] = c

    def check(key, trail=()):
        """Resolve only matching cards and their ancestors. Pin the full dependency chain."""
        if key in checked:
            return checked[key]
        need(key not in trail and len(trail) < 64, 'Cycle or excessive nesting at ' + key)
        old = db.execute('SELECT body,version FROM cards WHERE id=?', (key,)).fetchone()
        need(key in incoming or old, 'Missing card ' + key)
        c = incoming[key] if key in incoming else json.loads(old[0])
        if 'file' in c:
            need(digest(c['file'], hashes) == c['sha256'], 'Source changed for ' + key)
        if 'review_by' in c:
            need(dt.date.fromisoformat(c['review_by']) >= dt.date.today(), 'Review due for ' + key)
        pins = {d: check(d, trail + (key,))[1] for d in c.get('depends', [])}
        if key in incoming:
            c['pins'] = pins
            version = hashlib.sha256(encode(c).encode()).hexdigest()
            search = ' '.join(c[k] for k in FIELDS) + ' ' + encode(c.get('data', {}))
            if not old or version != old[1]:
                db.execute('INSERT OR REPLACE INTO cards VALUES(?,?,?,?)',
                           (key, encode(c), version, search.casefold()))
        else:
            need(c['pins'] == pins, 'Dependency changed for ' + key)
            version = old[1]
        checked[key] = (c, version)
        return checked[key]

    if args.cmd == 'put':
        for key in incoming:
            check(key)
        return {'indexed': len(incoming), 'files_hashed': len(hashes)}
    if args.cmd == 'check':
        ids = [args.id] if args.id else [r[0] for r in db.execute('SELECT id FROM cards ORDER BY id')]
    elif args.cmd == 'get':
        ids = [args.id]
    else:
        terms = args.text.casefold().split()
        need(len(terms) <= 16, 'Use a more specific query')
        where = ' AND '.join('instr(search,?)>0' for _ in terms) or '1'
        ids = (r[0] for r in db.execute('SELECT id FROM cards WHERE ' + where + ' ORDER BY id', terms))
    out, stale, count = [], {}, 0
    for key in ids:
        if args.cmd == 'find':
            meta = json.loads(db.execute('SELECT body FROM cards WHERE id=?', (key,)).fetchone()[0])
            if any(getattr(args, f) and meta[f] != getattr(args, f)
                   for f in ('kind', 'object', 'revision', 'status')):
                continue
        try:
            c, version = check(key)
        except (ValueError, OSError) as exc:
            stale[key] = str(exc) if isinstance(exc, ValueError) else 'File unavailable'
            continue
        count += 1
        if args.cmd == 'check':
            continue
        item = {k: v for k, v in c.items() if k not in ('file', 'pins')}
        if args.paths and 'file' in c:
            item['file'] = c['file']
        if args.cmd == 'get':
            item['version'] = version
        out.append(item)
        if len(out) >= args.limit:
            break
    if args.cmd == 'check':
        return {'fresh': count, 'stale': stale}
    return {'cards': out, 'stale': dict(list(stale.items())[:args.limit]), 'stale_seen': len(stale)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('db')
    parser.set_defaults(limit=3)
    cmds = parser.add_subparsers(dest='cmd', required=True)
    cmds.add_parser('put').add_argument('cards')
    cmds.add_parser('check').add_argument('id', nargs='?')
    get = cmds.add_parser('get')
    get.add_argument('id')
    search = cmds.add_parser('find')
    search.add_argument('text')
    search.add_argument('--kind', choices=KINDS)
    search.add_argument('--status', choices=STATES)
    search.add_argument('--object')
    search.add_argument('--revision')
    search.add_argument('--limit', type=int, choices=range(1, 21), default=3)
    for sub in (get, search):
        sub.add_argument('--paths', action='store_true')
    args = parser.parse_args()
    os.umask(0o077)
    try:
        if args.cmd != 'put':
            need(Path(args.db).is_file(), 'No local index')
        db = sqlite3.connect(args.db, timeout=5)
        with db:
            db.execute('BEGIN IMMEDIATE' if args.cmd == 'put' else 'BEGIN')
            result = run(args, db)
        print(encode(result))
        if (args.cmd == 'get' and not result['cards']) or (args.cmd == 'check' and result['stale']):
            return 1
    except (ValueError, OSError, TypeError, sqlite3.Error) as exc:
        print(encode({'error': str(exc) if not isinstance(exc, OSError) else 'Local file unavailable'}))
        return 2
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
