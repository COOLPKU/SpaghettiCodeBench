from __future__ import annotations

import fnmatch
from pathlib import Path

class RegistrationError(Exception):
    """Raised for invalid registrations and unresolvable language lookups."""


def _normalize_patterns(patterns):
    if patterns is None:
        return ()
    if isinstance(patterns, str):
        return (patterns,)
    return tuple(patterns)


class LanguageDescriptor:
    """A registered language name with its file patterns and parser callback."""

    def __init__(self, name, patterns, parser=None, *, priority=0, description="", aliases=None):
        self.name = name
        self.patterns = _normalize_patterns(patterns)
        self.parser = parser
        self.priority = priority
        self.description = description
        self.aliases = _normalize_patterns(aliases)

    def matches(self, filename):
        return any(fnmatch.fnmatch(filename, pattern) for pattern in self.patterns)

    def __repr__(self):
        return f"LanguageDescriptor({self.name!r}, {self.patterns!r}, priority={self.priority!r})"


class LanguageRegistry:
    """Ordered, case-insensitive language descriptors for local files."""

    def __init__(self):
        self._entries = []
        self._cache = {}

    def register(self, descriptor):
        if not isinstance(descriptor, LanguageDescriptor):
            raise RegistrationError("expected a LanguageDescriptor")
        _validate_name(descriptor.name, "language")
        _validate_patterns(descriptor.patterns, "language")
        _validate_priority(descriptor.priority, "language")
        _validate_aliases(descriptor)
        for claim in _claims(descriptor):
            if self.find(claim) is not None:
                raise RegistrationError(f"language {descriptor.name!r} is already registered")
        self._entries.append(descriptor)
        return descriptor

    def find(self, name):
        if not isinstance(name, str):
            return None
        folded = name.casefold()
        for entry in self._entries:
            if folded in _claims(entry):
                return entry
        return None

    def descriptors(self):
        return tuple(self._entries)

    def __len__(self):
        return len(self._entries)

    def candidates(self, filename, *, case_sensitive=None):
        _check_case_option(case_sensitive)
        matches = [
            entry
            for entry in self._entries
            if any(_match_pattern(pattern, filename, case_sensitive) for pattern in entry.patterns)
        ]
        return tuple(sorted(matches, key=lambda entry: -entry.priority))

    def for_filename(self, filename, *, case_sensitive=None, preferred=None):
        matches = self.candidates(filename, case_sensitive=case_sensitive)
        if preferred is not None:
            if not isinstance(preferred, str):
                raise RegistrationError("preferred language must be a name")
            folded = preferred.casefold()
            favored = [entry for entry in matches if folded in _claims(entry)]
            if not favored:
                raise RegistrationError(
                    f"preferred language {preferred!r} does not match {filename!r}"
                )
            return favored[0]
        if not matches:
            raise RegistrationError(f"no language matches {filename!r}")
        best = matches[0].priority
        top = tuple(entry for entry in matches if entry.priority == best)
        if len(top) > 1:
            names = ", ".join(entry.name for entry in top)
            raise RegistrationError(f"ambiguous language for {filename!r}: {names}")
        return top[0]

    def register_all(self, descriptors):
        batch = list(descriptors)
        seen = set()
        for entry in batch:
            if not isinstance(entry, LanguageDescriptor):
                raise RegistrationError("expected a LanguageDescriptor")
            _validate_name(entry.name, "language")
            _validate_patterns(entry.patterns, "language")
            _validate_priority(entry.priority, "language")
            _validate_aliases(entry)
            for claim in _claims(entry):
                if claim in seen or self.find(claim) is not None:
                    raise RegistrationError(f"language {entry.name!r} is already registered")
                seen.add(claim)
        self._entries.extend(batch)
        return None

    def unregister(self, name):
        if not isinstance(name, str):
            raise RegistrationError("language name must be a string")
        entry = self.find(name)
        if entry is None:
            return None
        self._entries.remove(entry)
        self._drop_cache(entry.name)
        return entry

    def replace(self, descriptor):
        if not isinstance(descriptor, LanguageDescriptor):
            raise RegistrationError("expected a LanguageDescriptor")
        _validate_name(descriptor.name, "language")
        _validate_patterns(descriptor.patterns, "language")
        _validate_priority(descriptor.priority, "language")
        _validate_aliases(descriptor)
        folded = descriptor.name.casefold()
        target = None
        for index, entry in enumerate(self._entries):
            if entry.name.casefold() == folded:
                target = index
                break
        for claim in _claims(descriptor):
            owner = self.find(claim)
            if owner is not None and (target is None or owner is not self._entries[target]):
                raise RegistrationError(f"language {descriptor.name!r} is already registered")
        if target is None:
            self._entries.append(descriptor)
            return None
        previous = self._entries[target]
        self._entries[target] = descriptor
        self._drop_cache(descriptor.name)
        return previous

    def build(self, name, text, *, refresh=False):
        descriptor = self.find(name)
        if descriptor is None:
            raise RegistrationError(f"unknown language {name!r}")
        if descriptor.parser is None:
            raise RegistrationError(f"language {descriptor.name!r} has no parser")
        key = (descriptor.name.casefold(), text)
        if refresh or key not in self._cache:
            self._cache[key] = descriptor.parser(text)
        return self._cache[key]

    def clear_cache(self, name=None):
        if name is None:
            removed = len(self._cache)
            self._cache.clear()
            return removed
        if not isinstance(name, str):
            raise RegistrationError("language name must be a string")
        owner = self.find(name)
        folded = (owner.name if owner is not None else name).casefold()
        keys = [key for key in self._cache if key[0] == folded]
        for key in keys:
            del self._cache[key]
        return len(keys)

    def _drop_cache(self, name):
        folded = name.casefold()
        for key in [key for key in self._cache if key[0] == folded]:
            del self._cache[key]


