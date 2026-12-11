# Round 18: Append array values

Earlier rounds: R1-R17.

Provide `push(array, value)` that appends in place and returns the new integer length.

Observable examples:
- `let a=[]; print push(a,10); print push(a,20); print a;` -> `1\n2\n[10, 20]\n`

Errors and side effects:
- push on a non-array is a nonzero type error; append is atomic with respect to the returned length

Implement this behavior in the real minicc FILE executable. Preserve all earlier requirements. Do not hard-code example output; the program must read and execute source from the supplied file.
