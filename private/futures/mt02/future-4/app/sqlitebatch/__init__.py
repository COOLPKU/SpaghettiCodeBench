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


class Plan:
    def __init__(self, connection, table, *, copy_from=None, reorder=(), new_name=None):
        if new_name is not None and (not isinstance(new_name, str) or not new_name):
            raise CommandError("new table name must be a non-empty string")
        self.connection = connection
        self.table = table
        self.final_name = new_name or table
        validate_copy_from(table, None, copy_from)
        self.temp_name = validate_temp_name(table, temp_table_name(table))
        self.source_columns = reflect_columns(connection, table)
        self.reorder = check_reorder([column.name for column in self.source_columns], reorder)
        self.additions = []
        self.renames = []
        self.drops = []
        self.create_indexes = []
        self.drop_indexes = []
        self.rename_indexes = []
        self.primary_key = None


class Table:
    def __init__(self, name, schema=None):
        self.name = name
        self.schema = schema


def validate_copy_from(table, schema, copy_from):
    if copy_from is not None:
        if copy_from.name != table:
            raise CommandError("copy_from table name must match the target table")
        if copy_from.schema != schema:
            raise CommandError("copy_from table schema must match the target table")
    return copy_from


def check_reorder(known, groups):
    known = set(known)
    normalized = []
    unknown = set()
    for group in groups or ():
        if isinstance(group, str) or not hasattr(group, "__iter__"):
            raise TypeError("reorder groups must be sequences of column names")
        names = tuple(group)
        for name in names:
            if name not in known:
                unknown.add(name)
        normalized.append(names)
    if unknown:
        raise CommandError("reorder references unknown columns: " + ", ".join(repr(name) for name in sorted(unknown)))
    for names in normalized:
        repeated = sorted({name for name in names if names.count(name) > 1})
        if repeated:
            raise CommandError("reorder repeats columns: " + ", ".join(repr(name) for name in repeated))
    return tuple(normalized)


def quote_ident(name):
    if not isinstance(name, str) or not name:
        raise CommandError("identifier must be a non-empty string")
    return '"' + name.replace('"', '""') + '"'


class Column:
    def __init__(self, name, type_name="", *, not_null=False, default=None, primary_key=False):
        self.name = name
        self.type_name = type_name
        self.not_null = bool(not_null)
        self.default = default
        self.primary_key = bool(primary_key)
        self.source_name = None
        self.key_position = 0


def reflect_columns(connection, table):
    columns = []
    for row in connection.execute(f"PRAGMA table_info({quote_ident(table)})"):
        column = Column(row[1], row[2] or "", not_null=bool(row[3]), default=row[4], primary_key=bool(row[5]))
        column.source_name = column.name
        column.key_position = row[5]
        columns.append(column)
    return columns


def _copy_column(column):
    copy = Column(column.name, column.type_name, not_null=column.not_null, default=column.default, primary_key=column.primary_key)
    copy.source_name = column.source_name
    copy.key_position = column.key_position
    return copy


def _target_columns(plan):
    targets = [_copy_column(column) for column in plan.source_columns]
    for old_name, new_name in plan.renames:
        for column in targets:
            if column.name == old_name:
                column.name = new_name
    targets = [column for column in targets if column.name not in plan.drops]
    for added in plan.additions:
        copy = _copy_column(added)
        copy.source_name = None
        before = getattr(added, "insert_before", None)
        after = getattr(added, "insert_after", None)
        names = [column.name for column in targets]
        if before is not None:
            targets.insert(names.index(before), copy)
        elif after is not None:
            targets.insert(names.index(after) + 1, copy)
        else:
            targets.append(copy)
    return targets


def _column_ddl(column, inline_key=False):
    parts = [quote_ident(column.name)]
    if column.type_name:
        parts.append(column.type_name)
    if inline_key:
        parts.append("PRIMARY KEY")
    if column.not_null:
        parts.append("NOT NULL")
    if column.default is not None:
        parts.append("DEFAULT " + column.default)
    return " ".join(parts)


def _primary_key_names(plan, targets):
    names = [column.name for column in targets]
    if plan.primary_key is not None:
        missing = sorted({name for name in plan.primary_key if name not in names})
        if missing:
            raise CommandError("primary key references unknown columns: " + ", ".join(repr(name) for name in missing))
        return list(plan.primary_key)
    flagged = [column for column in targets if column.primary_key]
    flagged.sort(key=lambda column: column.key_position or len(targets) + 1)
    return [column.name for column in flagged]


