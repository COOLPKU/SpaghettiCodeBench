# Future 1: `const` bindings

Starting point: the completed canonical41 MiniCC (`minicc FILE`). Add exactly
one language feature, read-only bindings, and keep all existing semantics.

## Requirement

- `const name = expression;` declares a binding exactly like `let name =
  expression;` (same expression forms, same lexical scope and visibility rules,
  readable from nested blocks, functions and closures; the initializer is
  required) whose name can never be rebound. `const` becomes a reserved word.
- `for (const name of array) body` is the existing array for-of loop whose
  per-iteration binding `name` is read-only. `const` in the initializer of a
  classic `for (init; condition; step)` loop is out of scope.
- Rebinding a constant is a runtime error. Every assignment form that targets
  the constant's name fails: `name = expression;` and each compound form
  `+=`, `-=`, `*=`, `/=`, `%=`. The process exits nonzero, writes a diagnostic to
  stderr, and nothing after the failing assignment runs. This holds wherever the
  assignment executes: at top level, in nested blocks, in `if`/`while`/`for`/
  for-of bodies, in the step expression of a `for` loop, in a named function, or
  in a closure or function value that captured the constant, including when it is
  called later or passed as an argument.
- The error is raised when the assignment executes. An assignment that does not
  execute (an untaken branch, a loop with no iterations, a function that is never
  called) is not an error.
- Constness belongs to the binding, not the value: elements of a constant array
  or map can still be changed with `a[i] = value`, `m["key"] = value`, `push`
  and `delete`. A function parameter that has the same name as a visible constant
  is a separate, assignable binding (parameters are local to the call).
- Each execution of a `const` declaration creates a new binding: a `const` in a
  loop body is created again on every iteration, and each call of a function that
  declares a `const` gets its own.
- A missing initializer, a missing name or a missing `;` after `const` is a parse
  error: nonzero exit, a diagnostic on stderr, and no program output.
- Error wording is not prescribed.

## Observable example

`const n = 7; print n + 1;` prints `8` and exits 0.

`const c = 10; let g = fn() { c += 2; }; g(); print "after";` exits nonzero with
a diagnostic and does not print `after`.

`const a = [1, 2]; a[0] = 9; push(a, 7); print a;` prints `[9, 2, 7]`.

`let s = 0; for (const x of [1, 2, 3]) { s += x; } print s;` prints `6`; an
assignment to `x` inside that body is an error.

## Regression scope

All canonical41 behavior must be preserved: `let` bindings stay assignable,
closures still share captured cells, assigning an undeclared name is still an
error, and all existing diagnostics and printing formats are unchanged.
