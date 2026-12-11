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
    raise TypeError("patterns must be a string or None")


class LanguageDescriptor:
    """A registered language name with its file patterns and parser callback."""

    def __init__(self, name, patterns, parser=None, *, priority=0, description=""):
        self.name = name
        self.patterns = _normalize_patterns(patterns)
        self.parser = parser
        self.priority = priority
        self.description = description

    def matches(self, filename):
        return any(fnmatch.fnmatch(filename, pattern) for pattern in self.patterns)

    def __repr__(self):
        return f"LanguageDescriptor({self.name!r}, {self.patterns!r}, priority={self.priority!r})"


class LanguageRegistry:
    """Ordered, case-insensitive language descriptors for local files."""

    def __init__(self):
        self._entries = []

    def register(self, descriptor):
        if not isinstance(descriptor, LanguageDescriptor):
            raise RegistrationError("expected a LanguageDescriptor")
        self._entries.append(descriptor)
        return descriptor

    def descriptors(self):
        return tuple(self._entries)

    def __len__(self):
        return len(self._entries)
