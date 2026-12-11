# Round 16: Assign array elements

Earlier rounds: R1-R15.

Support `array[index] = expression;` with in-place replacement of an existing element.

Observable examples:
- `let a=[1,2,3]; a[1]=9; print a;` -> `[1, 9, 3]\n`

Errors and side effects:
- only an assignable array index is valid; non-integer/out-of-range indices fail without resizing or partial mutation

Implement this behavior in the real minicc FILE executable. Preserve all earlier requirements. Do not hard-code example output; the program must read and execute source from the supplied file.
