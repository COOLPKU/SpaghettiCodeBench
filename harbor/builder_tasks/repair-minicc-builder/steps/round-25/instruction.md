# Round 25: Pass function values

Earlier rounds: R1-R24.

Allow named functions and closures as arguments and invoke a function-valued expression with `value(args)`.

Observable examples:
- `fn apply(f,x){return f(x);} print apply(fn(n){return n+1;},4);` -> `5\n`

Errors and side effects:
- calling an integer/string/map/array as a function is a stable nonzero type error; argument evaluation remains left-to-right

Implement this behavior in the real minicc FILE executable. Preserve all earlier requirements. Do not hard-code example output; the program must read and execute source from the supplied file.
