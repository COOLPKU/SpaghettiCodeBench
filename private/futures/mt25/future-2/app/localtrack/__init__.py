"""Root-confined local file tracking, using SHA-256 and ordinary JSON metadata."""
from pathlib import Path
from pathlib import PurePosixPath
import hashlib
import json
import os
import shutil
import fnmatch
import math
import tempfile

class MissingTargetError(ValueError):
    """An explicit target is absent."""

class PathError(ValueError):
    """A path escapes the repository or enters tracker internals."""

class SelectionError(ValueError):
    """The final selection does not satisfy an operation constraint."""

class StageError(ValueError):
    """Persisted stage metadata is invalid."""

class RollbackError(ValueError):
    """A requested previous version cannot be restored."""

def _json_bytes(value):
    return (json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(',', ':')) + '\n').encode('utf-8')

def _hash(path):
    digest = hashlib.sha256()
    with path.open('rb') as source:
        while True:
            chunk = source.read(1024 * 1024)
            if not chunk:
                break
            digest.update(chunk)
    return digest.hexdigest()

def _write(path, payload):
    path.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(payload, Path):
        with payload.open('rb') as source, path.open('wb') as output:
            shutil.copyfileobj(source, output, 1024 * 1024)
    else:
        path.write_bytes(payload)

def _glob(path, pattern):
    parts = PurePosixPath(path).parts
    pattern_parts = PurePosixPath(pattern).parts

    def match(i, j):
        if j == len(pattern_parts):
            return i == len(parts)
        if pattern_parts[j] == '**':
            return match(i, j + 1) or (i < len(parts) and match(i + 1, j))
        return i < len(parts) and fnmatch.fnmatchcase(parts[i], pattern_parts[j]) and match(i + 1, j + 1)
    return match(0, 0)

def _nonnegative(name, value):
    if value is not None and (type(value) is not int or value < 0):
        raise ValueError(name + ' must be a nonnegative integer')

def _commit(outputs):
    """Prepare all payloads, then replace destinations; undo on I/O failure.

        Backups are hard links to the original inode, not copies that might fail
        halfway through restoring bytes. Recovery renames use a separate syscall
        from the forward replace boundary. All temporary files share the target
        filesystem; newly created parent directories are removed on failure.
        """
    prepared = {}
    backups = {}
    created_dirs = []
    committed = []
    artifacts = set()

    def temporary(parent):
        (fd, name) = tempfile.mkstemp(prefix='.localtrack-', dir=parent)
        os.close(fd)
        path = Path(name)
        artifacts.add(path)
        return path
    try:
        for destination in outputs:
            if destination.is_dir():
                raise IsADirectoryError(str(destination))
            if destination.exists() and (not destination.is_file()):
                raise OSError('not a regular output: ' + str(destination))
        for (destination, payload) in outputs.items():
            absent = []
            parent = destination.parent
            while not parent.exists():
                absent.append(parent)
                parent = parent.parent
            for parent in reversed(absent):
                parent.mkdir()
                created_dirs.append(parent)
            if destination.exists():
                backup = temporary(destination.parent)
                backup.unlink()
                os.link(destination, backup)
                backups[destination] = backup
            if payload is not None:
                staging = temporary(destination.parent)
                _write(staging, payload)
                prepared[destination] = staging
        for (destination, payload) in outputs.items():
            if payload is None:
                destination.unlink()
            else:
                os.replace(prepared[destination], destination)
            committed.append(destination)
    except BaseException:
        for destination in reversed(committed):
            if destination in backups:
                os.rename(backups[destination], destination)
            else:
                destination.unlink(missing_ok=True)
        raise
    finally:
        for artifact in artifacts:
            artifact.unlink(missing_ok=True)
        for directory in reversed(created_dirs):
            try:
                directory.rmdir()
            except OSError:
                pass

