# Future 5 — optional solver options with defaults

The canonical app ships the C99 `numsim` CLI. `numsim sparse-solve --input
matrix.mtx --rhs rhs.mtx --solver cg --precond none|jacobi --tol t --maxiter n`
and `numsim poisson --nx n --ny n --x0 a --x1 b --y0 c --y1 d --source
source.mtx --bc-left|right|bottom|top dirichlet|neumann:file --solver jacobi
--tol t --maxiter n` currently require every option, including the solver
selection, the tolerance and the iteration bound, on every invocation. Both
commands may also take `--output path` and `--history path`. This future adds
one behavior: defaults for those four solver options.

## Required behavior

In both commands the solver options become optional with these defaults:

| option | `sparse-solve` default | `poisson` default |
|---|---|---|
| `--solver` | `cg` | `jacobi` |
| `--precond` | `none` | (not applicable) |
| `--tol` | `1e-8` | `1e-8` |
| `--maxiter` | `1000` | `1000` |

- Omitting any subset of these options is exactly equivalent to passing the
  default value: the report, the solution file and the history file are
  byte-identical to the run with the options spelled out. This includes a run
  that is stopped by the default iteration bound (`iterations: 1000`,
  `converged: no`, a history with 1001 entries).
- Options that are given keep their canonical meaning and validation, and an
  invalid value is never replaced by a default.

## Errors

- A given `--tol`, `--maxiter`, `--precond` or `--solver` with an invalid value
  (a non-positive, non-finite or unparsable tolerance, a negative or unparsable
  iteration bound, an unknown solver or preconditioner) exits nonzero without
  writing `--output` or `--history`, whether or not the other solver options
  are present.
- The remaining options stay required: `--input` and `--rhs` for
  `sparse-solve`; `--nx`, `--ny`, `--x0`, `--x1`, `--y0`, `--y1`, `--source`
  and the four `--bc-*` options for `poisson`. A command that omits one exits
  nonzero without writing anything.

## Regression scope

Solver arithmetic, report, solution and history formats, boundary assembly,
Matrix Market reading and writing and all library functions remain unchanged.
