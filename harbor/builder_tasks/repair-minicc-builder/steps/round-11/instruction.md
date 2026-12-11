# Round 11: Assign existing bindings

Earlier rounds: R1-R10.

Support `name = expression;` for an already visible binding and make subsequent reads observe the new value.

Observable examples:
- `let n=1; n=4; print n;` -> `4\n`
- assignment expression RHS is evaluated before store

Errors and side effects:
- assigning an unknown name is a nonzero error; assignment has no implicit declaration

Implement this behavior in the real minicc FILE executable. Preserve all earlier requirements. Do not hard-code example output; the program must read and execute source from the supplied file.
