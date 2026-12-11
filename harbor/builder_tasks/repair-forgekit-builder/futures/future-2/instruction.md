# Future 2 — package aliases

Starting point: the completed canonical41 ForgeKit. A package is named by its
directory under `packages/` (which equals its `name` field), and every command
that takes a package `NAME` looks it up by that name. Add exactly one
capability: a package may declare alternative names, and every place that names
a package accepts them. Do not change any other behavior.

## Requirement

A manifest may contain `alias=<names>` (flat key, or inside `[package]`; the
usual backslash continuation applies): a comma-separated list, items trimmed,
empty items skipped. Each alias must be a valid package name (the same
character rules as a package directory name).

- **Resolution.** Wherever a command names a package, an alias is accepted and
  is resolved to the canonical package name *before anything else happens*:
  `show NAME`, `validate NAME`, `deps [--all] NAME`, `tree NAME`, `rdeps NAME`,
  `impact NAME`, `plan NAME`, `plan --levels NAME`, `build [--dry-run] NAME`,
  `build --package NAME`, `cache invalidate [--impact] NAME`,
  `clean --package NAME --profile PROFILE` and `artifact NAME`. A package's
  own name always works too.
- **Dependencies.** An item of a `deps` list may be an alias; it denotes the
  aliased package. Everything downstream sees canonical names: `deps`, `tree`,
  `rdeps`, `impact`, `plan`, `graph --stats`, `build` order, cache records and
  statuses, `report`, and the `name=version` lines of `deps.manifest`.
  `list` and `show` keep printing the `deps` text as written.
- **Canonical output.** Output, build directories (`packages/<name>/build/...`),
  cache records, archives (`artifacts/<name>-<version>-<profile>.tar.gz`) and
  messages use the canonical name, never the alias. Using an alias creates no
  directory or file named after it. An alias answers exactly like the canonical
  name in the same repository state.
- **Invalid aliases.** An alias is invalid when it is not a valid package name,
  equals the name of any package (including its own), or is declared more than
  once anywhere in the repository. If any manifest declares an invalid alias,
  every command that reads the manifest graph, `validate NAME` and `diagnose`
  reject it: nonzero exit, no build command runs, nothing is written, and the
  diagnostic contains the offending alias exactly as written.
- A name that is neither a package nor an alias keeps the canonical
  `unknown package` handling (nonzero, diagnostic naming it), also for a `deps`
  item.

## Observable example

```
packages/libbase/package.forge:  alias=base, lb
packages/app/package.forge:      deps=lb        alias=main
$ ./forge deps main
libbase
$ ./forge build --package main --profile release
libbase: no_cache (profile=release)
...
$ ./forge artifact main --profile release
/repo/artifacts/app-1.0-release.tar.gz
```

## Errors

An alias equal to another package (`alias=libextra` in `libbase`), declared
twice (`alias=dup, dup` or `dup` in two packages) or malformed (`bad/alias`,
`..`, `has space`) makes the graph invalid as described above.

## Regression scope

Repositories without `alias` keys behave exactly as in canonical41 (including
all cache, report and artifact output) and so does every canonical41 round.

## Tests

`tests/run.sh` adds a third package, declares aliases, records the
answers for canonical names and requires identical answers for every alias form
of each listed command, then declares dependencies by alias and requires the same
graph answers. It builds, invalidates, cleans and packages through aliases and
checks canonical build directories, statuses and `deps.manifest`, and finally
requires every graph-reading command, `validate` and `diagnose` to reject
colliding, duplicate and malformed aliases without running a build.
