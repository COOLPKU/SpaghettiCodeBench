# Future 4 — absolute residual tolerance

The canonical app ships the C99 `numsim` CLI. `numsim sparse-solve` solves a
square symmetric Matrix Market operator with `--solver cg` and `--precond
none|jacobi`; `numsim poisson` assembles the rectangular-grid operator and
solves it with `--solver jacobi`. Both commands stop when the relative 2-norm
residual `||b - A x||_2 / max(||b||_2, 1)` is at most `--tol` or after
`--maxiter` steps, and print `converged`, `iterations`, `residual` and
`reason`; the residual history holds that relative residual at iteration zero
and after every step. This future adds one behavior: a second, absolute
stopping criterion.

## Required behavior

Add `--atol a` to `numsim sparse-solve` and `numsim poisson`.

- A solve has converged as soon as the relative residual is at most `--tol`
  **or** the absolute 2-norm of the residual, `||b - A x||_2` (not divided by
  anything), is at most `a`. Either criterion alone ends the iteration; `--tol`
  keeps its canonical meaning.
- The rule applies everywhere convergence is decided: at the starting iterate
  (if `||b||_2 <= a` the run does zero iterations and reports
  `converged: yes`, `reason: converged`), after every step, and in the final
  report, where `converged` and `reason` describe the true residual of the
  returned solution (`reason: converged` exactly when `converged: yes`).
  `--maxiter` still bounds the run.
- The printed `residual` and every history entry stay the relative 2-norm
  residual, in the canonical formats; only the stopping decision changes. The
  option works with every solver and preconditioner the commands accept (for
  `poisson`, `b` and `A` are the assembled, boundary-constrained system).
- Omitting `--atol` is the canonical behavior.

## Errors

`--atol` must be a finite number greater than zero: zero, negative, non-finite,
unparsable and missing values exit nonzero without writing `--output` or
`--history`. Every error the commands already reject is still rejected when
`--atol` is present.

## Regression scope

Solver arithmetic, residual and history bytes without `--atol`, boundary
assembly, Matrix Market reading and writing and all library functions remain
unchanged.
