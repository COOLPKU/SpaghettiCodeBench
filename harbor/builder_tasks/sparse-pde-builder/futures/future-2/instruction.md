# Future 2 — `--residual` vector output

The canonical app ships the C99 `numsim` CLI. `numsim sparse-solve` solves a
square symmetric Matrix Market operator with `--solver cg` and `--precond
none|jacobi`; `numsim poisson` assembles the rectangular-grid operator and
solves it with `--solver jacobi`. Both commands take `--tol` and `--maxiter`,
print `converged`, `iterations`, `residual` and `reason`, and optionally write
the solution (`--output`) and the residual history (`--history`). The printed
`residual` is the true relative 2-norm residual of the returned solution. This
future adds one behavior: writing that residual as a vector.

## Required behavior

Add `--residual path` to `numsim sparse-solve` and `numsim poisson`.

- After a valid solve, the command writes the true residual vector
  `r = b - A x` of the returned solution `x` to `path` as a Matrix Market
  `array real general` vector, in the same vector format as `--output`. `A` and
  `b` are the system the solver actually solved: the input operator and
  right-hand side for `sparse-solve`, and the assembled, boundary-constrained
  operator and right-hand side for `poisson` (so Dirichlet rows contribute
  `value - x`).
- The vector has one entry per unknown and is computed from the returned
  solution, including the best nonconverged estimate after `--maxiter` steps
  and, with `--maxiter 0`, the zero iterate (for which `r = b`). Its relative
  2-norm `||r||_2 / max(||b||_2, 1)` is the printed `residual`.
- The option works with every solver the command accepts, alone or together
  with `--output` and `--history`; the other files and the report are exactly
  what they are without it.

## Errors

- A missing option value or a destination that cannot be written exits nonzero.
- Every input error the commands already reject (wrong-length right-hand side or
  source, non-symmetric or missing operator, unsupported preconditioner) exits
  nonzero without writing the `--residual` file.

## Regression scope

Solver arithmetic, report, solution and history bytes, boundary assembly,
Matrix Market reading and writing, and all library functions remain unchanged.
