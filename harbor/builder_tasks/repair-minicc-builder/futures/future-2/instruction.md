# Future 2: default parameter values

Starting point: the completed canonical41 MiniCC (`minicc FILE`). Add exactly
one language feature, default parameter values, and keep all existing
semantics.

## Requirement

- A parameter may be written `name = expression` in both function forms:
  `fn f(a, b = 10) { ... }` and `fn(a, b = 10) { ... }`. Any expression is
  allowed as a default.
- Parameters with defaults must come after every parameter without one. A
  required parameter after a default one, or a malformed default such as
  `fn f(a = ) {}`, is a parse error: nonzero exit, a diagnostic on stderr, and
  no program output.
- A call must pass at least the required parameters and at most all
  parameters, otherwise it is the existing nonzero arity error. Functions
  without defaults keep exactly their present arity rule. Builtins and methods
  are unchanged.
- Arguments are evaluated first, left to right, as before. Then every omitted
  parameter, from left to right, takes the value of its default expression.
  A default is evaluated at call time, once per call and only for an omitted
  parameter; it is never evaluated when the caller passed an argument, and an
  explicitly passed `null` is an argument. A default expression that is an array
  or map literal creates a new value on every call.
- A default is evaluated in the callee's call scope: parameters to its left are
  visible, and so are the variables the function captured. It sees the current
  value of a captured variable at call time, not the value at definition time.
- A default expression that fails (division by zero, unknown name, index out of
  bounds, ...) is an ordinary runtime error when, and only when, it is
  evaluated: nonzero exit, a diagnostic on stderr, nothing after it runs.
- The feature behaves the same on every way a function can be called: named
  functions, anonymous function values, functions passed as arguments and
  invoked through `value(args)`, closures returned from other functions,
  recursive calls, and functions that capture enclosing variables.
- Error wording is not prescribed.

## Observable example

`fn f(a, b = 10) { return a + b; } print f(1); print f(1, 2);` prints `11` then
`3`.

`fn f(a, b = a + 1, c = a + b) { return [a, b, c]; } print f(1);` prints
`[1, 2, 3]`.

`fn f(a = []) { push(a, 1); return a; } print f(); print f();` prints `[1]`
twice.

`fn f(a, b = 10) { return a + b; } f(1, 2, 3);` and `f();` are arity errors.

## Regression scope

All canonical41 behavior must be preserved: exact arity for functions without
defaults, `return` and fall-through `null`, recursion limits, closures and
shared captured cells, argument evaluation order, and all existing diagnostics.