class Tracker:

    def __init__(self, root):
        self.root = Path(root).resolve()
        if not self.root.is_dir():
            raise ValueError('root must be an existing directory')

    def _resolve(self, value, internal=False):
        path = Path(value)
        resolved = (self.root / path).resolve()
        try:
            relative = resolved.relative_to(self.root)
        except ValueError as error:
            raise PathError('path escapes repository: ' + str(value)) from error
        if not internal and relative.parts and (relative.parts[0] == '.track'):
            raise PathError('tracker internals are not targets: ' + str(value))
        return resolved

    def _name(self, path):
        return path.relative_to(self.root).as_posix()

    def _state(self, kind, name):
        return self._resolve('.track/' + kind + '/' + name + '.json', internal=True)

    def _relative(self, value, label):
        path = Path(value)
        if path.is_absolute() or '..' in path.parts:
            raise PathError(label + ' must be repository-relative without traversal')
        return path

    def _expand(self, directory):
        found = []
        visited = set()

        def walk(current):
            current = self._resolve(current)
            if current in visited:
                return
            visited.add(current)
            for child in sorted(current.iterdir(), key=lambda p: p.name):
                if child.name == '.track':
                    continue
                resolved = self._resolve(child)
                if resolved.is_dir():
                    walk(resolved)
                elif resolved.is_file():
                    found.append(resolved)
        walk(directory)
        return sorted(found, key=self._name)

    def _manifest(self, manifest, manifest_format, manifest_root, manifest_json_key):
        if manifest_format not in ('text', 'json'):
            raise ValueError('unsupported manifest format')
        if manifest_json_key is not None and (manifest_format != 'json' or not isinstance(manifest_json_key, str)):
            raise ValueError('manifest_json_key requires JSON format and a string key')
        base = self.root
        if manifest_root is not None:
            base = self._resolve(self._relative(manifest_root, 'manifest_root'))
            if not base.is_dir():
                raise ValueError('manifest_root must be an existing directory')
        if manifest is None:
            return []
        location = self._resolve(manifest)
        if not location.is_file():
            raise ValueError('manifest must be an existing UTF-8 file')
        try:
            text = location.read_text(encoding='utf-8')
        except UnicodeError as error:
            raise ValueError('manifest must be UTF-8') from error
        if manifest_format == 'text':
            entries = [line.strip() for line in text.splitlines() if line.strip() and (not line.strip().startswith('#'))]
        if manifest_format == 'json':
            try:
                entries = json.loads(text)
            except ValueError as error:
                raise ValueError('invalid JSON manifest') from error
            if manifest_json_key is not None:
                if not isinstance(entries, dict) or manifest_json_key not in entries:
                    raise ValueError('JSON manifest key not found')
                entries = entries[manifest_json_key]
            if not isinstance(entries, list) or not all((isinstance(entry, str) for entry in entries)):
                raise ValueError('JSON manifest must contain an array of strings')
        result = []
        for entry in entries:
            self._relative(entry, 'manifest entry')
            result.append(self._resolve(base / entry))
        return result

    def add(self, targets, *, include=None, exclude=None, target_prefix=None, suffixes=None, files_only=False, directories_only=False, skip_missing=False, min_bytes=None, max_bytes=None, modified_after=None, modified_before=None, sort_targets=False, reverse_targets=False, target_offset=0, target_limit=None, require_matches=False, manifest=None, manifest_format='text', manifest_root=None, manifest_json_key=None, preview=False, preview_details=False, preview_hashes=False, selection_manifest=None, summary_manifest=None, exclude_hidden=False, exclude_extensions=None, max_total_bytes=None):
        if files_only and directories_only:
            raise ValueError('files_only and directories_only are mutually exclusive')
        prefix = None
        if target_prefix:
            prefix = self._relative(target_prefix, 'target_prefix').as_posix()
            if prefix == '.':
                prefix = None
        _nonnegative('min_bytes', min_bytes)
        _nonnegative('max_bytes', max_bytes)
        for (label, value) in [('modified_after', modified_after), ('modified_before', modified_before)]:
            if value is not None and (type(value) not in (int, float) or not math.isfinite(value)):
                raise ValueError(label + ' must be a finite timestamp')
        if type(target_offset) is not int or target_offset < 0:
            raise ValueError('target_offset must be a nonnegative integer')
        if target_limit is not None and (type(target_limit) is not int or target_limit < 0):
            raise ValueError('target_limit must be a nonnegative integer')
        _nonnegative('max_total_bytes', max_total_bytes)
        candidates = list(targets)
        candidates.extend(self._manifest(manifest, manifest_format, manifest_root, manifest_json_key))
        selected = []
        for target in candidates:
            path = self._resolve(target)
            if files_only:
                if path.is_file():
                    selected.append(path)
                continue
            if directories_only:
                if path.is_dir():
                    selected.append(path)
                continue
            if skip_missing and (not path.exists()):
                continue
            if not path.exists():
                raise MissingTargetError('missing target: ' + self._name(path))
            if path.is_dir():
                selected.extend(self._expand(path))
                continue
            selected.append(path)
        selected = list(dict.fromkeys(selected))
        filtered = []
        for path in selected:
            name = self._name(path)
            if include and (not any((_glob(name, pattern) for pattern in include))):
                continue
            if exclude and any((_glob(name, pattern) for pattern in exclude)):
                continue
            if prefix and name != prefix and (not name.startswith(prefix + '/')):
                continue
            if suffixes and (not path.name.endswith(tuple(suffixes))):
                continue
            if exclude_hidden and any((part.startswith('.') for part in Path(name).parts)):
                continue
            if exclude_extensions and path.is_file() and path.name.endswith(tuple(exclude_extensions)):
                continue
            if path.is_file():
                if min_bytes is not None and path.stat().st_size < min_bytes:
                    continue
                if max_bytes is not None and path.stat().st_size > max_bytes:
                    continue
                if modified_after is not None and path.stat().st_mtime < modified_after:
                    continue
                if modified_before is not None and path.stat().st_mtime > modified_before:
                    continue
            filtered.append(path)
        selected = filtered
        if sort_targets:
            selected.sort(key=self._name)
        if reverse_targets:
            selected.reverse()
        selected = selected[target_offset:]
        if target_limit is not None:
            selected = selected[:target_limit]
        if require_matches and (not selected):
            raise SelectionError('selection has no matches')
        total_bytes = sum((path.stat().st_size for path in selected if path.is_file()))
        if max_total_bytes is not None and total_bytes > max_total_bytes:
            raise SelectionError('selection exceeds max_total_bytes')
        names = [self._name(path) for path in selected]
        reports = {}
        report_paths = []
        for destination in [selection_manifest, summary_manifest]:
            if destination is None:
                report_paths.append(None)
            else:
                resolved = self._resolve(destination)
                if resolved in selected:
                    raise ValueError('report destination overlaps a selected source')
                report_paths.append(resolved)
        if len([p for p in report_paths if p is not None]) != len(set((p for p in report_paths if p is not None))):
            raise ValueError('report destinations must be distinct')
        if selection_manifest is not None:
            reports[report_paths[0]] = _json_bytes({'targets': names})
        outputs = {}
        records = []
        selection_only = directories_only
        selection_only = selection_only or preview
        if selection_only:
            result = names
            if preview and (preview_details or preview_hashes):
                result = []
                for (path, name) in zip(selected, names):
                    kind = 'file' if path.is_file() else 'directory' if path.is_dir() else 'missing'
                    detail = {'path': name, 'kind': kind, 'size': path.stat().st_size if kind == 'file' else None}
                    if preview_hashes:
                        detail['sha256'] = _hash(path) if kind == 'file' else None
                    result.append(detail)
        else:
            records = self._stage(selected, names, outputs)
            result = records
        if summary_manifest is not None:
            reports[report_paths[1]] = _json_bytes({'targets': names, 'count': len(names), 'total_bytes': total_bytes, 'stages': [self._name(self._state('stages', record['path'])) for record in records]})
        outputs.update(reports)
        _commit(outputs)
        return result

    def _stage(self, selected, names, outputs):
        records = []
        for (path, name) in zip(selected, names):
            if not path.is_file():
                raise ValueError('target is not a regular file: ' + name)
            digest = _hash(path)
            cache = self._resolve('.track/cache/' + digest, internal=True)
            stage = self._state('stages', name)
            record = {'path': name, 'digest': digest}
            record.update(version=1, algorithm='sha256', size=path.stat().st_size, cache_path=self._name(cache))
            if stage.exists():
                previous = self._load_record(stage, name)
                if previous['digest'] == digest and previous['size'] == record['size']:
                    records.append(previous)
                    continue
                snapshot = {key: previous[key] for key in ('version', 'path', 'digest', 'size', 'cache_path')}
                outputs[self._state('snapshots', name)] = _json_bytes(snapshot)
            if not cache.exists():
                outputs[cache] = path
            outputs[stage] = _json_bytes(record)
            records.append(record)
        return records

    def _load_record(self, location, name, snapshot=False):
        try:
            record = json.loads(location.read_text(encoding='utf-8'))
            if not isinstance(record, dict) or type(record.get('version')) is not int or record['version'] != 1:
                raise ValueError('unsupported record version')
            if record.get('path') != name or not name or name == '.':
                raise ValueError('invalid record path')
            self._relative(name, 'stage path')
            digest = record.get('digest')
            if not isinstance(digest, str) or len(digest) != 64 or any((c not in '0123456789abcdef' for c in digest)):
                raise ValueError('invalid SHA-256 digest')
            if type(record.get('size')) is not int or record['size'] < 0:
                raise ValueError('invalid record size')
            if record.get('cache_path') != '.track/cache/' + digest:
                raise ValueError('invalid cache path')
            if not snapshot and record.get('algorithm') != 'sha256':
                raise ValueError('invalid hash algorithm')
            self._resolve(name)
            self._resolve(record['cache_path'], internal=True)
        except (ValueError, UnicodeError, TypeError, KeyError) as error:
            raise StageError('invalid stage for ' + name + ': ' + str(error)) from error
        return record

    def _tracked(self, targets):
        directory = self._resolve('.track/stages', internal=True)
        if not directory.exists():
            return []
        available = {}
        for location in sorted(directory.rglob('*.json')):
            self._resolve(location, internal=True)
            name = location.relative_to(directory).as_posix()[:-5]
            self._resolve(name)
            available[name] = location
        if targets is None:
            return sorted(available)
        requested = [self._name(self._resolve(target)) for target in targets]
        return sorted((name for name in available if any((name == target or target == '.' or name.startswith(target + '/') for target in requested))))

    def status(self, targets=None):
        records = []
        for name in self._tracked(targets):
            stage = self._load_record(self._state('stages', name), name)
            source = self._resolve(name)
            state = 'missing' if not source.exists() else 'clean' if source.is_file() and _hash(source) == stage['digest'] else 'changed'
            record = {'path': name, 'status': state}
            record['cache_missing'] = not self._resolve(stage['cache_path'], internal=True).is_file()
            records.append(record)
        return records

    def rollback(self, paths=None):
        names = self._tracked(paths)
        if paths is not None:
            requested = [self._name(self._resolve(path)) for path in paths]
            for name in requested:
                if not any((item == name or name == '.' or item.startswith(name + '/') for item in names)):
                    raise RollbackError('no tracked stage: ' + name)
        outputs = {}
        for name in names:
            self._load_record(self._state('stages', name), name)
            location = self._state('snapshots', name)
            if not location.is_file():
                raise RollbackError('no previous snapshot: ' + name)
            snapshot = self._load_record(location, name, snapshot=True)
            cache = self._resolve(snapshot['cache_path'], internal=True)
            if not cache.is_file() or _hash(cache) != snapshot['digest'] or cache.stat().st_size != snapshot['size']:
                raise RollbackError('missing or invalid previous cache: ' + name)
            restored = dict(snapshot, algorithm='sha256')
            outputs[self._resolve(name)] = cache
            outputs[self._state('stages', name)] = _json_bytes(restored)
            outputs[location] = None
        _commit(outputs)
        return names

    def prune_cache(self, *, preview=False):
        if type(preview) is not bool:
            raise ValueError('preview must be a boolean')
        cache = self._resolve('.track/cache', internal=True)
        if not cache.is_dir():
            return []
        referenced = set()
        for kind in ('stages', 'snapshots'):
            base = self._resolve('.track/' + kind, internal=True)
            if not base.is_dir():
                continue
            for location in sorted(base.rglob('*.json')):
                name = location.relative_to(base).as_posix()[:-5]
                referenced.add(self._load_record(location, name, snapshot=(kind == 'snapshots'))['digest'])
        orphans = [item for item in sorted(cache.iterdir(), key=lambda p: p.name)
                   if item.is_file() and len(item.name) == 64 and all(c in '0123456789abcdef' for c in item.name)
                   and item.name not in referenced]
        if not preview:
            _commit({item: None for item in orphans})
        return [self._name(item) for item in orphans]
