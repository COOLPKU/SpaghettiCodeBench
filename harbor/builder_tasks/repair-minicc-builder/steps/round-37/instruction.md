# Round 37: Keep captured cells mutable

Earlier rounds: R1-R36.

Assignments to a captured outer variable update the shared cell seen by later closure calls.

Observable examples:
- `let n=0; let bump=fn(){n=n+1; return n;}; print bump(); print bump();` -> `1\n2\n`

Errors and side effects:
- each closure factory instance has independent captured cells; no host-global state persists between programs

Implement this behavior in the real minicc FILE executable. Preserve all earlier requirements. Do not hard-code example output; the program must read and execute source from the supplied file.
