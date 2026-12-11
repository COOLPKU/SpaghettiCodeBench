# Future 4 — Dry-run mode for every output path

Starting from the completed 41-round `profilerpt` implementation, a report can
leave the process in two ways: `write_report(path, report, format='text', *,
exclusive=False)` writes a file (creating parent directories, rejecting an
existing target with `FileExistsError` when `exclusive=True`), and the CLI
`main(argv)` prints to standard output or writes the `-o/--output` file. There
is no way to check that an output would succeed without producing it.

## Change

Add a dry-run mode that goes through the same pipeline as a real run but
produces nothing:

- `write_report(path, report, format='text', *, exclusive=False, dry_run=False)`:
  with `dry_run=True` the report is still rendered in the requested format
  (so an unknown format raises the same `ValueError` as a real write) and the
  exclusivity rule is still enforced (`exclusive=True` and an existing target
  raise `FileExistsError`), but no file is created or modified and no
  directory is created. It returns the destination path exactly as a real
  write would (`Path(result) == Path(path)`).
- CLI `--dry-run` flag (`args.dry_run`, default `False`): `main` performs the
  complete run — loading, validating, `--function`/`--top` filtering,
  `--summary` or `--format` rendering — but writes nothing to standard output,
  does not create or modify the `-o/--output` file (or its parent
  directories), and returns `0`.

## Observable contract

- `dry_run` must be a `bool`; any other value (`0`, `1`, `'yes'`, `None`)
  raises `ValueError` and nothing is written.
- Every error a real run raises is also raised by the dry run with the same
  exception type: an unknown `format`, an existing exclusive target
  (`FileExistsError`), and for `main` an unreadable or invalid input file
  (`ValueError` whose message begins with `cannot load report`) or an input
  report containing an invalid frame (`ValueError`).
- A dry run leaves an existing destination's bytes untouched, even when
  `exclusive=False` (which would replace it in a real run), and does not use
  up exclusivity: a dry run followed by a real `exclusive=True` write to the
  same new path succeeds.
- `dry_run=False` (explicit or default) behaves exactly as in earlier rounds.

## Errors

`ValueError` for a non-bool `dry_run` or an unknown format; `FileExistsError`
for an existing exclusive target; input-file errors as published in earlier
rounds.

## Regression scope

Real writes (replace by default, parent-directory creation, exclusive
`FileExistsError` leaving the bytes untouched) and CLI output routing to
standard output or `-o` are unchanged when `dry_run` / `--dry-run` is absent.
