#include "internal.h"

static int valid_options(double tol, size_t maxiter)
{
    return isfinite(tol) && tol > 0 && maxiter <= SOLVE_MAX_ITERATIONS;
}

int solve_options_init(double tol, size_t maxiter, SolveOptions *out)
{
    if (!out || !valid_options(tol, maxiter)) return -1;
    *out = (SolveOptions){tol, maxiter};
    return 0;
}

void solve_report_destroy(SolveReport *report)
{
    if (!report) return;
    free(report->solution);
    free(report->history);
    *report = (SolveReport){0};
}

static int valid_diagonal(const Csr *a, int positive)
{
    for (size_t i = 0; i < a->rows; ++i) {
        double d = row_value(a, i, i);
        if (d == 0 || (positive && d < 0)) return 0;
    }
    return 1;
}

int jacobi_step(const Csr *a, const double *b, const double *x, double omega, double *out)
{
    if (csr_validate(a) || a->rows != a->cols || !finite_vector(a->rows, b) ||
        !finite_vector(a->rows, x) || (a->rows && !out) || !isfinite(omega) ||
        omega <= 0 || omega >= 2 || !valid_diagonal(a, 0))
        return -1;
    if (!a->rows) return 0;
    double *next = malloc(a->rows * sizeof(*next));
    if (!next) return -1;
    for (size_t i = 0; i < a->rows; ++i) {
        double residual = b[i] - row_product(a, i, x);
        next[i] = x[i] + (omega * residual) / row_value(a, i, i);
        if (!isfinite(next[i])) {
            free(next);
            return -1;
        }
    }
    memcpy(out, next, a->rows * sizeof(*next));
    free(next);
    return 0;
}
