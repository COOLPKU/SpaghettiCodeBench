# Future 3 — `ignore` patterns in the content digest

Starting point: the completed canonical41 ForgeKit. A package's content digest
covers `package.forge`, `Makefile` and every file below `src/`; the digest
decides cache hits, `stale src` and `stale dep NAME`, and the digests recorded
for dependents. Add exactly one manifest key that removes generated or scratch
files from that digest. Do not change how anything else is hashed.

## Requirement

A package manifest may contain `ignore=<patterns>` (flat key, or inside
`[package]`; backslash continuation works as for other values).

- `<patterns>` is a comma-separated list; items are trimmed and empty items are
  skipped. An item is a shell glob matched against the path relative to the
  package directory, for example `src/gen/*`. Matching follows shell `case`
  rules, so `*` also matches `/` (`src/*.log` matches `src/deep/x.log`).
- A file below `src/` that matches any pattern of its own package is not part of
  that package's digest: adding, removing or editing it changes nothing.
  `package.forge` and `Makefile` are never ignored.
- The ignore list of a package applies wherever its digest is used, including
  the digest of a dependency seen by its dependents: editing an ignored file of
  `libbase` leaves `libbase` *and* `app` `cached`, with no rebuild. Editing any
  other file still reports `stale src` / `stale dep libbase` and rebuilds in
  dependency order.
- Every pattern must start with `src/`, contain no whitespace and no `..`
  path component. Otherwise the pattern is invalid. Invalid patterns are
  rejected by every command that reads the manifest graph, `validate NAME` and
  `diagnose`: nonzero exit, no build command runs, no cache record or report is
  written, and the diagnostic contains the pattern exactly as written.
  Validity is checked for every package, like the other graph rules.
- The ignore list itself lives in `package.forge`, so changing it is an
  ordinary manifest change (the package becomes `stale src`).

## Observable example

```
name=libbase
...
ignore=src/gen/*, src/*.log
$ ./forge build --all
$ echo regenerated >> packages/libbase/src/gen/table.c
$ ./forge cache status --profile release     # libbase and app stay cached
$ ./forge build --all                        # nothing is rebuilt
```

With `ignore=Makefile`:

```
$ ./forge build --all ; echo $?
error: libbase: invalid ignore pattern: Makefile
1
```

(the wording around the pattern is free).

## Errors

Unknown packages and unsupported profiles keep their canonical diagnostics. A
package without `ignore` hashes every file below `src/`, as in canonical41.

## Regression scope

Packages without `ignore` keep byte-identical digests, cache records, statuses,
reports, artifacts and every canonical41 round.

## Tests

`tests/run.sh` builds the fixture with scratch files below `src/`, first without
`ignore` (every file counts), then with patterns on the dependency (edits,
additions and deletions of ignored files keep both packages cached; a real edit
or a new unmatched file still rebuilds in order; `report` and `report --json`
agree), then with a pattern on the dependent, and finally requires every
reading command to reject `Makefile`, `package.forge`, `../x`, `src/../Makefile`,
`*`, `lib/*.c` and `/etc/*` without running a build.
