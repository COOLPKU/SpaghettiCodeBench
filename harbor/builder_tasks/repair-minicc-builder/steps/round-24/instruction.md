# Round 24: Create closures that capture

Earlier rounds: R1-R23.

Support anonymous `fn(params){...}` values that capture a visible enclosing binding and can be called later.

Observable examples:
- `let n=5; let add=fn(x){return x+n;}; print add(3);` -> `8\n`

Errors and side effects:
- calling a closure uses its captured value; missing capture is a nonzero name error, not a host global lookup

Implement this behavior in the real minicc FILE executable. Preserve all earlier requirements. Do not hard-code example output; the program must read and execute source from the supplied file.
