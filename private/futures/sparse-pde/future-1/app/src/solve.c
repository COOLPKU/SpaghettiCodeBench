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
    free(report->residual);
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
static int finish_report(const Csr *a, const double *b, const SolveOptions *opt,
                         SolveReport *report)
{
    size_t n = a->rows;
    report->residual = malloc((n ? n : 1) * sizeof(*report->residual));
    if (!report->residual || csr_residual(a, report->solution, b, report->residual) ||
        relative_l2_residual(n, report->residual, b, &report->final_residual))
        return -1;
    report->residual_length = n;
    report->history[report->history_length - 1] = report->final_residual;
    report->converged = report->reason != SOLVE_BREAKDOWN &&
                        report->final_residual <= opt->tolerance;
    if (report->converged) report->reason = SOLVE_CONVERGED;
    return 0;
}


int solve_jacobi(const Csr *a, const double *b, const SolveOptions *opt, SolveReport *out)
{
    return solve_jacobi_from(a, b, NULL, opt, out);
}

int solve_jacobi_from(const Csr *a, const double *b, const double *x0,
                      const SolveOptions *opt, SolveReport *out)
{
    if (!out || !valid_problem(a, b, opt) || !valid_diagonal(a, 0) ||
        (x0 && !finite_vector(a->rows, x0)))
        return -1;
    size_t n = a->rows;
    long double norm = vector_norm(n, b);
    if (!isfinite(norm)) return -1;
    long double denominator = fmaxl(norm, 1);
    double initial = (double)(norm / denominator);
    double *start = NULL;
    if (x0) {
        start = malloc((n ? n : 1) * sizeof(*start));
        if (!start || trial_residual(a, b, x0, start) ||
            relative_norm(n, start, denominator, &initial)) {
            free(start);
            return -1;
        }
    }
    SolveReport report;
    if (start_report(n, initial, opt, &report)) {
        free(start);
        return -1;
    }
    if (x0 && n) memcpy(report.solution, x0, n * sizeof(*x0));
    if (!report.converged && opt->max_iterations) {
        double *diag = malloc((n ? n : 1) * sizeof(*diag));
        double *r = malloc((n ? n : 1) * sizeof(*r));
        double *next = malloc((n ? n : 1) * sizeof(*next));
        if (!diag || !r || !next) {
            free(diag);
            free(r);
            free(next);
            free(start);
            solve_report_destroy(&report);
            return -1;
        }
        for (size_t i = 0; i < n; ++i) {
            diag[i] = row_value(a, i, i);
            r[i] = start ? start[i] : b[i];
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
    free(start);
    if (finish_report(a, b, opt, &report)) {
        solve_report_destroy(&report);
        return -1;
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

static long double inner_product(size_t n, const double *a, const double *b)
{
    long double sum = 0;
    for (size_t i = 0; i < n; ++i) sum += (long double)a[i] * b[i];
    return sum;
}

void cg_state_destroy(CgState *state)
{
    if (!state) return;
    free(state->storage);
    *state = (CgState){0};
}

int cg_init(const Csr *a, const double *b, const SolveOptions *opt,
            int preconditioner, CgState *out)
{
    return cg_init_from(a, b, NULL, opt, preconditioner, out);
}

int cg_init_from(const Csr *a, const double *b, const double *x0,
                 const SolveOptions *opt, int preconditioner, CgState *out)
{
    int symmetric;
    if (!out || !valid_problem(a, b, opt) ||
        (preconditioner != PRECOND_NONE && preconditioner != PRECOND_JACOBI) ||
        csr_is_symmetric(a, 1e-12, &symmetric) || !symmetric ||
        (x0 && !finite_vector(a->rows, x0)))
        return -1;
    if (preconditioner == PRECOND_JACOBI && !valid_diagonal(a, 1)) return -1;
    size_t n = a->rows;
    if (n > SIZE_MAX / sizeof(double) / 8) return -1;
    long double norm = vector_norm(n, b);
    if (!isfinite(norm)) return -1;
    CgState s = {0};
    s.storage = malloc((n ? 8 * n : 1) * sizeof(*s.storage));
    if (!s.storage) return -1;
    s.a = a;
    s.options = *opt;
    s.preconditioner = preconditioner;
    s.x = s.storage;
    s.r = s.x + n;
    s.z = s.r + n;
    s.p = s.z + n;
    s.work1 = s.p + n;
    s.work2 = s.work1 + n;
    s.work3 = s.work2 + n;
    s.work4 = s.work3 + n;
    s.rhs_norm = fmaxl(norm, 1);
    s.initial_residual = s.residual = (double)(norm / s.rhs_norm);
    for (size_t i = 0; i < n; ++i) {
        double residual = x0 ? b[i] - row_product(a, i, x0) : b[i];
        double scaled = preconditioner == PRECOND_JACOBI ? residual / row_value(a, i, i)
                                                          : residual;
        if (!isfinite(scaled)) {
            cg_state_destroy(&s);
            return -1;
        }
        s.x[i] = x0 ? x0[i] : 0;
        s.r[i] = residual;
        s.z[i] = scaled;
        s.p[i] = scaled;
    }
    if (x0 && relative_norm(n, s.r, s.rhs_norm, &s.residual)) {
        cg_state_destroy(&s);
        return -1;
    }
    if (x0) s.initial_residual = s.residual;
    s.rho = (double)inner_product(n, s.r, s.z);
    if (!isfinite(s.rho)) {
        cg_state_destroy(&s);
        return -1;
    }
    *out = s;
    return 0;
}

static int cg_advance(CgState *s)
{
    if (!s || !s->storage || !s->a) return -1;
    const Csr *a = s->a;
    size_t n = a->rows;
    if (s->iteration >= s->options.max_iterations ||
        s->residual <= s->options.tolerance)
        return -1;
    if (!isfinite(s->rho) || s->rho <= 0) return SOLVE_BREAKDOWN;
    for (size_t i = 0; i < n; ++i) {
        s->work1[i] = row_product(a, i, s->p);
        if (!isfinite(s->work1[i])) return SOLVE_BREAKDOWN;
    }
    long double pap = inner_product(n, s->p, s->work1);
    if (!isfinite(pap) || pap <= 0) return SOLVE_BREAKDOWN;
    long double alpha_wide = s->rho / pap;
    if (!isfinite(alpha_wide) || alpha_wide <= 0 || alpha_wide > DBL_MAX)
        return SOLVE_BREAKDOWN;
    double alpha = (double)alpha_wide;
    for (size_t i = 0; i < n; ++i) {
        s->work2[i] = s->x[i] + alpha * s->p[i];
        s->work3[i] = s->r[i] - alpha * s->work1[i];
        if (!isfinite(s->work2[i]) || !isfinite(s->work3[i])) return SOLVE_BREAKDOWN;
    }
    double residual;
    if (relative_norm(n, s->work3, s->rhs_norm, &residual)) return SOLVE_BREAKDOWN;
    for (size_t i = 0; i < n; ++i) {
        s->work1[i] = s->preconditioner == PRECOND_JACOBI
                    ? s->work3[i] / row_value(a, i, i) : s->work3[i];
        if (!isfinite(s->work1[i])) return SOLVE_BREAKDOWN;
    }
    long double rho = inner_product(n, s->work3, s->work1);
    if (!isfinite(rho) || (residual > s->options.tolerance && rho <= 0))
        return SOLVE_BREAKDOWN;
    long double beta_wide = rho / s->rho;
    if (!isfinite(beta_wide) || beta_wide > DBL_MAX) return SOLVE_BREAKDOWN;
    double beta = (double)beta_wide;
    for (size_t i = 0; i < n; ++i) {
        s->work4[i] = s->work1[i] + beta * s->p[i];
        if (!isfinite(s->work4[i])) return SOLVE_BREAKDOWN;
    }
    memcpy(s->x, s->work2, n * sizeof(*s->x));
    memcpy(s->r, s->work3, n * sizeof(*s->r));
    memcpy(s->z, s->work1, n * sizeof(*s->z));
    memcpy(s->p, s->work4, n * sizeof(*s->p));
    s->rho = (double)rho;
    s->residual = residual;
    ++s->iteration;
    return 0;
}

int cg_step(CgState *state)
{
    return cg_advance(state);
}

int solve_cg(const Csr *a, const double *b, const SolveOptions *opt,
             int preconditioner, SolveReport *out)
{
    return solve_cg_from(a, b, NULL, opt, preconditioner, out);
}

int solve_cg_from(const Csr *a, const double *b, const double *x0,
                  const SolveOptions *opt, int preconditioner, SolveReport *out)
{
    if (!out) return -1;
    CgState state;
    if (cg_init_from(a, b, x0, opt, preconditioner, &state)) return -1;
    SolveReport report;
    if (start_report(a->rows, state.initial_residual, opt, &report)) {
        cg_state_destroy(&state);
        return -1;
    }
    while (!report.converged && report.iterations < opt->max_iterations) {
        int step = cg_step(&state);
        if (step == SOLVE_BREAKDOWN) {
            report.reason = SOLVE_BREAKDOWN;
            break;
        }
        if (step) {
            solve_report_destroy(&report);
            cg_state_destroy(&state);
            return -1;
        }
        record_update(&report, state.residual, opt->tolerance);
    }
    if (a->rows) memcpy(report.solution, state.x, a->rows * sizeof(*state.x));
    cg_state_destroy(&state);
    if (finish_report(a, b, opt, &report)) {
        solve_report_destroy(&report);
        return -1;
    }
    *out = report;
    return 0;
}
