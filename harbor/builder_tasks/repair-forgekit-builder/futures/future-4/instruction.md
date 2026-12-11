# Future 4 — `FORGE_PROFILE` default profile

Starting point: the completed canonical41 ForgeKit. Commands that work on one
build profile take `--profile PROFILE`; when the flag is omitted they fall back
to the canonical default (or, for `cache status`, `cache invalidate` and
`clean --package`, to "all profiles" / an error). Add exactly one policy: an
environment variable that supplies the profile wherever the flag is omitted. Do
not change any other behavior.

## Requirement

If the environment variable `FORGE_PROFILE` is set and non-empty, every
invocation of a command that accepts `--profile` and omits it behaves exactly
as if `--profile "$FORGE_PROFILE"` had been given. These commands are:

`build` (all forms, including `--dry-run`), `clean --package NAME`,
`cache status`, `cache invalidate [--impact] NAME`, `artifact NAME`,
`report` and `report --json`.

- **Precedence.** An explicit `--profile` always wins; the variable is not
  examined at all then, even when its value is unsupported.
- **Empty or unset.** `FORGE_PROFILE` empty or unset changes nothing: the
  canonical default profile is used, `cache status` still lists every profile,
  `cache invalidate` still removes every profile's record, and
  `clean --package NAME` without `--profile` still fails.
- **Unsupported value.** If the variable is set to a value that is not a
  supported profile, every command above that omits `--profile` fails: nonzero
  exit, nothing built, cleaned, invalidated or packaged, and a diagnostic that
  contains `unsupported profile` and the value.
- **Commands without a profile** (`list`, `show`, `deps`, `tree`, `rdeps`,
  `impact`, `plan`, `graph --stats`, `validate`, `diagnose`, `clean --all`,
  `artifact verify`, `artifact checksum`) ignore `FORGE_PROFILE`, including an
  unsupported value.
- Nothing else about the commands changes: output format, order, directories
  (`packages/<name>/build/<profile>`), archive names
  (`artifacts/<name>-<version>-<profile>.tar.gz`) and cache records.

## Observable example

```
$ FORGE_PROFILE=debug ./forge build --all           # same as --profile debug
$ ls packages/app/build
debug
$ FORGE_PROFILE=debug ./forge artifact app
.../artifacts/app-1.0-debug.tar.gz
$ FORGE_PROFILE=debug ./forge cache status --profile release   # flag wins
$ FORGE_PROFILE=bogus ./forge report ; echo $?
error: unsupported profile: bogus
1
```

## Errors

Unknown packages keep their canonical diagnostics; an unsupported explicit
`--profile` keeps its canonical `unsupported profile` diagnostic.

## Regression scope

Without `FORGE_PROFILE` every command behaves exactly as in canonical41, and so
does every canonical41 round.

## Tests

`tests/run.sh` builds with the variable, then for `report`, `report --json`,
`cache status` and both dry-run forms compares the variable's answer with the
explicit-flag answer of the same repository state (both profiles), checks flag
precedence and empty values, runs `build --package`, `artifact`,
`clean --package` and both `cache invalidate` forms through the variable and
inspects the profile directories, archives and statuses, and finally requires
every profile-using command to reject an unsupported value without side effects
while profile-less commands and explicit flags are unaffected.
