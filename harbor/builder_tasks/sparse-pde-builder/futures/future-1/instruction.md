# Future 1 — `--initial` starting iterate

The canonical app ships the C99 `numsim` CLI. `numsim sparse-solve` solves a
square symmetric Matrix Market operator with `--solver cg` and `--precond
none|jacobi`; `numsim poisson` assembles the rectangular-grid operator and
solves it with `--solver jacobi`. Both commands take `--tol` and `--maxiter`,
print `converged`, `iterations`, `residual` and `reason`, and optionally write
the solution (`--output`) and the residual history (`--history`). Every solver
starts from the zero iterate. This future adds one behavior: a caller-supplied
starting iterate shared by all of them.

## Required behavior

Add `--initial guess.mtx` to `numsim sparse-solve` and `numsim poisson`.

- `guess.mtx` is a Matrix Market `array real general` vector with one entry per
  unknown: the operator dimension for `sparse-solve`, `nx*ny` nodes in the
  `source` file's order for `poisson`. Boundary nodes of `poisson` are unknowns
  too.
- The solve starts from that vector instead of zero. This holds for CG with
  `--precond none`, CG with `--precond jacobi` and the `poisson` Jacobi solver;
  the iteration formulas are the canonical ones applied to the residual
  `b - A x0`.
- The residual history starts with the relative 2-norm residual
  `||b - A x0||_2 / max(||b||_2, 1)` of the guess and then has one entry per
  completed step, as before. The written solution and the printed
  `residual` are those of the returned iterate, as before.
- If the guess already meets `--tol`, the run performs zero iterations, writes
  the guess as the solution, and reports `converged: yes` with `reason:
  converged`. With `--maxiter 0` the guess itself is returned and the history
  has one entry.
- Passing an all-zero guess, or omitting `--initial`, gives the canonical zero
  start.
- The guess file is never modified.

## Errors

Each of the following exits nonzero without writing `--output` or `--history`:

- a guess file that is missing, malformed, truncated, has a shape other than
  `n 1`, a length different from the number of unknowns, or a non-finite value;
- every error the canonical commands already reject (rectangular or
  non-symmetric `sparse-solve` operator, wrong-length right-hand side or
  `poisson` source), also when `--initial` is present.

## Regression scope

Canonical solves without `--initial`, boundary assembly, Matrix Market reading
and writing, and all library functions remain unchanged.
