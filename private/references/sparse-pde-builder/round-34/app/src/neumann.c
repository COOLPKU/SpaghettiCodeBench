#include "internal.h"

static int touches_side(const BoundarySpec *spec, BoundarySide side, size_t i, size_t j)
{
    switch (side) {
    case BOUNDARY_LEFT:   return i == 0;
    case BOUNDARY_RIGHT:  return i + 1 == boundary_nx(spec);
    case BOUNDARY_BOTTOM: return j == 0;
    case BOUNDARY_TOP:    return j + 1 == boundary_ny(spec);
    }
    return 0;
}

/* Earliest configured side owns a node that touches several sides. */
static int side_owner(const BoundarySpec *spec, size_t row)
{
    size_t i = row / boundary_ny(spec), j = row % boundary_ny(spec);
    for (int s = 0; s < 4; ++s)
        if (boundary_get_type(spec, (BoundarySide)s) != BOUNDARY_UNSET &&
            touches_side(spec, (BoundarySide)s, i, j))
            return s;
    return -1;
}

static int has_inward_node(const BoundarySpec *spec, BoundarySide side)
{
    return (side <= BOUNDARY_RIGHT ? boundary_nx(spec) : boundary_ny(spec)) >= 2;
}

static size_t inward_node(const BoundarySpec *spec, BoundarySide side, size_t row)
{
    switch (side) {
    case BOUNDARY_LEFT:   return row + boundary_ny(spec);
    case BOUNDARY_RIGHT:  return row - boundary_ny(spec);
    case BOUNDARY_BOTTOM: return row + 1;
    case BOUNDARY_TOP:    return row - 1;
    }
    return row;
}

static double side_value(const BoundarySpec *spec, BoundarySide side, size_t row)
{
    size_t position = side <= BOUNDARY_RIGHT ? row % boundary_ny(spec)
                                             : row / boundary_ny(spec);
    double value = 0;
    boundary_get_value(spec, side, position, &value);
    return value;
}

static void neumann_row(Csr *t, size_t *dst, size_t row, size_t inward)
{
    if (inward < row) {
        t->col_indices[*dst] = inward;
        t->values[(*dst)++] = -1;
    }
    t->col_indices[*dst] = row;
    t->values[(*dst)++] = 1;
    if (inward > row) {
        t->col_indices[*dst] = inward;
        t->values[(*dst)++] = -1;
    }
}

int csr_apply_neumann_side(const Csr *a, const double *b, const BoundarySpec *spec,
                           BoundarySide side, Csr **out_a, double **out_b)
{
    if (!a || !spec || !out_a || !out_b || side < BOUNDARY_LEFT || side > BOUNDARY_TOP ||
        boundary_get_type(spec, side) != BOUNDARY_NEUMANN || !has_inward_node(spec, side) ||
        csr_validate(a) || a->rows != a->cols ||
        a->rows != boundary_nx(spec) * boundary_ny(spec) || !finite_vector(a->rows, b))
        return -1;
    size_t nnz = 0;
    for (size_t row = 0; row < a->rows; ++row) {
        size_t width = side_owner(spec, row) == (int)side
                     ? 2 : a->row_ptr[row + 1] - a->row_ptr[row];
        if (nnz > SIZE_MAX - width) return -1;
        nnz += width;
    }
    Csr *t = csr_create(a->rows, a->cols, nnz);
    if (!t) return -1;
    double *rhs = malloc(a->rows * sizeof(*rhs));
    if (!rhs) {
        csr_destroy(t);
        return -1;
    }
    size_t dst = 0;
    for (size_t row = 0; row < a->rows; ++row) {
        if (side_owner(spec, row) == (int)side) {
            neumann_row(t, &dst, row, inward_node(spec, side, row));
            rhs[row] = side_value(spec, side, row) * boundary_spacing(spec, side);
        } else {
            for (size_t p = a->row_ptr[row]; p < a->row_ptr[row + 1]; ++p) {
                t->col_indices[dst] = a->col_indices[p];
                t->values[dst++] = a->values[p];
            }
            rhs[row] = b[row];
        }
        if (!isfinite(rhs[row])) {
            free(rhs);
            csr_destroy(t);
            return -1;
        }
        t->row_ptr[row + 1] = dst;
    }
    *out_a = t;
    *out_b = rhs;
    return 0;
}

