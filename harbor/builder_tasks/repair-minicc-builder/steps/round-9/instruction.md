# Round 9: Loop with while

Earlier rounds: R1-R8.

Implement `while (condition) body`, checking the condition before every iteration. At this stage the loop contract covers condition evaluation and zero-iteration behavior without depending on assignment.

Observable examples:
- `while (false) { print 1; } print 9;` -> `9\n`

Errors and side effects:
- a false initial condition executes zero body iterations; malformed loop syntax is a parse error; skipped body expressions have no side effects

Implement this behavior in the real minicc FILE executable. Preserve all earlier requirements. Do not hard-code example output; the program must read and execute source from the supplied file.
