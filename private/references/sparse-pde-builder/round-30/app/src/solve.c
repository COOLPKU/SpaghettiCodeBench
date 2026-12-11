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

static int valid_problem(const Csr *a, const double *b, const SolveOptions *opt)
{
    return opt && valid_options(opt->tolerance, opt->max_iterations) &&
           !csr_validate(a) && a->rows == a->cols && finite_vector(a->rows, b);
}

static int relative_norm(size_t n, const double *r, long double denominator, double *out)
{
    long double value = vector_norm(n, r) / denominator;
    if (!isfinite(value) || value > DBL_MAX) return -1;
    *out = (double)value;
    return 0;
}

static int start_report(size_t n, double initial, const SolveOptions *opt, SolveReport *out)
{
    SolveReport report = {0};
    report.solution = calloc(n ? n : 1, sizeof(*report.solution));
    report.history = malloc((opt->max_iterations + 1) * sizeof(*report.history));
    if (!report.solution || !report.history) {
        solve_report_destroy(&report);
        return -1;
    }
    report.solution_length = n;
    report.initial_residual = initial;
    report.final_residual = initial;
    report.history[0] = initial;
    report.history_length = 1;
    report.converged = initial <= opt->tolerance;
    report.reason = report.converged ? SOLVE_CONVERGED : SOLVE_ITERATION_LIMIT;
    *out = report;
    return 0;
}

/* Private work vector, so a rejected trial never becomes the public solution. */
static int trial_residual(const Csr *a, const double *b, const double *x, double *r)
{
    for (size_t i = 0; i < a->rows; ++i) {
        r[i] = b[i] - row_product(a, i, x);
        if (!isfinite(r[i])) return -1;
    }
    return 0;
}

static void record_update(SolveReport *report, double value, double tolerance)
{
    ++report->iterations;
    report->history[report->history_length++] = value;
    report->final_residual = value;
    if (value <= tolerance) {
        report->converged = 1;
        report->reason = SOLVE_CONVERGED;
    }
}

int solve_jacobi(const Csr *a, const double *b, const SolveOptions *opt, SolveReport *out)
{
    if (!out || !valid_problem(a, b, opt) || !valid_diagonal(a, 0)) return -1;
    size_t n = a->rows;
    long double norm = vector_norm(n, b);
    if (!isfinite(norm)) return -1;
    long double denominator = fmaxl(norm, 1);
    SolveReport report;
    if (start_report(n, (double)(norm / denominator), opt, &report)) return -1;
    if (!report.converged && opt->max_iterations) {
        double *diag = malloc((n ? n : 1) * sizeof(*diag));
        double *r = malloc((n ? n : 1) * sizeof(*r));
        double *next = malloc((n ? n : 1) * sizeof(*next));
        if (!diag || !r || !next) {
            free(diag);
            free(r);
            free(next);
            solve_report_destroy(&report);
            return -1;
        }
        for (size_t i = 0; i < n; ++i) {
            diag[i] = row_value(a, i, i);
            r[i] = b[i];
        }
        while (!report.converged && report.iterations < opt->max_iterations) {
            for (size_t i = 0; i < n; ++i)
                next[i] = report.solution[i] + r[i] / diag[i];
            double value;
            if (!finite_vector(n, next) || trial_residual(a, b, next, r) ||
                relative_norm(n, r, denominator, &value)) {
                report.reason = SOLVE_BREAKDOWN;
                break;
            }
            double *previous = report.solution;
            report.solution = next;
            next = previous;
            record_update(&report, value, opt->tolerance);
        }
        free(diag);
        free(r);
        free(next);
    }
    *out = report;
    return 0;
}

int jacobi_precondition(const Csr *a, const double *r, double *z)
{
    if (csr_validate(a) || a->rows != a->cols || !finite_vector(a->rows, r) ||
        (a->rows && !z))
        return -1;
    for (size_t i = 0; i < a->rows; ++i) {
        double d = row_value(a, i, i);
        if (d == 0 || !isfinite(r[i] / d)) return -1;
    }
    for (size_t i = 0; i < a->rows; ++i) z[i] = r[i] / row_value(a, i, i);
    return 0;
}