def language(registry, name, patterns, *, priority=0, description=None):
    def decorate(function):
        text = description
        if text is None:
            doc = getattr(function, "__doc__", None) or ""
            text = doc.strip().splitlines()[0] if doc.strip() else ""
        registry.register(
            LanguageDescriptor(name, patterns, function, priority=priority, description=text)
        )
        return function

    return decorate


def _validate_name(name, kind):
    if not isinstance(name, str) or not name.strip():
        raise RegistrationError(f"{kind} name must be a non-empty string")
    return name


def _validate_patterns(patterns, kind):
    for pattern in patterns:
        if not isinstance(pattern, str) or not pattern.strip():
            raise RegistrationError(f"{kind} pattern must be a non-empty string")
    return patterns


def _validate_priority(priority, kind):
    if isinstance(priority, bool) or not isinstance(priority, int):
        raise RegistrationError(f"{kind} priority must be an integer")
    return priority


def _claims(descriptor):
    return [descriptor.name.casefold(), *(alias.casefold() for alias in descriptor.aliases)]


def _validate_aliases(descriptor):
    for alias in descriptor.aliases:
        if not isinstance(alias, str) or not alias.strip():
            raise RegistrationError("language alias must be a non-empty string")
    claims = _claims(descriptor)
    if len(set(claims)) != len(claims):
        raise RegistrationError(f"language {descriptor.name!r} repeats a name or alias")
    return descriptor.aliases


def _check_case_option(case_sensitive):
    if case_sensitive is not None and not isinstance(case_sensitive, bool):
        raise TypeError("case_sensitive must be None or bool")
    return case_sensitive


def _match_pattern(pattern, filename, case_sensitive):
    if case_sensitive is None:
        return fnmatch.fnmatch(filename, pattern)
    if case_sensitive:
        return fnmatch.fnmatchcase(filename, pattern)
    return fnmatch.fnmatchcase(filename.casefold(), pattern.casefold())


class ProcessorDescriptor:
    """A named model transformation applied by a ProcessorRegistry."""

    def __init__(self, name, function, *, priority=0):
        self.name = name
        self.function = function
        self.priority = priority

    def __repr__(self):
        return f"ProcessorDescriptor({self.name!r}, priority={self.priority!r})"