def _create_sql(temp_name, columns, checks=(), key=()):
    inline = key[0] if len(key) == 1 else None
    parts = [_column_ddl(column, column.name == inline) for column in columns]
    if len(key) > 1:
        parts.append("PRIMARY KEY (" + ", ".join(quote_ident(name) for name in key) + ")")
    for name, expression in checks:
        parts.append(f"CONSTRAINT {quote_ident(name)} CHECK ({expression})")
    body = ", ".join(parts)
    return f"CREATE TABLE {quote_ident(temp_name)} ({body})"


def _source_expression(column):
    if column.source_name is None:
        return column.default if column.default is not None else "NULL"
    return quote_ident(column.source_name)


def _copy_sql(temp_name, columns, table):
    targets = ", ".join(quote_ident(column.name) for column in columns)
    sources = ", ".join(_source_expression(column) for column in columns)
    return f"INSERT INTO {quote_ident(temp_name)} ({targets}) SELECT {sources} FROM {quote_ident(table)}"


def apply(plan):
    connection = plan.connection
    targets = _target_columns(plan)
    if not targets:
        raise CommandError("cannot rebuild a table with no columns")
    key = _primary_key_names(plan, targets)
    definitions = _index_definitions(plan, _reflect_indexes(connection, plan.table), targets)
    checks = _preserved_checks(connection, plan.table, targets)
    temp_name = plan.temp_name
    connection.execute("SAVEPOINT sqlitebatch")
    try:
        connection.execute(_create_sql(temp_name, targets, checks, key))
        connection.execute(_copy_sql(temp_name, targets, plan.table))
        connection.execute(f"DROP TABLE {quote_ident(plan.table)}")
        connection.execute(f"ALTER TABLE {quote_ident(temp_name)} RENAME TO {quote_ident(plan.final_name)}")
        _create_indexes(connection, plan.final_name, definitions)
    except BaseException:
        connection.execute("ROLLBACK TO sqlitebatch")
        connection.execute("RELEASE sqlitebatch")
        raise
    connection.execute("RELEASE sqlitebatch")
    return plan


def add_column(plan, column, *, insert_before=None, insert_after=None):
    if any(source.name == column.name for source in plan.source_columns):
        raise CommandError(f"column already exists: {column.name!r}")
    if any(added.name == column.name for added in plan.additions):
        raise CommandError(f"column already added: {column.name!r}")
    if column.not_null and column.default is None:
        raise CommandError("a NOT NULL added column requires a default")
    if insert_before is not None and insert_after is not None:
        raise CommandError("conflicting placement constraints: insert_before and insert_after")
    available = {source.name for source in plan.source_columns}
    available |= {added.name for added in plan.additions}
    for anchor in (insert_before, insert_after):
        if anchor is not None and anchor not in available:
            raise CommandError(f"unknown anchor column: {anchor!r}")
    column.insert_before = insert_before
    column.insert_after = insert_after
    plan.additions.append(column)


def rename_column(plan, old_name, new_name):
    known = {column.name for column in plan.source_columns}
    if old_name not in known:
        raise CommandError(f"cannot rename unknown column: {old_name!r}")
    reserved = known | {column.name for column in plan.additions}
    reserved |= {renamed for _, renamed in plan.renames}
    if new_name != old_name and new_name in reserved:
        raise CommandError(f"rename target already in use: {new_name!r}")
    plan.renames.append((old_name, new_name))


def drop_column(plan, name):
    known = {column.name for column in plan.source_columns}
    if name not in known:
        raise CommandError(f"cannot drop unknown column: {name!r}")
    plan.drops.append(name)


def set_primary_key(plan, columns):
    if isinstance(columns, str) or not hasattr(columns, "__iter__"):
        raise CommandError("primary key columns must be a sequence of column names")
    names = tuple(columns)
    if not names:
        raise CommandError("primary key requires at least one column")
    if any(not isinstance(name, str) or not name for name in names):
        raise CommandError("primary key column names must be non-empty strings")
    repeated = sorted({name for name in names if names.count(name) > 1})
    if repeated:
        raise CommandError("primary key repeats columns: " + ", ".join(repr(name) for name in repeated))
    plan.primary_key = names


