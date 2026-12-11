#include "internal.h"

struct BoundarySpec {
    size_t nx, ny;
    size_t length[4];
    double *values[4];
    unsigned char type[4];
    double spacing[4];
};

static int valid_side(BoundarySide side)
{
    return side >= BOUNDARY_LEFT && side <= BOUNDARY_TOP;
}

static size_t side_length(const BoundarySpec *spec, BoundarySide side)
{
    return side <= BOUNDARY_RIGHT ? spec->ny : spec->nx;
}

size_t boundary_nx(const BoundarySpec *spec)
{
    return spec ? spec->nx : 0;
}

size_t boundary_ny(const BoundarySpec *spec)
{
    return spec ? spec->ny : 0;
}

BoundarySpec *boundary_create(size_t nx, size_t ny)
{
    size_t n;
    if (!nx || !ny || nx > SIZE_MAX / ny) return NULL;
    n = nx * ny;
    if (n > LONG_MAX || n > SIZE_MAX / sizeof(double)) return NULL;
    BoundarySpec *spec = calloc(1, sizeof(*spec));
    if (spec) {
        spec->nx = nx;
        spec->ny = ny;
    }
    return spec;
}

void boundary_destroy(BoundarySpec *spec)
{
    if (!spec) return;
    for (int s = 0; s < 4; ++s) free(spec->values[s]);
    free(spec);
}

static int assign_side(BoundarySpec *spec, BoundarySide side, const double *data,
                       size_t length, BoundaryType type, double spacing)
{
    if (!spec || !valid_side(side) || !data || spec->type[side] != BOUNDARY_UNSET ||
        length != side_length(spec, side) || !finite_vector(length, data))
        return -1;
    if (type == BOUNDARY_NEUMANN && (!isfinite(spacing) || spacing <= 0)) return -1;
    double *copy = malloc(length * sizeof(*copy));
    if (!copy) return -1;
    memcpy(copy, data, length * sizeof(*copy));
    spec->values[side] = copy;
    spec->length[side] = length;
    spec->type[side] = (unsigned char)type;
    spec->spacing[side] = spacing;
    return 0;
}

int boundary_set_dirichlet(BoundarySpec *spec, BoundarySide side,
                           const double *values, size_t length)
{
    return assign_side(spec, side, values, length, BOUNDARY_DIRICHLET, 0);
}

int boundary_set_neumann(BoundarySpec *spec, BoundarySide side,
                         const double *flux, size_t length, double spacing)
{
    return assign_side(spec, side, flux, length, BOUNDARY_NEUMANN, spacing);
}

int boundary_get_value(const BoundarySpec *spec, BoundarySide side,
                       size_t position, double *out)
{
    if (!spec || !valid_side(side) || !out || !spec->values[side] ||
        position >= side_length(spec, side))
        return -1;
    *out = spec->values[side][position];
    return 0;
}

double boundary_spacing(const BoundarySpec *spec, BoundarySide side)
{
    return spec && valid_side(side) ? spec->spacing[side] : 0;
}

int boundary_get_type(const BoundarySpec *spec, BoundarySide side)
{
    return spec && valid_side(side) ? (int)spec->type[side] : -1;
}