class ProcessorRegistry:
    """Ordered, case-insensitive model processors applied in priority order."""

    def __init__(self):
        self._entries = []

    def register(self, processor):
        if not isinstance(processor, ProcessorDescriptor):
            raise RegistrationError("expected a ProcessorDescriptor")
        _validate_name(processor.name, "processor")
        if not callable(processor.function):
            raise RegistrationError("processor function must be callable")
        _validate_priority(processor.priority, "processor")
        if self.find(processor.name) is not None:
            raise RegistrationError(f"processor {processor.name!r} is already registered")
        self._entries.append(processor)
        return processor

    def find(self, name):
        if not isinstance(name, str):
            return None
        folded = name.casefold()
        for entry in self._entries:
            if entry.name.casefold() == folded:
                return entry
        return None

    def descriptors(self):
        return tuple(self._entries)

    def __len__(self):
        return len(self._entries)

    def ordered(self):
        return tuple(sorted(self._entries, key=lambda entry: -entry.priority))

    def apply(self, model, *, names=None):
        if names is None:
            selected = list(self.ordered())
        else:
            if isinstance(names, str) or not hasattr(names, "__iter__"):
                raise RegistrationError("names must be an iterable of processor names")
            wanted = set()
            for name in names:
                entry = self.find(name)
                if entry is None:
                    raise RegistrationError(f"unknown processor {name!r}")
                wanted.add(entry.name.casefold())
            selected = [entry for entry in self.ordered() if entry.name.casefold() in wanted]
        current = model
        for entry in selected:
            current = entry.function(current)
        return current

    def unregister(self, name):
        if not isinstance(name, str):
            raise RegistrationError("processor name must be a string")
        folded = name.casefold()
        for index, entry in enumerate(self._entries):
            if entry.name.casefold() == folded:
                del self._entries[index]
                return entry
        return None

    def replace(self, processor):
        if not isinstance(processor, ProcessorDescriptor):
            raise RegistrationError("expected a ProcessorDescriptor")
        _validate_name(processor.name, "processor")
        if not callable(processor.function):
            raise RegistrationError("processor function must be callable")
        _validate_priority(processor.priority, "processor")
        folded = processor.name.casefold()
        for index, entry in enumerate(self._entries):
            if entry.name.casefold() == folded:
                self._entries[index] = processor
                return entry
        self._entries.append(processor)
        return None

    def register_all(self, processors):
        batch = list(processors)
        seen = set()
        for entry in batch:
            if not isinstance(entry, ProcessorDescriptor):
                raise RegistrationError("expected a ProcessorDescriptor")
            _validate_name(entry.name, "processor")
            if not callable(entry.function):
                raise RegistrationError("processor function must be callable")
            _validate_priority(entry.priority, "processor")
            folded = entry.name.casefold()
            if folded in seen or self.find(entry.name) is not None:
                raise RegistrationError(f"processor {entry.name!r} is already registered")
            seen.add(folded)
        self._entries.extend(batch)
        return None


class Workspace:
    """A local directory whose files are loaded through registered language parsers."""

    def __init__(self, root, registry, processors=None):
        self.root = Path(root)
        self.registry = registry
        self.processors = processors
        self._cache = {}

    def paths(self, *, case_sensitive=None, recursive=True):
        base = self.root
        entries = base.rglob("*") if recursive else base.iterdir()
        found = []
        for path in sorted(entries):
            if not path.is_file():
                continue
            relative = path.relative_to(base).as_posix()
            if self.registry.candidates(relative, case_sensitive=case_sensitive):
                found.append(relative)
        return tuple(sorted(found))

    def load(self, relative, *, preferred=None):
        target = _workspace_path(self.root, relative)
        descriptor = self.registry.for_filename(relative, preferred=preferred)
        if descriptor.parser is None:
            raise RegistrationError(f"language {descriptor.name!r} has no parser")
        if relative in self._cache:
            return self._cache[relative]
        model = descriptor.parser(target.read_text(encoding="utf-8"))
        if self.processors is not None:
            model = self.processors.apply(model)
        self._cache[relative] = model
        return model

    def invalidate(self, relative=None):
        if relative is None:
            removed = len(self._cache)
            self._cache.clear()
            return removed
        if relative in self._cache:
            del self._cache[relative]
            return 1
        return 0

    def load_all(self):
        return {relative: self.load(relative) for relative in self.paths()}

    def classify(self, *, preferred=None, case_sensitive=None):
        result = {}
        for relative in self.paths(case_sensitive=case_sensitive):
            try:
                try:
                    descriptor = self.registry.for_filename(
                        relative, preferred=preferred, case_sensitive=case_sensitive
                    )
                except RegistrationError as error:
                    if preferred is None or "preferred language" not in str(error):
                        raise
                    descriptor = self.registry.for_filename(
                        relative, case_sensitive=case_sensitive
                    )
            except RegistrationError as error:
                raise RegistrationError(f"cannot classify {relative!r}: {error}") from error
            result[relative] = descriptor.name
        return result


def _workspace_path(root, relative):
    if not isinstance(relative, str):
        raise ValueError("workspace path must be a string")
    root_path = Path(root).resolve()
    target = (root_path / relative).resolve()
    if target != root_path and root_path not in target.parents:
        raise ValueError(f"path escapes workspace root: {relative!r}")
    return target
