# Round 12: Add C-style for loops

Earlier rounds: R1-R11.

Implement `for (init; condition; step) body`, including an empty init/step and scoped `let` init.

Observable examples:
- `let s=0; for(let i=1;i<=3;i=i+1){s=s+i;} print s;` -> `6\n`
- a `let` initializer is unavailable after the loop

Errors and side effects:
- bad separators are parse errors; loop-local names do not leak; body side effects occur in source order

Implement this behavior in the real minicc FILE executable. Preserve all earlier requirements. Do not hard-code example output; the program must read and execute source from the supplied file.
