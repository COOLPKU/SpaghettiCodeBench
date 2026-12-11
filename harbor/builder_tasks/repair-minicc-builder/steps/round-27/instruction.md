# Round 27: Use compound assignments

Earlier rounds: R1-R26.

Support `+= -= *= /= %=` on integer variables, with `+=` also concatenating two strings.

Observable examples:
- `let n=10; n+=5; n*=2; print n;` -> `30\n`
- `let s="a"; s+="b"; print s;` -> `ab\n`

Errors and side effects:
- non-add compound assignment on strings and invalid operand types are nonzero errors; division/modulo by zero remains an error

Implement this behavior in the real minicc FILE executable. Preserve all earlier requirements. Do not hard-code example output; the program must read and execute source from the supplied file.
