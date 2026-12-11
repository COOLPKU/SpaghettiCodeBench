# Round 15: Construct and index arrays

Earlier rounds: R1-R14.

Support `[expr, ...]` array literals, integer zero-based indexing, and printing arrays in deterministic bracket form.

Observable examples:
- `let a=[2,4,6]; print a[1]; print a;` -> `4\n[2, 4, 6]\n`
- empty array prints `[]`

Errors and side effects:
- non-integer or out-of-range index is a nonzero error; indexing does not mutate the array

Implement this behavior in the real minicc FILE executable. Preserve all earlier requirements. Do not hard-code example output; the program must read and execute source from the supplied file.
