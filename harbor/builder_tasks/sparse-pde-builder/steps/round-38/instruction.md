# Round 38 — optional solution output

Add `--output path` to both commands. After a valid solver invocation, write the returned solution with `mm_write_vector` in Matrix Market array-real-general format, including the best nonconverged estimate. A write/open failure is a nonzero command error and must not claim completed output; existing inputs and default solver semantics remain unchanged.