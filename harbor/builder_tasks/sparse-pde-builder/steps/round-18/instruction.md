# Round 18 — rectangular grid indexing

Add `int grid_index(size_t nx,size_t ny,long i,long j,size_t *index)` and `int grid_coords(size_t nx,size_t ny,long index,size_t *i,size_t *j)`. Use row-major `i*ny+j`, require positive dimensions and products fitting size_t, and reject negative/out-of-range coordinates and inverse indices without wrapping or partial writes. Corner round trips must be exact.