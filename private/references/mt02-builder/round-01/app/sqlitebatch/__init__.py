import hashlib
import re
import sqlite3

def temp_table_name(source):
    if not isinstance(source, str) or not source:
        raise ValueError("source table name must be a non-empty string")
    name = "_sqlitebatch_tmp_" + source
    return name[:50]
