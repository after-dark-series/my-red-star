"""Deterministic, whole-project maintenance with a frozen plan and a stop condition."""
import argparse
import gzip
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import tempfile
import time
import zipfile
import yaml

from orchestrator.planning import locked
from orchestrator.asset_storage import required, worker_running

VERSION = 1
POLICY = 'orchestrator/purge_policy.json'
STATE = 'cache/purge'
REPORT = 'exports/maintenance/purge'
RULES = ('screen-cache', 'exact-file-duplicate', 'exact-archive-member', 'historical-metadata-gzip')
PROTECTED = ('.git', '.venv', 'venv', 'node_modules')
IMAGE = ('.png', '.jpg', '.jpeg')


def encoded(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':')) + '\n').encode()


def digest(data):
    return hashlib.sha256(data).hexdigest()


def confined(root, name):
    relative = Path(name)
    if relative.is_absolute() or '..' in relative.parts or '\\' in str(relative):
        raise ValueError(f'Invalid project path: {name}')
    path = root / relative
    if not path.resolve().is_relative_to(root):
        raise ValueError(f'Path escapes project: {name}')
    return path


def atomic(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix='.purge-', dir=path.parent)
    try:
        with os.fdopen(fd, 'wb') as stream:
            stream.write(data)
        os.replace(temporary, path)
    finally:
        Path(temporary).unlink(missing_ok=True)


