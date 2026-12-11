#!/usr/bin/env python3
"""Offline structural burden experiment over saved repository trajectories."""
from __future__ import annotations
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import hashlib
import json
import math
import os
from pathlib import Path, PurePosixPath
import sys
import tarfile
import time
from urllib.parse import quote
import tempfile
from functools import lru_cache

ROOT = Path(__file__).resolve().parent
WORK = ROOT.parent
OUT = ROOT / 'evidence/repo-burden-study-v1'
sys.path.insert(0, str(ROOT))
import nrb_all_family_v2 as scope
RULES = scope.load_rules()


def read(path):
    return json.loads(Path(path).read_text())


def save(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name('.' + path.name + f'.{os.getpid()}.tmp')
    temp.write_text(json.dumps(value, ensure_ascii=False, separators=(',', ':'), allow_nan=False))
    temp.replace(path)


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def inventory():
    protocol = read(ROOT / 'runs/ds-glm-builders-v1/protocol.json')
    states, missing = [], []
    for trial in ('ds-glm-builders-v1', 'ds-glm-builders-v2'):
        for family in protocol['families']:
            for model in protocol['models']:
                directory = ROOT / 'runs' / trial / 'builder' / quote(model, safe='') / family['id']
                record = read(directory / 'record.json')
                judge = read(directory / 'judge.json') if (directory / 'judge.json').exists() else {}
                for row in record['rounds']:
                    states.append({'id': f"{trial}/{family['family']}/{model}/{row['round']:02d}",
                        'collection': 'v5', 'trial': trial, 'family': family['family'], 'builder': family['id'],
                        'source_builder': family['source_builder'], 'model': model, 'round': row['round'], 'role': 'candidate',
                        'source': row['archive'], 'artifact_sha256': row['artifact_sha256'], 'public': row.get('public'),
                        'private': judge.get('prefixes', {}).get(str(row['round'])), 'agent_status': row['agent_status'],
                        'provenance_exception': row.get('artifact_only_recovery')})
                if len(record['rounds']) < 41:
                    missing.append({'trial': trial, 'model': model, 'family': family['family'], 'rounds_saved': len(record['rounds'])})
                print(json.dumps({'inventory': trial, 'family': family['family'], 'model': model, 'rounds': len(record['rounds'])}), flush=True)
    for family in protocol['families']:
        for stage in range(42):
            source = (ROOT / 'harbor/builder_tasks' / family['id'] / 'environment/app' if stage == 0 else
                      ROOT / 'private/references' / family['id'] / f'round-{stage:02d}' / 'app')
            states.append({'id': f"reference/{family['family']}/{stage:02d}", 'collection': 'v5', 'trial': 'reference',
                           'family': family['family'], 'builder': family['id'], 'source_builder': family['source_builder'],
                           'model': None, 'round': stage, 'role': 'reference' if stage else 'start', 'source': str(source)})
    result = {'schema_version': 'repo-burden-study-corpus-v1', 'states': states, 'counts': dict(Counter(s['trial'] for s in states)),
              'missing_final_coordinates': missing, 'new_model_calls': 0,
              'scope': 'Every committed saved trajectory state, no final-success or measurement-value filtering; historical cohorts separately identified.'}
    save(OUT / 'corpus.json', result)
    print(json.dumps({'states': len(states), 'counts': result['counts'], 'missing_finals': len(missing)}), flush=True)


def source_files(source):
    """Same role/language selection and canonical link ownership as the v2 scope.

    Reads archives directly instead of writing unchanged files thousands of times.
    Returns selected (path, language, bytes) and explicit alias/error metadata.
    """
    source = Path(source)
    entries = {}
    archive = None
    errors, aliases = [], []
    if source.is_file():
        archive = tarfile.open(source, 'r:*')
        for member in archive.getmembers():
            name = scope._relative(member.name)
            if name == '.':
                continue
            if name in entries:
                raise ValueError('duplicate archive path: ' + name)
            if member.isdir():
                entries[name] = ('directory', member)
            elif member.isfile():
                entries[name] = ('file', member)
            elif member.issym() or member.islnk():
                entries[name] = ('link', (member.linkname, member.islnk()))
            elif not scope.original.excluded(name, RULES):
                raise ValueError('unsupported archive entry: ' + name)
    else:
        if not source.is_dir():
            raise ValueError('source absent: ' + str(source))
        for directory, folders, files in os.walk(source, followlinks=False):
            for name in folders[:]:
                path = Path(directory) / name
                relative = path.relative_to(source).as_posix()
                if path.is_symlink():
                    entries[relative] = ('link', (os.readlink(path), False)); folders.remove(name)
                elif scope.original.excluded(relative + '/entry', RULES):
                    folders.remove(name)
                else:
                    entries[relative] = ('directory', path)
            for name in files:
                path = Path(directory) / name
                relative = path.relative_to(source).as_posix()
                entries[relative] = ('link', (os.readlink(path), False)) if path.is_symlink() else ('file', path)
    cache = {}
    selected, owners = {}, {}
    total = 0
    def data(name):
        if name not in cache:
            item = entries[name][1]
            if archive:
                if item.size > RULES['limits']['max_file_bytes']:
                    raise ValueError('source file byte limit: ' + name)
                with archive.extractfile(item) as stream:
                    cache[name] = stream.read()
            else:
                if item.stat().st_size > RULES['limits']['max_file_bytes']:
                    raise ValueError('source file byte limit: ' + name)
                cache[name] = item.read_bytes()
        return cache[name]
    def head(name):
        item = entries[name][1]
        if archive:
            with archive.extractfile(item) as stream:
                return stream.read(512)
        with item.open('rb') as stream:
            return stream.read(512)
    def admit(name, terminal):
        nonlocal total
        if scope.original.excluded(name, RULES):
            return
        language = scope.original.language_of(name, head(terminal), RULES)
        if language == 'unsupported':
            errors.append({'path': name, 'kind': 'unsupported-production-language'})
        elif language:
            if terminal in owners:
                return
            raw = data(terminal)
            selected[name] = (name, language, raw)
            owners[terminal] = name
            total += len(raw)
            if total > RULES['limits']['max_total_bytes'] or len(selected) > RULES['limits']['max_files']:
                raise ValueError('source inventory limit exceeded')
    try:
        for name, (kind, _) in sorted(entries.items()):
            if kind == 'file' and not scope.original.excluded(name, RULES):
                admit(name, name)
        for name, (kind, obj) in sorted(entries.items()):
            if kind != 'link' or scope.original.excluded(name, RULES) or scope.original.excluded(name + '/entry', RULES):
                continue
            chain, current = [], name
            while current in entries and entries[current][0] == 'link':
                if current in chain:
                    aliases.append({'path': name, 'resolution': 'cycle-no-terminal-source-bytes'}); break
                chain.append(current)
                target, hardlink = entries[current][1]
                current = scope._link_target(current, target, hardlink)
            else:
                terminal = entries.get(current)
                if terminal is None:
                    aliases.append({'path': name, 'resolution': 'dangling-no-source-bytes'})
                elif terminal[0] == 'file':
                    admit(name, current)
                    aliases.append({'path': name, 'resolution': 'file-alias-owned-once', 'source_owner': owners.get(current)})
                elif terminal[0] == 'directory':
                    uncovered = [p for p, (k, _) in entries.items() if p.startswith(current + '/') and k == 'file'
                                 and p not in owners and scope.original.language_of(p, head(p), RULES) not in (None, 'unsupported')]
                    if uncovered:
                        errors.append({'path': name, 'kind': 'directory-alias-unselected-source', 'paths': uncovered})
                    aliases.append({'path': name, 'resolution': 'directory-alias-owned-at-target'})
        return list(selected.values()), {'errors': errors, 'aliases': aliases, 'files': len(selected), 'bytes': total}
    finally:
        if archive:
            archive.close()


@lru_cache(maxsize=1)
def c_configurations():
    import remeasure_builders as shared
    families = read(ROOT / 'runs/ds-glm-builders-v1/protocol.json')['families']
    configs = shared.configurations(families, RULES)
    return {f['family']: configs[f['id']]['c'] for f in families}


def c_configuration(state):
    family = state['family']
    for key, config in c_configurations().items():
        if family == key or family.startswith(key + '-') or key == 'sparse-pde' and 'sparse-pde' in family:
            return config
    # Historical families use the same explicit gnu17 projection, with build macros
    # shared across all states in that lineage, never candidate-specific overrides.
    import remeasure_builders as shared
    return {k: v for k, v in RULES['c'].items()
            if k not in {'family_overrides', 'project_includes', 'interpretation'}}


def measure_state(state):
    import repo_burden_features as features
    import repo_burden_c_projection as c_projection
    file_version = sha(ROOT / 'repo_burden_features.py')
    feature_version = file_version + ':' + c_projection.projection_identity() + ':' + sha(Path(__file__))
    source = Path(state['source'])
    output_key = hashlib.sha256(state['id'].encode()).hexdigest()
    output_path = OUT / 'states' / (output_key + '.json')
    if output_path.exists():
        old = read(output_path)
        if (old.get('feature_version') == feature_version and old.get('source') == state['source']
                and old.get('artifact_sha256') == state.get('artifact_sha256')
                and (not state.get('artifact_sha256') or sha(source) == state['artifact_sha256'])):
            return {'id': state['id'], 'status': old['status'], 'cached': True}
    result = {**state, 'feature_version': feature_version, 'status': 'inconclusive', 'features': None, 'scope': None, 'errors': []}
    try:
        if state.get('artifact_sha256') and sha(source) != state['artifact_sha256']:
            raise ValueError('saved archive identity mismatch')
        files, source_scope = source_files(source)
        result['scope'] = source_scope
        result['errors'].extend(source_scope['errors'])
        evidence = []
        digest = hashlib.sha256()
        cfiles = [item for item in files if item[1] == 'c']
        native_rows = {}
        if cfiles:
            with tempfile.TemporaryDirectory(prefix='burden-native-c-') as temporary:
                app = Path(temporary)
                for path, _, raw in cfiles:
                    target = app / path
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_bytes(raw)
                native_rows = {row['path']: row for row in c_projection.measure_and_cache(
                    app, cfiles, c_configuration(state), OUT / 'native-c-cache')}
            result['c_projection_identity'] = c_projection.projection_identity()
        for path, language, raw in sorted(files):
            file_digest = hashlib.sha256(raw).hexdigest()
            digest.update((path + '\0' + file_digest + '\n').encode())
            if language == 'c':
                item = native_rows[path]
            else:
                key = hashlib.sha256((file_version + '\0' + language + '\0' + path + '\0' + file_digest).encode()).hexdigest()
                cache_path = OUT / 'file-cache' / key[:2] / (key + '.json')
                if cache_path.exists():
                    item = read(cache_path)
                else:
                    item = features.file_features(raw, language, path)
                    save(cache_path, item)
            evidence.append(item)
        result['source_tree_sha256'] = digest.hexdigest()
        result['features'] = features.aggregate(evidence)
        result['errors'].extend(result['features'].get('errors', []))
        result['files'] = [{'path': f['path'], 'language': f['language'], 'sha256': f['sha256'],
                            'G': f.get('G'), 'token_count': f.get('token_count'), 'complete': f['complete'],
                            'errors': f.get('errors', []), 'units': f.get('units', [])} for f in evidence]
        result['status'] = 'pass' if files and not result['errors'] and result['features'].get('complete') else 'inconclusive'
    except Exception as error:
        result['errors'].append({'kind': type(error).__name__, 'message': str(error)})
    save(output_path, result)
    return {'id': state['id'], 'status': result['status'], 'errors': result['errors'][:2], 'path': str(output_path)}


def measure(workers, collection, limit):
    states = read(OUT / 'corpus.json')['states']
    if collection:
        states = [s for s in states if s['collection'] == collection]
    if limit:
        states = states[:limit]
    with ProcessPoolExecutor(max_workers=workers) as pool:
        results = []
        for index, result in enumerate(pool.map(measure_state, states, chunksize=1), 1):
            results.append(result)
            if index % 20 == 0 or result['status'] != 'pass':
                print(json.dumps({'completed': index, 'expected': len(states), **result}), flush=True)
    save(OUT / ('measurement-index' + ('-' + collection if collection else '') + (f'-{limit}' if limit else '') + '.json'),
         {'results': results, 'counts': dict(Counter(x['status'] for x in results)), 'expected': len(states)})
    print(json.dumps({'completed': len(results), 'counts': dict(Counter(x['status'] for x in results))}), flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage', choices=('inventory', 'measure'))
    parser.add_argument('--workers', type=int, default=4)
    parser.add_argument('--collection')
    parser.add_argument('--limit', type=int)
    options = parser.parse_args()
    if options.stage == 'inventory':
        inventory()
    else:
        measure(options.workers, options.collection, options.limit)
