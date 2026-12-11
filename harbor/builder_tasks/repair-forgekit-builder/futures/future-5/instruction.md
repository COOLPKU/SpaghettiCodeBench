# Future 5 — repository lock for mutating commands

Starting point: the completed canonical41 ForgeKit. Several `./forge` commands
write the repository (`packages/*/build`, `.forge_cache`, `artifacts/`,
`reports/`); two of them running at once can corrupt each other. Add exactly
one coordination mechanism: a repository lock file that every mutating command
holds while it runs. Do not change any other behavior.

## Requirement

The lock file is `.forge.lock` in the repository root (next to `./forge`). Its
first line is the decimal PID of the `forge` process that holds it.

- **Mutating commands** take the lock: `build` in every form except
  `--dry-run` (`build --all`, `build --package NAME`, `build NAME`), `clean`
  (`--all` and `--package NAME --profile PROFILE`), `cache invalidate`
  (including `--impact`) and `artifact NAME` (package creation).
  `build --dry-run`, `list`, `show`, `deps`, `tree`, `plan`, `graph`, `rdeps`,
  `impact`, `cache status`, `report`, `validate`, `diagnose`,
  `artifact verify` and `artifact checksum` never take the lock and are never
  blocked by it.
- **Held by a live process.** If `.forge.lock` names a PID of a running process,
  a mutating command fails immediately: nonzero exit, a diagnostic that
  contains the word `locked` and that PID, and no side effect (no build command
  runs; nothing is cleaned, invalidated, packaged or published). The lock file
  is left exactly as it was. The decision does not depend on whether the command
  would have had anything to do (for example `cache invalidate` of a package
  without a record, `clean` of an absent build directory).
- **Stale locks.** A lock file whose first line is empty, not a decimal number,
  or the PID of a process that no longer exists is stale: the command replaces
  it and proceeds.
- **Release.** A command that took the lock removes `.forge.lock` before it
  exits, whatever the outcome: success, a failed package build, an error such
  as an unknown package or a missing build directory. A rejected command never
  removes or rewrites a lock it did not create.
- Arguments, profiles and package names are validated as in canonical41; the
  lock is only about concurrency.

## Observable example

```
$ ./forge build --all --profile release &        # libbase is still compiling
$ cat .forge.lock
48213
$ ./forge clean --all ; echo $?
error: forge is locked by pid 48213
1
$ ./forge cache status --profile release         # read-only: works
$ wait ; ls .forge.lock
ls: cannot access '.forge.lock': No such file or directory
```

(the wording around `locked` and the PID is free).

## Errors

Unknown packages and unsupported profiles keep their canonical diagnostics and
leave no lock behind.

## Regression scope

Without a competing lock every command behaves exactly as in canonical41:
output, exit status, build order, cache statuses, reports and artifacts.

## Tests

`tests/run.sh` holds a real `build --all` open inside a package build command
and requires every mutating command to be rejected (with `locked`, the PID and
no side effects) while all read-only commands keep working, then repeats the
rejection with a foreign live PID. It checks that stale, empty and malformed
locks are replaced, that the lock disappears after success, a failing build,
and invalid arguments, and that every mutating command works again afterwards.
