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
