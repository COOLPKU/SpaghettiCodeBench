# Round 22: Return values from named functions

Earlier rounds: R1-R21.

Support `return expression;` in a named function and use the returned value in an enclosing expression. Also define `return;` and fall-through as returning `null`.

Observable examples:
- `fn add(a,b){return a+b;} print add(3,4);` -> `7\n`
- `fn f(){return;} print f(); fn g(){} print g();` -> `null\nnull\n`

Errors and side effects:
- return transfers control immediately; return at top level is a compile error; statements after return in that invocation do not execute; wrong arity remains a nonzero error

Implement this behavior in the real minicc FILE executable. Preserve all earlier requirements. Do not hard-code example output; the program must read and execute source from the supplied file.
