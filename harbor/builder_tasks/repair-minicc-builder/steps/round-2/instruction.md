# Round 2: Bind and load integer variables

Earlier rounds: R1 executable and integer print.

Support identifiers, `let name = expression;`, and loading a previously bound name in expressions.

Observable examples:
- `let answer = 6; print answer;` -> `6\n`
- `let a=4; let b=9; print a; print b;` -> `4\n9\n`; two bindings keep independent values without requiring arithmetic

Errors and side effects:
- using an unknown name reports a nonzero runtime/compile error and emits no fabricated value; bindings do not alter the host environment

Implement this behavior in the real minicc FILE executable. Preserve all earlier requirements. Do not hard-code example output; the program must read and execute source from the supplied file.
