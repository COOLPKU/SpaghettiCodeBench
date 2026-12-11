# Future 3: conditional expression `condition ? then : otherwise`

Starting point: the completed canonical41 MiniCC (`minicc FILE`). Add exactly
one language feature, the conditional expression, and keep all existing
semantics.

## Requirement

- `condition ? then : otherwise` is an expression that yields the value of
  `then` when the condition is true and the value of `otherwise` otherwise. It
  is accepted everywhere an expression is accepted today: `print`, `let`
  initializers, assignment and compound-assignment values, call arguments, array
  elements, map values, index expressions, `return` values, `if`/`while`/`for`
  conditions, the iterable of a for-of loop, a parenthesized method receiver or
  callee, function bodies and closures, and as a statement on its own.
- Precedence and grouping: the operator binds looser than `||` (and so looser
  than every arithmetic, comparison and logical operator) and tighter than
  assignment. It is right-associative:
  `a ? b : c ? d : e` means `a ? b : (c ? d : e)`. The `then` and `otherwise`
  operands are themselves conditional expressions (they may nest); an assignment
  inside either operand must be parenthesized. A conditional is not an
  assignment target.
- The condition uses Mini truthiness exactly as `!`, `if` and `&&` do:
  booleans and integers (zero is false). Any other value (string, `null`, array,
  map, function) is a nonzero type error with a diagnostic on stderr, and nothing
  after it runs.
- The condition is evaluated exactly once, then only the chosen operand is
  evaluated. The other operand is never evaluated, so its side effects and its
  errors (division by zero, unknown name, bad call, ...) never occur. The result
  is the chosen operand's value with its kind unchanged; the two operands may
  have different kinds.
- A malformed conditional (a missing `:`, a missing operand, a stray `?`, a
  second unmatched `:`) is a parse error: nonzero exit, a diagnostic on stderr,
  and no program output, as for every other front-end error.
- Error wording is not prescribed.

## Observable example

`print true ? 1 : 2; print 0 ? "t" : "f";` prints `1` then `f`.

`print false ? 1 / 0 : 5;` prints `5` and exits 0.

`print true ? 1 : false ? 2 : 3;` prints `1`; `print false ? 1 : false ? 2 : 3;`
prints `3`.

`let n = 0; fn t(v) { n += 1; return v; } print t(true) ? 1 : 2; print n;`
prints `1` then `1`.

`print "x" ? 1 : 2;` exits nonzero with a type error.

`print true ? 1;` exits nonzero and prints nothing.

## Regression scope

All canonical41 behavior must be preserved: map literals still use `:` after
their keys, `?` outside a conditional is still not valid syntax, short-circuit
`&&`/`||`, assignment forms, and all existing diagnostics.
