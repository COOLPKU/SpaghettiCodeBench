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
