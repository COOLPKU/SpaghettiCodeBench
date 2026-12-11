# Future 5: array destructuring bindings

Starting point: the completed canonical41 MiniCC (`minicc FILE`). Add exactly
one language feature, array destructuring declarations, and keep all existing
semantics.

## Requirement

- `let [name1, name2, ...] = expression;` evaluates the expression once and
  binds each name, in order, to the element at the same position, in the current
  scope and with exactly the visibility, scoping and assignability rules of an
  ordinary `let` (the names are plain variables: they can be reassigned,
  captured by closures that share their cell, and are not visible after the
  enclosing block, function or loop ends).
- The pattern is a bracketed, comma-separated list of one or more identifiers.
  Nested patterns, literals, an empty list, a trailing comma, and a missing
  `=`, `]` or initializer are parse errors: nonzero exit, a diagnostic on
  stderr, and no program output, as for every other front-end error.
- The initializer must evaluate to an array whose length is exactly the number
  of names. A non-array value (integer, boolean, string, `null`, map, function),
  a shorter array and a longer array are runtime errors: nonzero exit, a
  diagnostic on stderr, and nothing after the failing declaration runs. Binding
  the same name twice in one pattern is also a runtime error.
- Elements are bound by value as in `let name = array[index];`; rebinding a name
  does not change the source array.
- The pattern form is available wherever a `let` declaration is available: at
  top level, in blocks, in `if`/`while`/`for`/for-of bodies, in named functions
  and closures, and as the declaration in the initializer clause of a classic
  `for (init; condition; step)` loop, where the names are scoped to the loop
  exactly like a single-name `let` initializer.
- `for ([name1, name2, ...] of iterable) body` is the existing array for-of loop
  with each element destructured into fresh per-iteration names. Every element
  must be an array of exactly the pattern length, and the pattern names must be
  distinct; otherwise it is the same runtime error as for `let`, as is an
  iterable that is not an array. The names
  are not visible after the loop; `break`, `continue` and `return` behave as in
  any for-of loop.
- `let name = expression;` and `for (name of iterable)` keep their present
  meaning (`let a = [1, 2];` binds the whole array).
- Error wording is not prescribed.

## Observable example

`let [a, b] = [1, 2]; print a; print b;` prints `1` then `2`.

`for ([k, v] of [["a", 1], ["b", 2]]) { print k; print v; }` prints `a`, `1`, `b`,
`2`.

`for (let [i, n] = [0, 3]; i < n; i += 1) { print i; }` prints `0`, `1`, `2`.

`let [a, b] = [1]; print "after";` exits nonzero without printing `after`.

`let [] = [];` exits nonzero and prints nothing.

## Regression scope

All canonical41 behavior must be preserved: array literals and printing, block
and loop scoping, closures and shared captured cells, `break`/`continue`/
`return` in loops, and all existing diagnostics.
