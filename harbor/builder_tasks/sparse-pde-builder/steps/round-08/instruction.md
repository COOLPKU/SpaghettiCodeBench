# Round 8 — CSR transpose

Add `Csr *csr_transpose(const Csr *)`. Produce a separately owned canonical CSR with dimensions cols×rows, sorted columns in every new row, and equivalent entries without dense materialization. Null, malformed, or allocation failure returns null. The input remains unchanged and may be destroyed independently. Empty rows and zero-column matrices are valid edge cases.