# Round 32: Slice arrays by copy

Earlier rounds: R1-R31.

Provide `array.slice(start,end)` with clamped half-open integer bounds, returning a new array.

Observable examples:
- `let a=[1,2,3]; let b=a.slice(1,3); b[0]=9; print a; print b;` -> `[1, 2, 3]\n[9, 3]\n`

Errors and side effects:
- non-integer bounds/wrong arity are errors; source array and element values are not changed by slicing

Implement this behavior in the real minicc FILE executable. Preserve all earlier requirements. Do not hard-code example output; the program must read and execute source from the supplied file.
