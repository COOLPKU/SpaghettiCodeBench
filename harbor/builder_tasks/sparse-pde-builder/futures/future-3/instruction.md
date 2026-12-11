# Future 3 — safe result files

The canonical app ships the C99 `numsim` CLI. `numsim sparse-solve` and
`numsim poisson` solve a system, print the four-line report (`converged`,
`iterations`, `residual`, `reason`) and optionally write the solution with
`--output path` and the residual history with `--history path`. Today each file
is written on its own, so a failure on the second one leaves the first behind,
and nothing stops a result path from naming one of the command's own input
files. This future adds one behavior: result files that are committed together
and never overwrite an input.

## Required behavior

Apply the following to both commands, for every solver they accept.

- All-or-nothing commit: when `--output` and/or `--history` are given, either
  every requested file is written completely, or no requested path is created
  or modified. If any requested file cannot be written (for example, its parent
  directory does not exist), the command exits nonzero, prints no report on
  stdout, and leaves every other requested path exactly as it was before the
  run: an existing file keeps its bytes, an absent path stays absent, and no
  temporary or partial file remains in any directory.
- On success the files have exactly the canonical contents and replace any
  existing file at those paths. Giving only one of the two options behaves as
  before.
- Result files must be distinct from the command's input files: `--output` and
  `--history` may not name the same path string as `--input`/`--rhs` for
  `sparse-solve`, or `--source` or the file of any `--bc-*` option for
  `poisson`, and they may not name the same path string as each other. Such a
  command exits nonzero, prints no report, creates nothing, and leaves the input
  file unchanged.
- Inputs that the command already rejects (for example a right-hand side or
  source of the wrong length) are still rejected without touching any existing
  result file.

## Regression scope

Solver arithmetic, report and history bytes, Matrix Market reading and
writing, argument parsing of the existing options and all library functions
remain unchanged.