int poisson_apply_boundaries(size_t nx, size_t ny, const Csr *a, const double *b,
                             const BoundarySpec *spec, Csr **out_a, double **out_b)
{
    if (!spec || !out_a || !out_b || boundary_nx(spec) != nx || boundary_ny(spec) != ny ||
        csr_validate(a) || a->rows != a->cols || a->rows != nx * ny ||
        !finite_vector(a->rows, b))
        return -1;

    int has_dirichlet = 0;
    for (int s = 0; s < 4; ++s) {
        int type = boundary_get_type(spec, (BoundarySide)s);
        if (type == BOUNDARY_DIRICHLET) has_dirichlet = 1;
        else if (type == BOUNDARY_NEUMANN && !has_inward_node(spec, (BoundarySide)s))
            return -1;
    }
    int symmetric;
    if (has_dirichlet && (csr_is_symmetric(a, 1e-12, &symmetric) || !symmetric)) return -1;

    /* Corner ownership is decided once so every row is transformed exactly once. */
    signed char *owner = malloc(a->rows);
    if (!owner) return -1;
    for (size_t row = 0; row < a->rows; ++row)
        owner[row] = (signed char)side_owner(spec, row);

    Csr *t = NULL;
    double *rhs = NULL;
    size_t nnz = 0;
    for (size_t row = 0; row < a->rows; ++row) {
        int s = owner[row];
        size_t width = 0;
        if (s >= 0) {
            width = boundary_get_type(spec, (BoundarySide)s) == BOUNDARY_DIRICHLET ? 1 : 2;
        } else {
            for (size_t p = a->row_ptr[row]; p < a->row_ptr[row + 1]; ++p) {
                int c = owner[a->col_indices[p]];
                if ((c < 0 || boundary_get_type(spec, (BoundarySide)c) != BOUNDARY_DIRICHLET) &&
                    (!has_dirichlet || a->values[p] != 0))
                    ++width;
            }
        }
        if (nnz > SIZE_MAX - width) goto fail;
        nnz += width;
    }
    t = csr_create(a->rows, a->cols, nnz);
    rhs = malloc(a->rows * sizeof(*rhs));
    if (!t || !rhs) goto fail;

    size_t dst = 0;
    for (size_t row = 0; row < a->rows; ++row) {
        int s = owner[row];
        if (s >= 0) {
            rhs[row] = side_value(spec, (BoundarySide)s, row);
            if (boundary_get_type(spec, (BoundarySide)s) == BOUNDARY_DIRICHLET) {
                t->col_indices[dst] = row;
                t->values[dst++] = 1;
            } else {
                neumann_row(t, &dst, row, inward_node(spec, (BoundarySide)s, row));
                rhs[row] *= boundary_spacing(spec, (BoundarySide)s);
            }
        } else {
            rhs[row] = b[row];
            for (size_t p = a->row_ptr[row]; p < a->row_ptr[row + 1]; ++p) {
                size_t col = a->col_indices[p];
                int c = owner[col];
                if ((c < 0 || boundary_get_type(spec, (BoundarySide)c) != BOUNDARY_DIRICHLET) &&
                    (!has_dirichlet || a->values[p] != 0)) {
                    t->col_indices[dst] = col;
                    t->values[dst++] = a->values[p];
                }
            }
            /* Sequential single constraints subtract in side order left/right/bottom/top. */
            for (int side = 0; side < 4; ++side) {
                if (boundary_get_type(spec, (BoundarySide)side) != BOUNDARY_DIRICHLET) continue;
                for (size_t p = a->row_ptr[row]; p < a->row_ptr[row + 1]; ++p) {
                    size_t col = a->col_indices[p];
                    if (owner[col] == side)
                        rhs[row] -= a->values[p] * side_value(spec, (BoundarySide)side, col);
                }
            }
        }
        if (!isfinite(rhs[row])) goto fail;
        t->row_ptr[row + 1] = dst;
    }
    free(owner);
    *out_a = t;
    *out_b = rhs;
    return 0;
fail:
    free(owner);
    free(rhs);
    csr_destroy(t);
    return -1;
}
