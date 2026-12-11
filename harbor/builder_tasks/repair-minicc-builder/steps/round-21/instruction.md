# Round 21: Declare and call named functions

Earlier rounds: R1-R20.

Support `fn name(params) { body }`, positional arguments, and a standalone call of a named function. The body may use already-supported statements such as `print`; return values and call expressions used as values are introduced later.

Observable examples:
- `fn show(x){print x;} show(7);` -> `7\n`
- calling `show` twice prints each argument in order

Errors and side effects:
- wrong arity or calling a non-function is a nonzero error; parameters are local to the call; a standalone call does not fabricate a value

Implement this behavior in the real minicc FILE executable. Preserve all earlier requirements. Do not hard-code example output; the program must read and execute source from the supplied file.
