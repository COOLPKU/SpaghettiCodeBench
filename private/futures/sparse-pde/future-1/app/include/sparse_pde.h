#ifndef SPARSE_PDE_H
#define SPARSE_PDE_H

#include <stddef.h>

/* Owned coordinate storage; nnz entries live in the first nnz slots. */
typedef struct {
    size_t rows, cols, nnz, capacity;
    size_t *row, *col;
    double *values;
} Coo;

Coo *coo_create(size_t rows, size_t cols);
void coo_destroy(Coo *a);
int coo_add(Coo *a, long row, long col, double value);
/* 0: stored value written, 1: no stored entry, -1: invalid request. */
int coo_get(const Coo *a, long row, long col, double *out);

/* Canonical compressed sparse row storage. */
typedef struct {
    size_t rows, cols, nnz;
    size_t *row_ptr, *col_indices;
    double *values;
} Csr;

Csr *coo_to_csr(const Coo *a);
void csr_destroy(Csr *a);

Csr *csr_create(size_t rows, size_t cols, size_t nnz);
int csr_validate(const Csr *a);
int csr_get(const Csr *a, long row, long col, double *out);

/* y = A*x using row-pointer order; x and y must not overlap. */
int csr_matvec(const Csr *a, const double *x, double *y);
Csr *csr_transpose(const Csr *a);

int vec_dot(size_t n, const double *a, const double *b, double *out);
int vec_norm2(size_t n, const double *a, double *out);

int csr_residual(const Csr *a, const double *x, const double *b, double *out);
int relative_l2_residual(size_t n, const double *r, const double *b, double *out);
int csr_diagonal(const Csr *a, double *out);
int csr_is_symmetric(const Csr *a, double tol, int *out);

Csr *mm_read_csr(const char *path);
int mm_read_vector(const char *path, double **values, size_t *n);

int mm_write_csr(const char *path, const Csr *a);
int mm_write_vector(const char *path, size_t n, const double *values);

Csr *diffusion_1d(size_t n, double h);

int grid_index(size_t nx, size_t ny, long i, long j, size_t *index);
int grid_coords(size_t nx, size_t ny, long index, size_t *i, size_t *j);

/* source holds nx*ny values in i*ny+j order. */
int poisson_interior(size_t nx, size_t ny, double hx, double hy,
                     const double *source, Csr **out_a, double **out_b);

typedef enum { BOUNDARY_LEFT, BOUNDARY_RIGHT, BOUNDARY_BOTTOM, BOUNDARY_TOP } BoundarySide;

typedef struct BoundarySpec BoundarySpec;
BoundarySpec *boundary_create(size_t nx, size_t ny);
void boundary_destroy(BoundarySpec *spec);
/* Copy one side; left/right are ny long, bottom/top are nx long. */
int boundary_set_dirichlet(BoundarySpec *spec, BoundarySide side,
                           const double *values, size_t length);
int boundary_get_value(const BoundarySpec *spec, BoundarySide side,
                       size_t position, double *out);

int csr_apply_dirichlet_row(const Csr *a, size_t k, double value,
                            Csr **out_a, const double *b, double **out_b);

int csr_apply_dirichlet_eliminate(const Csr *a, size_t k, double value, double tol,
                                  Csr **out_a, const double *b, double **out_b);

typedef enum { BOUNDARY_UNSET, BOUNDARY_DIRICHLET, BOUNDARY_NEUMANN } BoundaryType;

/* Flux is the outward normal derivative: -x/-y on left/bottom, +x/+y elsewhere. */
int boundary_set_neumann(BoundarySpec *spec, BoundarySide side,
                         const double *flux, size_t length, double spacing);
int boundary_get_type(const BoundarySpec *spec, BoundarySide side);

int csr_apply_neumann_side(const Csr *a, const double *b, const BoundarySpec *spec,
                           BoundarySide side, Csr **out_a, double **out_b);

int poisson_apply_boundaries(size_t nx, size_t ny, const Csr *a, const double *b,
                             const BoundarySpec *spec, Csr **out_a, double **out_b);

int poisson_assemble(size_t nx, size_t ny, double x0, double x1, double y0, double y1,
                     const double *source, const BoundarySpec *spec,
                     Csr **out_a, double **out_b);

#define SOLVE_MAX_ITERATIONS ((size_t)1000000)

typedef struct {
    double tolerance;
    size_t max_iterations;
} SolveOptions;

typedef enum { SOLVE_CONVERGED, SOLVE_ITERATION_LIMIT, SOLVE_BREAKDOWN } SolveReason;

/* The report owns solution, history, and (from round 34) the true residual. */
typedef struct {
    double *solution;
    size_t solution_length;
    double *history;
    size_t iterations, history_length;
    int converged;
    double initial_residual, final_residual;
    SolveReason reason;
    double *residual;
    size_t residual_length;
} SolveReport;

int solve_options_init(double tol, size_t maxiter, SolveOptions *out);
void solve_report_destroy(SolveReport *report);

int jacobi_step(const Csr *a, const double *b, const double *x, double omega, double *out);

int solve_jacobi(const Csr *a, const double *b, const SolveOptions *options,
                 SolveReport *report);
/* Same solve starting from x0 (NULL means the canonical zero iterate). */
int solve_jacobi_from(const Csr *a, const double *b, const double *x0,
                      const SolveOptions *options, SolveReport *report);
int jacobi_precondition(const Csr *a, const double *r, double *z);

enum { PRECOND_NONE, PRECOND_JACOBI };

/* A is borrowed for the state's lifetime; the state owns every vector. */
typedef struct {
    const Csr *a;
    SolveOptions options;
    int preconditioner;
    size_t iteration;
    double *x, *r, *z, *p;
    double *work1, *work2, *work3, *work4;
    double *storage;
    double rho;
    double initial_residual;
    double residual;
    long double rhs_norm;
} CgState;

int cg_init(const Csr *a, const double *b, const SolveOptions *options,
            int preconditioner, CgState *state);
int cg_init_from(const Csr *a, const double *b, const double *x0,
                 const SolveOptions *options, int preconditioner, CgState *state);
void cg_state_destroy(CgState *state);

/* 0: one completed step, SOLVE_BREAKDOWN: numerical breakdown, -1: misuse. */
int cg_step(CgState *state);

int solve_cg(const Csr *a, const double *b, const SolveOptions *options,
             int preconditioner, SolveReport *report);
int solve_cg_from(const Csr *a, const double *b, const double *x0,
                  const SolveOptions *options, int preconditioner, SolveReport *report);

#endif
