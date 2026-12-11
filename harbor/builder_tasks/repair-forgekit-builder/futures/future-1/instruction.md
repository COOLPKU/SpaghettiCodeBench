# Future 1 — dependency version constraints

Starting point: the completed canonical41 ForgeKit. A `deps` value in
`package.forge` is a comma-separated list of package names (backslash
continuation joins lines). Add exactly one capability: a dependency item may
carry a version constraint that every graph-based command understands and
enforces. Do not change any other behavior.

## Requirement

A dependency item is `NAME` or `NAME<op>VERSION`, with no whitespace inside an
item. The only operators are `>=`, `<=` and `=`. `VERSION` is dotted decimal
(`[0-9]+(.[0-9]+)*`). Versions compare component by component as numbers, so
`1.10` is greater than `1.9`; a missing trailing component counts as `0`, so
`1.0` equals `1.0.0`.

- **Names only.** Every command that reports dependency names treats an item as
  the bare `NAME`: `deps NAME`, `deps --all NAME`, `tree NAME`, `rdeps NAME`,
  `impact NAME`, `plan --all`, `plan NAME`, `plan --levels NAME`,
  `graph --stats`, `build --dry-run`, `build` (execution order, caching,
  `stale dep NAME`), `cache status`, `cache invalidate --impact NAME`, `report`,
  `report --json` and `diagnose`. A graph with satisfied constraints produces
  the same output and exit status as the same graph written with bare names.
  `list` and `show` keep printing the `deps` text exactly as written.
- **Enforcement.** A constraint is satisfied when the `version` field of the
  named package satisfies `<op> VERSION`. If any package in the repository
  has a violated or malformed constraint (an unsupported operator, a missing or
  non-dotted-decimal `VERSION`), the commands listed above, and `artifact NAME`,
  reject the graph, whether or not canonical41 already rejects an unknown
  dependency edge in that command: nonzero exit, nothing built, no cache record, report or archive
  written. The diagnostic contains the package that declares the item and the
  item exactly as written (for example `libbase>=2.0`).
- **Artifacts.** `deps.manifest` keeps listing `<dependency>=<actual version>`;
  the constraint text never appears in it.
- An item whose name is not a package keeps the canonical unknown-dependency
  diagnostic.

## Observable example

With `libbase` at version `1.0` and `libextra` at `1.10`:

```
deps=libbase=1.0.0, \
     libextra>=1.9
$ ./forge deps app
libbase
libextra
```

With `deps=libbase>=2.0`:

```
$ ./forge build --all ; echo $?
error: app requires libbase>=2.0 but libbase is 1.0
1
```

(the wording after the item is free; the package and the item are required).

## Errors

Unknown packages and unsupported profiles keep their canonical diagnostics. A
cycle is still a cycle when an edge carries a constraint.

## Regression scope

Bare-name manifests behave exactly as in canonical41: plan order, cache
statuses, `stale dep NAME`, reports, artifacts and every canonical41 round are
unchanged.

## Tests

`tests/run.sh` builds a three-package graph, records the output of every
listed command for bare names, writes satisfied constraints (including a
continued line and `1.10` versus `1.9`) and requires identical output, then
builds, checks caching and `stale dep` naming, inspects `deps.manifest`, and
finally requires every listed command to reject violated, malformed and
cyclic constraint graphs without running a build command.
