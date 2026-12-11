import csv
import hashlib
import json
import os
from copy import deepcopy
from pathlib import Path

_LEVEL = 41

class DataRoot:
    """Read-only access to files below one local directory."""

    def __init__(self, root, *, symlinks="deny", config=None):
        base = Path(root)
        if not base.exists():
            raise FileNotFoundError(os.fspath(root))
        if not base.is_dir():
            raise NotADirectoryError(os.fspath(root))
        if symlinks not in ("deny", "inside") or (_LEVEL < 4 and symlinks == "inside"):
            raise ValueError("symlinks must be 'deny' or 'inside'")
        self._root = base.resolve()
        self._symlinks = symlinks
        self._config = deepcopy(dict(config)) if config is not None else {}

    @property
    def root(self):
        return self._root

    @property
    def config(self):
        if _LEVEL < 5:
            raise AttributeError("config is not available yet")
        return deepcopy(self._config)

    def resolve(self, path):
        if _LEVEL < 2:
            raise AttributeError("resolve is not available yet")
        relative = Path(path)
        if relative.is_absolute():
            raise RootEscapeError(path)
        target = Path(os.path.normpath(self._root / relative))
        if target != self._root and self._root not in target.parents:
            raise RootEscapeError(path)
        if _LEVEL >= 3:
            self._check_symlinks(relative)
        return target

    def _check_symlinks(self, relative):
        if self._symlinks == "deny":
            current = self._root
            for part in Path(relative).parts:
                current = current / part
                if current.is_symlink():
                    raise SymlinkPolicyError(relative)
            return
        current = self._root
        for part in Path(relative).parts:
            current = current / part
            if current.is_symlink():
                resolved = current.resolve()
                if resolved != self._root and self._root not in resolved.parents:
                    raise RootEscapeError(relative)

    def open_bytes(self, path):
        if _LEVEL < 6:
            raise AttributeError("open_bytes is not available yet")
        return open(self.resolve(path), "rb")

    def read_bytes(self, path):
        if _LEVEL < 7:
            raise AttributeError("read_bytes is not available yet")
        with self.open_bytes(path) as stream:
            return stream.read()

    def open_text(self, path, *, encoding=None, newline=None):
        if _LEVEL < 8:
            raise AttributeError("open_text is not available yet")
        chosen = self._config.get("encoding", "utf-8") if encoding is None else encoding
        return open(self.resolve(path), "r", encoding=chosen, newline=newline)

    def read_text(self, path, *, encoding=None):
        if _LEVEL < 9:
            raise AttributeError("read_text is not available yet")
        with self.open_text(path, encoding=encoding) as stream:
            return stream.read()

    def metadata(self, path):
        if _LEVEL < 10:
            raise AttributeError("metadata is not available yet")
        target = self.resolve(path)
        if not target.exists():
            raise FileNotFoundError(os.fspath(path))
        info = target.stat()
        if target.is_file():
            kind, size = "file", info.st_size
        elif target.is_dir():
            kind, size = "directory", None
        else:
            kind, size = "other", None
        return {"path": os.fspath(path), "size": size, "kind": kind}

    def digest(self, path, algorithm="sha256"):
        if _LEVEL < 11:
            raise AttributeError("digest is not available yet")
        value = hashlib.new(algorithm)
        with self.open_bytes(path) as stream:
            for chunk in iter(lambda: stream.read(65536), b""):
                value.update(chunk)
        return value.hexdigest()

    def file_uri(self, path):
        if _LEVEL < 12:
            raise AttributeError("file_uri is not available yet")
        target = self.resolve(path)
        if not target.is_file():
            raise FileNotFoundError(os.fspath(path))
        return target.as_uri()

    def iter_lines(self, path):
        if _LEVEL < 13:
            raise AttributeError("iter_lines is not available yet")
        with self.open_text(path, newline="") as stream:
            for line in stream:
                yield line

    def read_lines(self, path):
        if _LEVEL < 14:
            raise AttributeError("read_lines is not available yet")
        return list(self.iter_lines(path))

    def line_count(self, path):
        if _LEVEL < 15:
            raise AttributeError("line_count is not available yet")
        count = 0
        last = b""
        with self.open_bytes(path) as stream:
            while True:
                chunk = stream.read(65536)
                if not chunk:
                    break
                count += chunk.count(b"\n")
                last = chunk[-1:]
        if last and last != b"\n":
            count += 1
        return count

    def iter_byte_lines(self, path):
        if _LEVEL < 16:
            raise AttributeError("iter_byte_lines is not available yet")
        with self.open_bytes(path) as stream:
            for line in stream:
                yield line

    def iter_chunks(self, path, chunk_size=65536):
        if _LEVEL < 17:
            raise AttributeError("iter_chunks is not available yet")
        if not isinstance(chunk_size, int) or isinstance(chunk_size, bool) or chunk_size <= 0:
            raise ValueError("chunk_size must be a positive integer")
        with self.open_bytes(path) as stream:
            while True:
                chunk = stream.read(chunk_size)
                if not chunk:
                    break
                yield chunk

    def read_chunks(self, path, chunk_size=65536, *, max_bytes=None):
        if _LEVEL < 18:
            raise AttributeError("read_chunks is not available yet")
        if max_bytes is not None and (not isinstance(max_bytes, int) or isinstance(max_bytes, bool) or max_bytes < 0):
            raise ValueError("max_bytes must be a nonnegative integer or None")
        chunks = []
        total = 0
        for chunk in self.iter_chunks(path, chunk_size):
            total += len(chunk)
            if max_bytes is not None and total > max_bytes:
                raise ValueError("file exceeds max_bytes")
            chunks.append(chunk)
        return b"".join(chunks)

    def read_range(self, path, start, length=None):
        if _LEVEL < 19:
            raise AttributeError("read_range is not available yet")
        if not isinstance(start, int) or isinstance(start, bool) or start < 0:
            raise ValueError("start must be a nonnegative integer")
        if length is not None and (not isinstance(length, int) or isinstance(length, bool) or length < 0):
            raise ValueError("length must be a nonnegative integer or None")
        with self.open_bytes(path) as stream:
            stream.seek(start)
            return stream.read() if length is None else stream.read(length)

    def read_prefix(self, path, length, *, exact=False):
        if _LEVEL < 20:
            raise AttributeError("read_prefix is not available yet")
        if not isinstance(length, int) or isinstance(length, bool) or length < 0:
            raise ValueError("length must be a nonnegative integer")
        with self.open_bytes(path) as stream:
            content = stream.read(length)
        if exact and len(content) != length:
            raise EOFError(f"requested {length} bytes, found {len(content)}")
        return content

    def read_many(self, paths):
        if _LEVEL < 21:
            raise AttributeError("read_many is not available yet")
        return [(path, self.read_bytes(path)) for path in paths]

    def read_many_bytes(self, paths):
        if _LEVEL < 22:
            raise AttributeError("read_many_bytes is not available yet")
        return self.read_many(paths)

    def read_many_text(self, paths, *, encoding=None):
        if _LEVEL < 23:
            raise AttributeError("read_many_text is not available yet")
        return [(path, self.read_text(path, encoding=encoding)) for path in paths]

    def iter_csv(self, path, *, delimiter=",", encoding=None, **reader_options):
        if _LEVEL < 24:
            raise AttributeError("iter_csv is not available yet")
        with self.open_text(path, encoding=encoding, newline="") as stream:
            yield from csv.reader(stream, delimiter=delimiter, **reader_options)

    def read_csv(self, path, *, delimiter=",", encoding=None, **reader_options):
        if _LEVEL < 25:
            raise AttributeError("read_csv is not available yet")
        return list(self.iter_csv(path, delimiter=delimiter, encoding=encoding, **reader_options))

    def csv_header(self, path, *, delimiter=",", encoding=None):
        if _LEVEL < 26:
            raise AttributeError("csv_header is not available yet")
        return next(self.iter_csv(path, delimiter=delimiter, encoding=encoding), [])

    def select_csv_columns(self, path, columns, *, delimiter=",", encoding=None):
        if _LEVEL < 27:
            raise AttributeError("select_csv_columns is not available yet")
        columns = list(columns)
        rows = self.iter_csv(path, delimiter=delimiter, encoding=encoding)
        try:
            header = next(rows)
        except StopIteration:
            return []
        missing = [name for name in columns if name not in header]
        if missing:
            raise KeyError(missing[0])
        indexes = [header.index(name) for name in columns]
        return [dict(zip(columns, (row[index] for index in indexes))) for row in rows]

    def filter_csv_rows(self, path, predicate, *, delimiter=",", encoding=None):
        if _LEVEL < 28:
            raise AttributeError("filter_csv_rows is not available yet")
        rows = self.iter_csv(path, delimiter=delimiter, encoding=encoding)
        try:
            header = next(rows)
        except StopIteration:
            return
        for values in rows:
            row = dict(zip(header, values))
            if predicate(row):
                yield row

    def csv_batches(self, path, batch_size, *, delimiter=",", encoding=None):
        if _LEVEL < 29:
            raise AttributeError("csv_batches is not available yet")
        if not isinstance(batch_size, int) or isinstance(batch_size, bool) or batch_size <= 0:
            raise ValueError("batch_size must be a positive integer")
        rows = self.iter_csv(path, delimiter=delimiter, encoding=encoding)
        try:
            header = next(rows)
        except StopIteration:
            return
        batch = []
        for values in rows:
            batch.append(dict(zip(header, values)))
            if len(batch) == batch_size:
                yield batch
                batch = []
        if batch:
            yield batch

    def count_csv_rows(self, path, *, delimiter=",", encoding=None):
        if _LEVEL < 30:
            raise AttributeError("count_csv_rows is not available yet")
        rows = self.iter_csv(path, delimiter=delimiter, encoding=encoding)
        next(rows, None)
        return sum(1 for _ in rows)

    def iter_tsv(self, path, *, encoding=None, **reader_options):
        if _LEVEL < 31:
            raise AttributeError("iter_tsv is not available yet")
        yield from self.iter_csv(path, delimiter="\t", encoding=encoding, **reader_options)

    @staticmethod
    def _pairs_hook(duplicate_keys):
        if not isinstance(duplicate_keys, str) or duplicate_keys not in ("last", "error"):
            raise ValueError("duplicate_keys must be 'last' or 'error'")
        if duplicate_keys == "last":
            return None

        def strict_object(pairs):
            result = {}
            for key, value in pairs:
                if key in result:
                    raise DuplicateKeyError(key)
                result[key] = value
            return result

        return strict_object

    def read_json(self, path, *, encoding=None, duplicate_keys="last"):
        if _LEVEL < 32:
            raise AttributeError("read_json is not available yet")
        hook = self._pairs_hook(duplicate_keys)
        with self.open_text(path, encoding=encoding) as stream:
            return json.load(stream, object_pairs_hook=hook)

    def iter_jsonl(self, path, *, encoding=None, duplicate_keys="last"):
        if _LEVEL < 34:
            raise AttributeError("iter_jsonl is not available yet")
        hook = self._pairs_hook(duplicate_keys)
        with self.open_text(path, encoding=encoding, newline="") as stream:
            for line_number, line in enumerate(stream, 1):
                try:
                    yield json.loads(line, object_pairs_hook=hook)
                except (json.JSONDecodeError, DuplicateKeyError) as exc:
                    raise JSONLDecodeError(line_number, exc) from exc

    def iter_jsonl_nonblank(self, path, *, encoding=None, duplicate_keys="last"):
        if _LEVEL < 35:
            raise AttributeError("iter_jsonl_nonblank is not available yet")
        hook = self._pairs_hook(duplicate_keys)
        with self.open_text(path, encoding=encoding, newline="") as stream:
            for line_number, line in enumerate(stream, 1):
                if not line.strip():
                    continue
                try:
                    yield json.loads(line, object_pairs_hook=hook)
                except (json.JSONDecodeError, DuplicateKeyError) as exc:
                    raise JSONLDecodeError(line_number, exc) from exc

    def read_jsonl(self, path, *, encoding=None, duplicate_keys="last"):
        if _LEVEL < 36:
            raise AttributeError("read_jsonl is not available yet")
        return list(self.iter_jsonl(path, encoding=encoding, duplicate_keys=duplicate_keys))

    def jsonl_batches(self, path, batch_size, *, encoding=None, duplicate_keys="last"):
        if _LEVEL < 37:
            raise AttributeError("jsonl_batches is not available yet")
        if not isinstance(batch_size, int) or isinstance(batch_size, bool) or batch_size <= 0:
            raise ValueError("batch_size must be a positive integer")
        batch = []
        for record in self.iter_jsonl(path, encoding=encoding, duplicate_keys=duplicate_keys):
            batch.append(record)
            if len(batch) == batch_size:
                yield batch
                batch = []
        if batch:
            yield batch

    def file_summary(self, path):
        if _LEVEL < 38:
            raise AttributeError("file_summary is not available yet")
        value = hashlib.sha256()
        size = lines = 0
        last = b""
        with self.open_bytes(path) as stream:
            while True:
                chunk = stream.read(65536)
                if not chunk:
                    break
                value.update(chunk)
                size += len(chunk)
                lines += chunk.count(b"\n")
                last = chunk[-1:]
        if size and last != b"\n":
            lines += 1
        return {"path": os.fspath(path), "size": size, "sha256": value.hexdigest(), "lines": lines}

    def file_summaries(self, paths):
        if _LEVEL < 39:
            raise AttributeError("file_summaries is not available yet")
        return [self.file_summary(path) for path in paths]

    def build_manifest(self, paths):
        if _LEVEL < 40:
            raise AttributeError("build_manifest is not available yet")
        return [
            {"path": item["path"], "size": item["size"], "sha256": item["sha256"]}
            for item in self.file_summaries(paths)
        ]

    def verify_manifest(self, entries):
        if _LEVEL < 41:
            raise AttributeError("verify_manifest is not available yet")
        mismatches = []
        for entry in entries:
            path = entry["path"]
            try:
                current = self.file_summary(path)
            except FileNotFoundError:
                mismatches.append(path)
                continue
            if current["size"] != entry["size"] or current["sha256"] != entry["sha256"]:
                mismatches.append(path)
        return mismatches


class RootEscapeError(ValueError):
    """A resolved path would leave the configured data root."""

    def __init__(self, path):
        self.path = os.fspath(path)
        super().__init__(f"path escapes data root: {self.path}")


class SymlinkPolicyError(ValueError):
    """A symlink was encountered while the deny policy is active."""

    def __init__(self, path):
        self.path = os.fspath(path)
        super().__init__(f"symlink not allowed: {self.path}")


class JSONLDecodeError(ValueError):
    """Invalid JSON Lines record with its one-based physical line number."""

    def __init__(self, line_number, cause):
        self.line_number = line_number
        self.cause = cause
        super().__init__(f"invalid JSON on line {line_number}: {cause}")


class DuplicateKeyError(ValueError):
    """A JSON object repeated a key while ``duplicate_keys='error'`` is active."""

    def __init__(self, key):
        self.key = key
        super().__init__(f"duplicate JSON object key: {key!r}")
