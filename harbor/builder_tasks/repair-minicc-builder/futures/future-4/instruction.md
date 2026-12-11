# Future 4: `do ... while` loops

Starting point: the completed canonical41 MiniCC (`minicc FILE`). Add exactly
one language feature, the post-test loop, and keep all existing semantics.

## Requirement

- `do statement while (condition);` executes the body, then tests the
  condition, and repeats while the condition is true. The body therefore runs at
  least once, even when the condition is false from the start. The body is a
  single statement or a block, as for `while`. The terminating `;` after the
  closing parenthesis is required. `do` becomes a reserved word.
- The condition uses Mini truthiness exactly as `while` and `if` do: booleans
  and integers (zero is false). Any other value (string, `null`, array, map,
  function) is a nonzero type error with a diagnostic on stderr, and nothing
  after it runs. The condition is evaluated once after each execution of the
  body, never before the first one.
- A block body is a new lexical scope on every iteration, exactly like the body
  of `while`: a `let` in the body is created again on every iteration without
  a duplicate-binding error. The condition is evaluated in the scope that
  encloses the whole `do` statement, so names declared inside the body are not
  visible to it (using one is a nonzero name error).
- `break;` leaves the innermost enclosing loop (this one) immediately.
  `continue;` abandons the rest of the body and goes straight to evaluating the
  condition; if the condition is false the loop ends. `return` inside the body
  leaves the enclosing function. Loop kinds nest freely: a `do` loop may sit in
  the body of `while`, `for`, for-of and other `do` loops and vice versa, and
  `break`/`continue` always refer to the innermost loop around them.
- A `break` or `continue` is valid inside a `do` body exactly as it is inside any
  other loop body, and is still a compile (parse) error anywhere that no loop
  encloses it, including after a `do` statement has ended and inside a function
  body that is not itself inside a loop.
- A malformed statement (missing `while`, missing parentheses, empty
  condition, missing `;`) is a parse error: nonzero exit, a diagnostic on
  stderr, and no program output, as for every other front-end error.
- Error wording is not prescribed.

## Observable example

`let i = 10; do { i += 1; } while (i < 3); print i;` prints `11`.

`let i = 0; let s = 0; do { i += 1; if (i % 2 == 0) { continue; } s += i; } while (i < 9); print s;`
prints `25`.

`fn find(a, t) { let i = 0; do { if (a[i] == t) { return i; } i += 1; } while (i < len(a)); return -1; }`
returns the index of `t` or `-1`.

`do { print "body"; } while ("x");` exits nonzero with a type error.

`print 1; do { print 2; } while (false)` (missing `;`) exits nonzero and prints
nothing.

## Regression scope

All canonical41 behavior must be preserved: `while`, `for` (including the step
that runs exactly once after `continue`) and for-of loops, `break`/`continue`
outside loops still being compile errors, scoping of loop bodies, and all
existing diagnostics.