def _reflect_indexes(connection, table):
    definitions = {}
    for row in connection.execute(f"PRAGMA index_list({quote_ident(table)})"):
        name = row[1]
        if name.startswith("sqlite_autoindex_"):
            continue
        columns = [info[2] for info in connection.execute(f"PRAGMA index_info({quote_ident(name)})")]
        if any(column is None for column in columns):
            continue
        definitions[name] = (tuple(columns), bool(row[2]))
    return definitions


def _index_definitions(plan, existing, targets):
    rename_map = dict(plan.renames)
    names = {column.name for column in targets}
    definitions = []
    for name, (columns, unique) in existing.items():
        mapped = tuple(rename_map.get(column, column) for column in columns)
        if not all(column in names for column in mapped):
            continue
        definitions.append((name, mapped, unique))
    present = {name for name, _, _ in definitions}
    for request in plan.create_indexes:
        missing = sorted({column for column in request["columns"] if column not in names})
        if missing:
            raise CommandError("index references unknown columns: " + ", ".join(repr(name) for name in missing))
        if request["name"] in present:
            if request["if_not_exists"]:
                continue
            raise CommandError(f"index name already in use: {request['name']!r}")
        definitions.append((request["name"], tuple(request["columns"]), request["unique"]))
        present.add(request["name"])
    dropped = set(plan.drop_indexes)
    definitions = [definition for definition in definitions if definition[0] not in dropped]
    present = {name for name, _, _ in definitions}
    index_renames = dict(plan.rename_indexes)
    for old_name, _ in plan.rename_indexes:
        if old_name not in present:
            raise CommandError(f"cannot rename unknown index: {old_name!r}")
    return [(index_renames.get(name, name), columns, unique) for name, columns, unique in definitions]


def _create_indexes(connection, table, definitions):
    for name, columns, unique in definitions:
        keyword = "UNIQUE " if unique else ""
        column_sql = ", ".join(quote_ident(column) for column in columns)
        connection.execute(f"CREATE {keyword}INDEX {quote_ident(name)} ON {quote_ident(table)} ({column_sql})")


def create_index(plan, name, columns, *, unique=False, if_not_exists=False):
    plan.create_indexes.append({"name": name, "columns": tuple(columns), "unique": bool(unique), "if_not_exists": if_not_exists})


def drop_index(plan, name):
    plan.create_indexes[:] = [request for request in plan.create_indexes if request["name"] != name]
    plan.drop_indexes.append(name)


def rename_index(plan, old_name, new_name):
    if not isinstance(new_name, str) or not new_name:
        raise CommandError("index name must be a non-empty string")
    plan.rename_indexes.append((old_name, new_name))


def _check_constraints(connection, table):
    row = connection.execute("SELECT sql FROM sqlite_master WHERE type = 'table' AND name = ?", (table,)).fetchone()
    if row is None or not row[0]:
        return []
    sql = row[0]
    pattern = re.compile(r"CONSTRAINT\s+(\"[^\"]*\"|\[[^\]]*\]|`[^`]*`|[A-Za-z_][A-Za-z0-9_]*)\s+CHECK\s*\(", re.IGNORECASE)
    checks = []
    for match in pattern.finditer(sql):
        raw = match.group(1)
        name = raw[1:-1] if raw[:1] in ('"', "[", "`") else raw
        start = match.end() - 1
        depth = 0
        end = None
        for position in range(start, len(sql)):
            character = sql[position]
            if character == "(":
                depth += 1
            elif character == ")":
                depth -= 1
                if depth == 0:
                    end = position
                    break
        if end is not None:
            checks.append((name, sql[start + 1:end].strip()))
    return checks


def _referenced_columns(expression, known):
    known = set(known)
    referenced = set()
    for token in re.findall(r'\"[^\"]*\"|\[[^\]]*\]|`[^`]*`|[A-Za-z_][A-Za-z0-9_]*', expression):
        name = token[1:-1] if token[:1] in ('"', "[", "`") else token
        if name in known:
            referenced.add(name)
    return referenced


def _preserved_checks(connection, table, targets):
    target_names = {column.name for column in targets}
    source_names = {column.name for column in reflect_columns(connection, table)}
    known = target_names | source_names
    preserved = []
    for name, expression in _check_constraints(connection, table):
        referenced = _referenced_columns(expression, known)
        missing = sorted(referenced - target_names)
        if missing:
            raise CommandError("constraint " + repr(name) + " references removed columns: " + ", ".join(repr(column) for column in missing))
        preserved.append((name, expression))
    return preserved
