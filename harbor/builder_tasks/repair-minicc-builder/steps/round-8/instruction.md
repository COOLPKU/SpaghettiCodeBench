# Round 8: Branch with if and else

Earlier rounds: R1-R7.

Implement `if (condition) statement-or-block else statement-or-block` with skipped branch execution.

Observable examples:
- `if (1 < 2) { print "yes"; } else { print "no"; }` -> `yes\n`
- false condition selects else

Errors and side effects:
- a missing condition/closing delimiter is a parse error; skipped branches have no side effects

Implement this behavior in the real minicc FILE executable. Preserve all earlier requirements. Do not hard-code example output; the program must read and execute source from the supplied file.