def create(path, data):
    """Publish a complete file exclusively, without changing an existing target."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix='.purge-new-', dir=path.parent)
    try:
        with os.fdopen(fd, 'wb') as stream:
            stream.write(data)
        os.link(temporary, path)
    finally:
        Path(temporary).unlink(missing_ok=True)


def policy(root):
    value = {'version': 1, 'grace_hours': 1, 'metadata_min_bytes': 16384, 'keep': []}
    path = root / POLICY
    if path.is_file():
        supplied = json.loads(path.read_text())
        if set(supplied) - set(value):
            raise ValueError('Unknown purge policy fields.')
        value.update(supplied)
    if value['version'] != VERSION or not isinstance(value['grace_hours'], (int, float)) or value['grace_hours'] < 1:
        raise ValueError('Unsupported policy or grace period shorter than one hour.')
    if not isinstance(value['metadata_min_bytes'], int) or value['metadata_min_bytes'] < 1024:
        raise ValueError('Invalid metadata size threshold.')
    if not isinstance(value['keep'], list):
        raise ValueError('keep must be a list of exact project paths.')
    for name in value['keep']:
        confined(root, name)
    return value


def historical(name):
    p = Path(name)
    return (name.startswith('cache/codex/') or name.startswith('00_draft/archive/') and (
        p.name.startswith(('before', 'old', 'after', 'candidate', 'proposed', 'staged', 'baseline', 'write-')) or
        any(x in p.parts for x in ('before', 'stage', 'payload', 'metadata-before'))))


def mutable(name):
    return (name.startswith(('cache/codex/', 'cache/previews/')) or
            name.startswith('exports/') and not name.startswith(REPORT + '/') or
            name.startswith('00_draft/archive/') and any(x in Path(name).parts for x in ('stage', 'payload', 'before')) or
            historical(name))


def area(name):
    parts = Path(name).parts
    if parts[0] == '_local_assets':
        parts = parts[1:]
    return '/'.join(parts[:2]) if parts[0] == '04_objects' else parts[0]


class Hashes:
    """Only a bounded index of hashes, never image contents or copies."""
    def __init__(self, root):
        self.root = root
        self.path = root / STATE / 'hashes.json'
        self.old = json.loads(self.path.read_text()) if self.path.is_file() else {}
        self.new = {}

    def get(self, name):
        path = confined(self.root, name)
        st = path.stat()
        stamp = [st.st_size, st.st_mtime_ns, st.st_ctime_ns, st.st_ino]
        previous = self.old.get(name)
        value = previous[1] if previous and previous[0] == stamp else digest(path.read_bytes())
        self.new[name] = [stamp, value]
        return value

    def save(self):
        atomic(self.path, encoded(self.new))


def protection(root):
    text, guards, pins, errors = [], {}, set(), []
    for folder in ('02_pages', '04_objects', '05_masks', 'orchestrator', 'render', 'server', 'marker', 'docs', 'prompts'):
        for path in sorted((root / folder).rglob('*')):
            if not path.is_file() or path.suffix not in ('.xml', '.yaml', '.yml', '.json', '.py', '.js', '.md', '.html'):
                continue
            if any(x in path.parts for x in ('node_modules', '__pycache__')):
                continue
            raw = path.read_bytes()
            name = path.relative_to(root).as_posix()
            guards[name] = digest(raw)
            text.append(raw.decode('utf-8', errors='replace'))
    documents = sorted(set(root.glob('*.md')) | {root / '00_draft/plot.md'} |
                       {p for p in (root / 'exports').rglob('*.md') if not p.is_relative_to(root / REPORT)})
    for path in documents:
        if not path.is_file():
            continue
        raw = path.read_bytes()
        guards[path.relative_to(root).as_posix()] = digest(raw)
        content = raw.decode('utf-8', errors='replace')
        text.append(content)
        # Public review documents often link to an image relative to the document.
        for angle, plain in re.findall(r'\]\((?:<([^>]+)>|([^\s)]+))', content):
            target = (angle or plain).split('#', 1)[0]
            if target and ':' not in target:
                linked = (path.parent / target).resolve()
                if linked.is_relative_to(root):
                    text.append(linked.relative_to(root).as_posix())
    try:
        pins.update(required(root))
    except (OSError, ValueError, RuntimeError, yaml.YAMLError) as exc:
        errors.append('Cannot verify current artwork dependencies: ' + str(exc))
    archive = root / '00_draft/archive'
    for path in sorted(archive.rglob('reproducible-preview-recipes.json')):
        data = json.loads(path.read_text())
        for row in data.get('matches', []):
            recipe = row['recipe']
            pins.add(recipe['xml'])
            pins.update(source['path'] for source in recipe['sources'])
    for path in sorted(archive.rglob('verification-external.json')):
        data = json.loads(path.read_text())
        if data.get('status') == 'completed':
            pins.update(row.get('verified_project_copy', row.get('project_copy', ''))
                        for row in data.get('removed_files', []))
    # A previous removal receipt must keep its restoration path valid on later runs.
    for path in sorted((root / REPORT / 'runs').glob('*.json')):
        for op in json.loads(path.read_text()).get('operations', []):
            pins.update(op[k] for k in ('retained_copy', 'archive', 'destination') if k in op)
    return '\n'.join(text), guards, pins, errors


def inventory(root):
    rows = []
    for base, directories, files in os.walk(root, followlinks=False):
        for directory in sorted(list(directories)):
            path = Path(base) / directory
            name = path.relative_to(root).as_posix()
            if name in (STATE, REPORT):
                directories.remove(directory)
                continue
            if directory in PROTECTED or path.is_symlink():
                directories.remove(directory)
                count, size = 0, 0
                if not path.is_symlink():
                    for child_base, _, child_files in os.walk(path, followlinks=False):
                        for f in child_files:
                            p = Path(child_base) / f
                            if not p.is_symlink():
                                count += 1
                                size += p.stat().st_size
                rows.append({'path': name, 'bytes': size, 'files': count, 'aggregate': True,
                             'state': 'keep', 'reason': 'protected repository/environment namespace'})
        directories.sort()
        for filename in sorted(files):
            path = Path(base) / filename
            name = path.relative_to(root).as_posix()
            st = path.lstat()
            rows.append({'path': name, 'bytes': st.st_size, 'mtime_ns': st.st_mtime_ns,
                         'symlink': path.is_symlink()})
    return sorted(rows, key=lambda row: row['path'])


def scan(root, *, as_of=None):
    root = Path(root).resolve()
    confined(root, STATE)
    confined(root, REPORT)
    settings = policy(root)
    as_of = time.time() if as_of is None else as_of
    text, guards, pins, errors = protection(root)
    pins.update(settings['keep'])
    rows = inventory(root)
    hashes = Hashes(root)
    reference_file = root / STATE / 'references.json'
    previous_references = json.loads(reference_file.read_text()) if reference_file.is_file() else {}
    text_signature = digest(text.encode())
    reference_cache = previous_references.get('paths', {}) if previous_references.get('text') == text_signature else {}
    checked_references = {}

    def referenced(name):
        value = reference_cache.get(name)
        if value is None:
            value = name in text
        checked_references[name] = value
        return value

    candidates, groups, archives = {}, {}, {}
    cutoff = as_of - settings['grace_hours'] * 3600
    for row in rows:
        name, suffix = row['path'], Path(row['path']).suffix.lower()
        if row.get('aggregate'):
            continue
        row['area'] = area(name)
        if row['symlink'] or Path(name).name.startswith('.env'):
            row.update(state='keep', reason='symlink or private configuration')
        elif suffix in ('.ora', '.zip'):
            row.update(state='keep', reason='editable/export archive retained')
        elif suffix == '.gz' and name.startswith(('00_draft/', 'cache/codex/')):
            row.update(state='keep', reason='losslessly preserved history retained')
        elif name.startswith(('03_composition/', '04_objects/', '05_masks/', '_local_assets/')):
            logical = name.removeprefix('_local_assets/')
            if suffix not in IMAGE:
                row.update(state='keep', reason='source-library metadata or non-raster source retained')
            else:
                row.update(state='keep' if logical in pins else 'review',
                           reason='required artwork/reference/ancestor' if logical in pins else 'source-library variant; artistic decision required')
        elif not mutable(name):
            row.update(state='keep', reason='outside automatic maintenance rules')
        elif name in pins or referenced(name):
            row.update(state='keep', reason='referenced input, recovery source or explicit pin')
        elif row['mtime_ns'] / 1e9 > cutoff:
            row.update(state='defer', reason='recent work within configured grace period')
        else:
            row.update(state='review', reason='unique working artifact; no disposal proof')
            candidates[name] = row
        if suffix in IMAGE and not row['symlink']:
            row['sha256'] = hashes.get(name)
            groups.setdefault(row['sha256'], []).append(row)
        if suffix in ('.ora', '.zip') and name.startswith('exports/') and not row['symlink']:
            try:
                archive_hash = hashes.get(name)
                with zipfile.ZipFile(root / name) as z:
                    for member in sorted(z.infolist(), key=lambda item: item.filename):
                        if member.filename.lower().endswith('.png') and member.file_size <= 128 * 1024 * 1024:
                            key = digest(z.read(member))
                            archives.setdefault(key, {'archive': name, 'archive_sha256': archive_hash,
                                                       'member': member.filename})
            except (OSError, ValueError, zipfile.BadZipFile):
                row.update(state='review', reason='archive could not be verified; retained')
    actions = {}

    def rank(row):
        name = row['path']
        return (0 if name.startswith(('03_composition/', '04_objects/', '05_masks/', '_local_assets/', 'prompts/references/'))
                else 1 if row['state'] == 'keep' else 2 if name.startswith('exports/') else 3, name)

    for key, group in sorted(groups.items()):
        possible = [row for row in group if row['path'] in candidates]
        keepers = [row for row in group if row not in possible and
                   not row['path'].startswith(('06_print/', 'cache/previews/'))]
        # A younger work file is never the sole justification for removing an older original.
        keepers = [row for row in keepers if row['state'] != 'defer']
        if not keepers and key not in archives and possible:
            chosen = min(possible, key=rank)
            keepers = [chosen]
            possible = [row for row in possible if row is not chosen]
        for row in possible:
            if keepers:
                target = min(keepers, key=rank)
                proof = {'rule': 'exact-file-duplicate', 'retained_copy': target['path'], 'retained_sha256': key}
            elif key in archives:
                proof = {'rule': 'exact-archive-member', **archives[key]}
            else:
                continue
            actions[row['path']] = {**row, **proof, 'action': 'delete'}
    for name, row in sorted(candidates.items()):
        if name in actions:
            continue
        path = Path(name)
        if name.startswith('cache/previews/') and path.suffix == '.bin':
            actions[name] = {**row, 'sha256': hashes.get(name), 'rule': 'screen-cache', 'action': 'delete'}
        elif historical(name) and path.suffix in ('.xml', '.yaml', '.yml', '.json', '.md') and row['bytes'] >= settings['metadata_min_bytes']:
            raw = (root / name).read_bytes()
            compressed = gzip.compress(raw, compresslevel=9, mtime=0)
            destination = name + '.gz'
            if (root / destination).exists():
                try:
                    if gzip.decompress((root / destination).read_bytes()) != raw:
                        continue
                except (OSError, EOFError):
                    continue
            if len(compressed) < len(raw):
                actions[name] = {**row, 'sha256': digest(raw), 'rule': 'historical-metadata-gzip',
                                 'action': 'compress', 'destination': destination,
                                 'compressed_bytes': len(compressed), 'compressed_sha256': digest(compressed)}
    if errors:
        actions = {}
    for row in rows:
        if row['path'] in actions:
            row.update(state=actions[row['path']]['action'], reason=actions[row['path']]['rule'])
    totals, areas = {}, {}
    for row in rows:
        state = row['state']
        for table, key in ((totals, state), (areas, row.get('area', row['path']))):
            bucket = table.setdefault(key, {'files': 0, 'bytes': 0, 'states': {}})
            bucket['files'] += row.get('files', 1)
            bucket['bytes'] += row['bytes']
            bucket['states'][state] = bucket['states'].get(state, 0) + row.get('files', 1)
    # Volatile process/bytecode state is inventoried but never invalidates an artwork plan.
    frozen = [{k: row[k] for k in ('path', 'bytes', 'mtime_ns', 'sha256') if k in row}
              for row in rows if not row.get('aggregate') and not row['path'].startswith(('cache/locks/', 'cache/server/', 'cache/python/'))
              and '__pycache__' not in Path(row['path']).parts]
    engine = digest(Path(__file__).read_bytes())
    signature = digest(encoded({'policy': settings, 'engine': engine, 'files': frozen, 'guards': guards}))
    hashes.save()
    atomic(reference_file, encoded({'text': text_signature, 'paths': checked_references}))
    return {'version': VERSION, 'engine_sha256': engine, 'root': str(root), 'as_of': as_of, 'inventory_id': signature,
            'policy': settings, 'rules': list(RULES), 'operations': [actions[n] for n in sorted(actions)],
            'summary': totals, 'areas': areas, 'entries': rows, 'guard_hashes': guards,
            'errors': errors, 'automatic_scope_complete': not actions and not errors,
            'outside_scope': ['external files without exact explicit approval', 'Git history', 'artistic rejection of unique artwork']}


def save_report(root, plan, outcome=None):
    folder = confined(root, REPORT)
    folder.mkdir(parents=True, exist_ok=True)
    public = {k: v for k, v in plan.items() if k != 'entries'}
    atomic(folder / 'plan.json', encoded(public))
    atomic(folder / 'inventory.json.gz', gzip.compress(encoded(plan['entries']), mtime=0))
    if outcome is None and (folder / 'status.json').is_file():
        outcome = json.loads((folder / 'status.json').read_text()).get('last_result')
    public['last_result'] = outcome
    atomic(folder / 'status.json', encoded(public))
    lines = ['# Deterministický purge', '',
             f'Inventář: `{plan["inventory_id"]}`. Stejná data a stejná pravidla dávají stejný plán.', '',
             '| Stav | Soubory | MiB |', '|---|---:|---:|']
    for state, bucket in sorted(plan['summary'].items()):
        lines.append(f'| {state} | {bucket["files"]} | {bucket["bytes"]/1048576:.2f} |')
    lines += ['', f'Automaticky způsobilých operací zbývá: **{len(plan["operations"])}**.',
              'Ruční rozhodnutí a odložená práce jsou uvedeny zvlášť. Nejsou tvrzením, že vše je zbytečné.', '',
              '| Oblast | Soubory | MiB | Stavy |', '|---|---:|---:|---|']
    for name, bucket in sorted(plan['areas'].items()):
        lines.append(f'| {name} | {bucket["files"]} | {bucket["bytes"]/1048576:.2f} | {bucket["states"]} |')
    lines += ['', '[Přesný plán](plan.json) · [Kompletní inventář](inventory.json.gz) · [Stav](status.json)', '']
    if outcome:
        lines += [f'Poslední výsledek: `{outcome}`.', '']
    atomic(folder / 'README.md', '\n'.join(lines).encode())


def file_hash(root, name):
    return digest(confined(root, name).read_bytes())


def verify_proof(root, op):
    if op['rule'] == 'exact-file-duplicate':
        return file_hash(root, op['retained_copy']) == op['sha256']
    if op['rule'] == 'exact-archive-member':
        path = confined(root, op['archive'])
        if digest(path.read_bytes()) != op['archive_sha256']:
            return False
        with zipfile.ZipFile(path) as z:
            return digest(z.read(op['member'])) == op['sha256']
    if op['action'] == 'compress':
        return digest(gzip.decompress(confined(root, op['destination']).read_bytes())) == op['sha256']
    return op['rule'] == 'screen-cache'


def recover(root):
    """Finish a validated commit, or roll back an interrupted staging phase."""
    path = confined(root, STATE) / 'transaction.json'
    if not path.is_file():
        return
    journal = json.loads(path.read_text())
    if journal['phase'] == 'committing':
        if journal.get('receipt'):
            atomic(root / REPORT / 'runs' / (journal['inventory_id'] + '.json'), encoded(journal['receipt']))
        rollback = confined(root, STATE + '/rollback')
        if rollback.exists():
            shutil.rmtree(rollback)
    else:
        for item in reversed(journal['moves']):
            if not mutable(item['path']):
                raise ValueError('Invalid recovery destination.')
            source, staged = confined(root, item['path']), confined(root, item['staged'])
            if staged.exists():
                if source.exists():
                    raise ValueError(f'Concurrent recovery conflict; preserved both: {item["path"]}')
                source.parent.mkdir(parents=True, exist_ok=True)
                os.replace(staged, source)
        for item in journal['created']:
            target = confined(root, item['path'])
            if item.get('owned') and target.is_file() and digest(target.read_bytes()) == item['sha256']:
                target.unlink()
        rollback = confined(root, STATE + '/rollback')
        if rollback.exists():
            shutil.rmtree(rollback)
    path.unlink()


def _apply(root, approved):
    if worker_running(root):
        raise ValueError('Generation is running; nothing was removed.')
    recover(root)
    fresh = scan(root, as_of=approved['as_of'])
    if (fresh['operations'] != approved['operations'] or fresh['guard_hashes'] != approved['guard_hashes']
            or fresh['policy'] != approved['policy'] or fresh['engine_sha256'] != approved['engine_sha256']):
        raise ValueError('Project or policy changed since the plan; create a fresh plan. Nothing was removed.')
    if fresh['errors']:
        raise ValueError('; '.join(fresh['errors']))
    operations = fresh['operations']
    if not operations:
        outcome = {'deleted': 0, 'compressed': 0, 'logical_savings_bytes': 0,
                   'remaining_eligible': 0, 'complete_under_policy': fresh['automatic_scope_complete']}
        save_report(root, fresh, outcome)
        return outcome
    names = {op['path'] for op in operations}
    if any(op.get('retained_copy') in names for op in operations):
        raise ValueError('A retained copy is also selected for deletion.')
    journal_path = root / STATE / 'transaction.json'
    journal = {'phase': 'staging', 'inventory_id': fresh['inventory_id'], 'moves': [], 'created': []}
    savings, removed, compressed = 0, 0, 0
    try:
        for op in operations:
            if not mutable(op['path']):
                raise ValueError('Protected source cannot be mutated.')
            source = confined(root, op['path'])
            if file_hash(root, op['path']) != op['sha256']:
                raise ValueError('File changed during maintenance.')
            if op['action'] == 'compress':
                destination = confined(root, op['destination'])
                if not destination.exists():
                    data = gzip.compress(source.read_bytes(), compresslevel=9, mtime=0)
                    item = {'path': op['destination'], 'sha256': digest(data), 'owned': False}
                    journal['created'].append(item)
                    atomic(journal_path, encoded(journal))
                    create(destination, data)
                    item['owned'] = True
                    atomic(journal_path, encoded(journal))
                compressed += 1
                savings += op['bytes'] - destination.stat().st_size
            else:
                removed += 1
                savings += op['bytes']
            if not verify_proof(root, op):
                raise ValueError('Retained source proof changed; transaction rolled back.')
            staged_name = str(Path(STATE) / 'rollback' / op['path'])
            staged = confined(root, staged_name)
            staged.parent.mkdir(parents=True, exist_ok=True)
            journal['moves'].append({'path': op['path'], 'staged': staged_name})
            atomic(journal_path, encoded(journal))
            os.replace(source, staged)
        if any(file_hash(root, name) != expected for name, expected in fresh['guard_hashes'].items()):
            raise ValueError('Current project inputs changed during maintenance.')
        if any(not verify_proof(root, op) for op in operations):
            raise ValueError('Preserved-copy verification failed.')
        journal['receipt'] = {'before_inventory': fresh['inventory_id'], 'operations': operations,
                              'result': {'deleted': removed, 'compressed': compressed,
                                         'logical_savings_bytes': savings, 'validated': True}}
        journal['phase'] = 'committing'
        atomic(journal_path, encoded(journal))
    except Exception:
        recover(root)
        raise
    recover(root)
    after = scan(root, as_of=approved['as_of'])
    outcome = {'deleted': removed, 'compressed': compressed, 'logical_savings_bytes': savings,
               'remaining_eligible': len(after['operations']), 'complete_under_policy': after['automatic_scope_complete']}
    if operations:
        atomic(root / REPORT / 'runs' / (fresh['inventory_id'] + '.json'), encoded(
            {'before_inventory': fresh['inventory_id'], 'operations': operations, 'result': outcome}))
    save_report(root, after, outcome)
    return outcome


def apply(root, plan):
    root = Path(root).resolve()
    if plan['root'] != str(root):
        raise ValueError('Plan belongs to a different project.')
    with locked(root):
        return _apply(root, plan)


def run(root):
    root = Path(root).resolve()
    with locked(root):
        recover(root)
        plan = scan(root)
        save_report(root, plan)
        return _apply(root, plan)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=('plan', 'apply', 'run', 'status'))
    parser.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument('--plan', type=Path)
    args = parser.parse_args()
    root = args.root.resolve()
    try:
        if args.command == 'plan':
            with locked(root):
                plan = scan(root)
                save_report(root, plan)
            result = {'inventory': plan['inventory_id'], 'eligible': len(plan['operations']),
                      'summary': plan['summary'], 'errors': plan['errors']}
        elif args.command == 'apply':
            path = args.plan or root / REPORT / 'plan.json'
            result = apply(root, json.loads(path.read_text()))
        elif args.command == 'run':
            result = run(root)
        else:
            result = json.loads((root / REPORT / 'status.json').read_text())
            result = {k: result[k] for k in ('inventory_id', 'as_of', 'summary', 'automatic_scope_complete', 'last_result')}
        print(json.dumps(result, ensure_ascii=False, indent=2))
    except (OSError, ValueError, RuntimeError) as exc:
        raise SystemExit('Purge stopped safely: ' + str(exc)) from None


if __name__ == '__main__':
    main()
