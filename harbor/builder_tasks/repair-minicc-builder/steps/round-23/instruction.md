# Round 23: Preserve nested call frames

Earlier rounds: R1-R22.

Evaluate nested named-function calls and argument expressions without corrupting caller locals or return values.

Observable examples:
- `fn add(a,b){return a+b;} fn sq(x){return x*x;} print add(sq(2),sq(3));` -> `13\n`

Errors and side effects:
- each call has independent parameters/temporaries; an arity error is nonzero and does not print a misleading result

Implement this behavior in the real minicc FILE executable. Preserve all earlier requirements. Do not hard-code example output; the program must read and execute source from the supplied file.
