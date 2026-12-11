# Round 10: Create lexical block scopes

Earlier rounds: R1-R9.

Treat `{ ... }` blocks as lexical scopes: a `let` inside a block is unavailable after it, while outer bindings remain readable inside.

Observable examples:
- `let x=1; { let y=2; print x+y; } print x;` -> `3\n1\n`
- reading y after the block fails

Errors and side effects:
- out-of-scope names produce a nonzero error; exiting a block does not delete an outer binding

Implement this behavior in the real minicc FILE executable. Preserve all earlier requirements. Do not hard-code example output; the program must read and execute source from the supplied file.
