# Round 13: Break out of the innermost loop

Earlier rounds: R1-R12.

Implement `break;` inside while/for to jump to that loop's end.

Observable examples:
- A loop breaking at i=3 prints/retains only iterations before the break.

Errors and side effects:
- break outside a loop is a compile error; no later body or step runs after break

Implement this behavior in the real minicc FILE executable. Preserve all earlier requirements. Do not hard-code example output; the program must read and execute source from the supplied file.
