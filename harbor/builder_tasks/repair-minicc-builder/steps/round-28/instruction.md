# Round 28: Iterate arrays with for-of

Earlier rounds: R1-R27.

Implement `for (name of array) body`, binding each element in a loop-local name in order.

Observable examples:
- `let a=[1,2,3]; let s=0; for(x of a){s+=x;} print s;` -> `6\n`

Errors and side effects:
- non-array iteration is a nonzero error; binding is scoped to the loop; array order is preserved

Implement this behavior in the real minicc FILE executable. Preserve all earlier requirements. Do not hard-code example output; the program must read and execute source from the supplied file.
