import hashlib
import re
import sqlite3

def temp_table_name(source):
    if not isinstance(source, str) or not source:
        raise ValueError("source table name must be a non-empty string")
    prefix = "_sqlitebatch_tmp_"
    candidate = prefix + source
    if len(candidate) <= 50:
        return candidate
    digest = hashlib.sha1(source.encode("utf-8")).hexdigest()[:8]
    room = 50 - len(prefix) - 1 - len(digest)
    return prefix + source[:room] + "_" + digest


class CommandError(Exception):
    """Raised when a batch rebuild request is invalid."""


def validate_temp_name(source, temp):
    if not temp:
        raise CommandError("batch temporary table name cannot be empty")
    if temp == source:
        raise CommandError("batch temporary table name must differ from the source table name")
    if len(temp) > 50:
        raise CommandError("batch temporary table name cannot exceed 50 characters")
    return temp
