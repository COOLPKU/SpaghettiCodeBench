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
