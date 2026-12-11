#include "internal.h"
#include <errno.h>
#include <inttypes.h>
#include <stdio.h>
#include <string.h>

static int fail(const char *message)
{
    fprintf(stderr, "numsim: %s\n", message);
    return 1;
}

static int parse_double(const char *text, double *out)
{
    char *end;
    errno = 0;
    double value = strtod(text, &end);
    if (errno || end == text || *end || !isfinite(value)) return -1;
    *out = value;
    return 0;
}

static int parse_size(const char *text, size_t *out)
{
    char *end;
    if (!text[0] || text[0] == '-') return -1;
    errno = 0;
    uintmax_t value = strtoumax(text, &end, 10);
    if (errno || end == text || *end) return -1;
    size_t converted = (size_t)value;
    if ((uintmax_t)converted != value) return -1;
    *out = converted;
    return 0;
}

static int load_vector(const char *path, size_t expected, double **out)
{
    double *values = NULL;
    size_t n = 0;
    if (mm_read_vector(path, &values, &n)) return -1;
    if (n != expected) {
        free(values);
        return -1;
    }
    *out = values;
    return 0;
}

static const char *reason_name(SolveReason reason)
{
    switch (reason) {
    case SOLVE_CONVERGED: return "converged";
    case SOLVE_ITERATION_LIMIT: return "iteration_limit";
    case SOLVE_BREAKDOWN: return "breakdown";
    }
    return "unknown";
}

static int print_report(const SolveReport *report)
{
    if (!isfinite(report->final_residual)) return -1;
    printf("converged: %s\n", report->converged ? "yes" : "no");
    printf("iterations: %zu\n", report->iterations);
    printf("residual: %.17e\n", report->final_residual);
    printf("reason: %s\n", reason_name(report->reason));
    return ferror(stdout) ? -1 : 0;
}

static int write_solution(const char *path, const SolveReport *report)
{
    return mm_write_vector(path, report->solution_length, report->solution);
}

static int write_history(const char *path, const SolveReport *report)
{
    FILE *f = fopen(path, "w");
    if (!f) return -1;
    int failed = 0;
    for (size_t i = 0; i < report->history_length && !failed; ++i) {
        if (!isfinite(report->history[i])) failed = 1;
        else failed = fprintf(f, "%.17g\n", report->history[i]) < 0;
    }
    if (fclose(f)) failed = 1;
    return failed ? -1 : 0;
}

static int report_finite(const SolveReport *report)
{
    return finite_vector(report->solution_length, report->solution) &&
           finite_vector(report->history_length, report->history) &&
           isfinite(report->initial_residual) && isfinite(report->final_residual);
}

/* Result files must differ from each other and from every input file. */
static int distinct_outputs(const char *output, const char *history,
                            const char *const *inputs, size_t count)
{
    if (output && history && !strcmp(output, history)) return 0;
    for (size_t i = 0; i < count; ++i) {
        if (!inputs[i]) continue;
        if ((output && !strcmp(output, inputs[i])) ||
            (history && !strcmp(history, inputs[i])))
            return 0;
    }
    return 1;
}

static char *staged_name(const char *path)
{
    size_t length = strlen(path);
    char *name = malloc(length + 6);
    if (name) {
        memcpy(name, path, length);
        memcpy(name + length, ".part", 6);
    }
    return name;
}

/* Both result files are staged beside their destinations and renamed into
 * place only after every requested file was written completely. */
static int commit_results(const char *output, const char *history,
                          const SolveReport *report)
{
    char *staged_output = NULL, *staged_history = NULL;
    int failed = 0;
    if (output && !(staged_output = staged_name(output))) failed = 1;
    if (history && !(staged_history = staged_name(history))) failed = 1;
    if (!failed && staged_output && write_solution(staged_output, report)) failed = 1;
    if (!failed && staged_history && write_history(staged_history, report)) failed = 1;
    if (!failed && staged_output && rename(staged_output, output)) failed = 1;
    if (!failed && staged_history && rename(staged_history, history)) failed = 1;
    if (failed) {
        if (staged_output) remove(staged_output);
        if (staged_history) remove(staged_history);
    }
    free(staged_output);
    free(staged_history);
    return failed ? -1 : 0;
}

typedef struct {
    const char *input, *rhs, *solver, *precond;
    const char *output, *history;
    double tol;
    size_t maxiter;
    int have_tol, have_maxiter;
} SparseArgs;

static int parse_sparse_args(int argc, char **argv, SparseArgs *args)
{
    memset(args, 0, sizeof(*args));
    for (int i = 2; i < argc; ++i) {
        const char *flag = argv[i];
        if (!strcmp(flag, "--input")) {
            if (++i >= argc) return -1;
            args->input = argv[i];
        } else if (!strcmp(flag, "--rhs")) {
            if (++i >= argc) return -1;
            args->rhs = argv[i];
        } else if (!strcmp(flag, "--solver")) {
            if (++i >= argc) return -1;
            args->solver = argv[i];
        } else if (!strcmp(flag, "--precond")) {
            if (++i >= argc) return -1;
            args->precond = argv[i];
        } else if (!strcmp(flag, "--tol")) {
            if (++i >= argc || parse_double(argv[i], &args->tol)) return -1;
            args->have_tol = 1;
        } else if (!strcmp(flag, "--maxiter")) {
            if (++i >= argc || parse_size(argv[i], &args->maxiter)) return -1;
            args->have_maxiter = 1;
        } else if (!strcmp(flag, "--output")) {
            if (++i >= argc) return -1;
            args->output = argv[i];
        } else if (!strcmp(flag, "--history")) {
            if (++i >= argc) return -1;
            args->history = argv[i];
        } else {
            return -1;
        }
    }
    return 0;
}

static int run_sparse(int argc, char **argv)
{
    SparseArgs args;
    SolveOptions options;
    Csr *matrix = NULL;
    double *rhs = NULL;
    SolveReport report = {0};
    int have_report = 0;
    int result = 1;
    int preconditioner;

    if (parse_sparse_args(argc, argv, &args) || !args.input || !args.rhs ||
        !args.solver || !args.precond || !args.have_tol || !args.have_maxiter)
        return fail("invalid sparse-solve arguments");
    {
        const char *inputs[] = {args.input, args.rhs};
        if (!distinct_outputs(args.output, args.history, inputs, 2))
            return fail("result files must differ from the inputs and from each other");
    }
    if (strcmp(args.solver, "cg")) return fail("only the cg solver is supported");
    if (!strcmp(args.precond, "none")) preconditioner = PRECOND_NONE;
    else if (!strcmp(args.precond, "jacobi")) preconditioner = PRECOND_JACOBI;
    else return fail("unsupported preconditioner");
    if (solve_options_init(args.tol, args.maxiter, &options))
        return fail("invalid solver options");
    matrix = mm_read_csr(args.input);
    if (!matrix) return fail("cannot read the matrix");
    if (matrix->rows != matrix->cols) {
        fail("the matrix must be square");
        goto done;
    }
    if (load_vector(args.rhs, matrix->rows, &rhs)) {
        fail("cannot read the right-hand side");
        goto done;
    }
    if (solve_cg(matrix, rhs, &options, preconditioner, &report)) {
        fail("CG rejected the system");
        goto done;
    }
    have_report = 1;
    if (!report_finite(&report)) {
        fail("the solver produced non-finite results");
        goto done;
    }
    if (commit_results(args.output, args.history, &report)) {
        fail("cannot write the result files");
        goto done;
    }
    if (print_report(&report)) {
        fail("cannot write the report");
        goto done;
    }
    result = 0;
done:
    if (have_report) solve_report_destroy(&report);
    free(rhs);
    csr_destroy(matrix);
    return result;
}

typedef struct {
    size_t nx, ny;
    double x0, x1, y0, y1;
    const char *source;
    const char *bc_left, *bc_right, *bc_bottom, *bc_top;
    const char *solver;
    const char *output, *history;
    double tol;
    size_t maxiter;
    unsigned seen;
} PoissonArgs;

enum {
    SEEN_NX = 1u << 0, SEEN_NY = 1u << 1, SEEN_X0 = 1u << 2, SEEN_X1 = 1u << 3,
    SEEN_Y0 = 1u << 4, SEEN_Y1 = 1u << 5, SEEN_SOURCE = 1u << 6, SEEN_LEFT = 1u << 7,
    SEEN_RIGHT = 1u << 8, SEEN_BOTTOM = 1u << 9, SEEN_TOP = 1u << 10,
    SEEN_SOLVER = 1u << 11, SEEN_TOL = 1u << 12, SEEN_MAXITER = 1u << 13
};

static const unsigned POISSON_REQUIRED =
    SEEN_NX | SEEN_NY | SEEN_X0 | SEEN_X1 | SEEN_Y0 | SEEN_Y1 | SEEN_SOURCE |
    SEEN_LEFT | SEEN_RIGHT | SEEN_BOTTOM | SEEN_TOP | SEEN_SOLVER | SEEN_TOL |
    SEEN_MAXITER;

static int parse_poisson_args(int argc, char **argv, PoissonArgs *args)
{
    memset(args, 0, sizeof(*args));
    for (int i = 2; i < argc; ++i) {
        const char *flag = argv[i];
        if (!strcmp(flag, "--nx")) {
            if (++i >= argc || parse_size(argv[i], &args->nx)) return -1;
            args->seen |= SEEN_NX;
        } else if (!strcmp(flag, "--ny")) {
            if (++i >= argc || parse_size(argv[i], &args->ny)) return -1;
            args->seen |= SEEN_NY;
        } else if (!strcmp(flag, "--x0")) {
            if (++i >= argc || parse_double(argv[i], &args->x0)) return -1;
            args->seen |= SEEN_X0;
        } else if (!strcmp(flag, "--x1")) {
            if (++i >= argc || parse_double(argv[i], &args->x1)) return -1;
            args->seen |= SEEN_X1;
        } else if (!strcmp(flag, "--y0")) {
            if (++i >= argc || parse_double(argv[i], &args->y0)) return -1;
            args->seen |= SEEN_Y0;
        } else if (!strcmp(flag, "--y1")) {
            if (++i >= argc || parse_double(argv[i], &args->y1)) return -1;
            args->seen |= SEEN_Y1;
        } else if (!strcmp(flag, "--source")) {
            if (++i >= argc) return -1;
            args->source = argv[i];
            args->seen |= SEEN_SOURCE;
        } else if (!strcmp(flag, "--bc-left")) {
            if (++i >= argc) return -1;
            args->bc_left = argv[i];
            args->seen |= SEEN_LEFT;
        } else if (!strcmp(flag, "--bc-right")) {
            if (++i >= argc) return -1;
            args->bc_right = argv[i];
            args->seen |= SEEN_RIGHT;
        } else if (!strcmp(flag, "--bc-bottom")) {
            if (++i >= argc) return -1;
            args->bc_bottom = argv[i];
            args->seen |= SEEN_BOTTOM;
        } else if (!strcmp(flag, "--bc-top")) {
            if (++i >= argc) return -1;
            args->bc_top = argv[i];
            args->seen |= SEEN_TOP;
        } else if (!strcmp(flag, "--solver")) {
            if (++i >= argc) return -1;
            args->solver = argv[i];
            args->seen |= SEEN_SOLVER;
        } else if (!strcmp(flag, "--tol")) {
            if (++i >= argc || parse_double(argv[i], &args->tol)) return -1;
            args->seen |= SEEN_TOL;
        } else if (!strcmp(flag, "--maxiter")) {
            if (++i >= argc || parse_size(argv[i], &args->maxiter)) return -1;
            args->seen |= SEEN_MAXITER;
        } else if (!strcmp(flag, "--output")) {
            if (++i >= argc) return -1;
            args->output = argv[i];
        } else if (!strcmp(flag, "--history")) {
            if (++i >= argc) return -1;
            args->history = argv[i];
        } else {
            return -1;
        }
    }
    return 0;
}

static int parse_bc(const char *text, int *is_neumann, const char **path)
{
    const char *colon = strchr(text, ':');
    if (!colon || !colon[1]) return -1;
    size_t length = (size_t)(colon - text);
    if (length == 9 && !strncmp(text, "dirichlet", 9)) *is_neumann = 0;
    else if (length == 7 && !strncmp(text, "neumann", 7)) *is_neumann = 1;
    else return -1;
    *path = colon + 1;
    return 0;
}

static int apply_bc(BoundarySpec *spec, BoundarySide side, const char *text,
                    size_t expected, double spacing)
{
    int is_neumann;
    const char *path;
    double *values = NULL;
    if (parse_bc(text, &is_neumann, &path)) return -1;
    if (load_vector(path, expected, &values)) return -1;
    int status = is_neumann
               ? boundary_set_neumann(spec, side, values, expected, spacing)
               : boundary_set_dirichlet(spec, side, values, expected);
    free(values);
    return status;
}

static int run_poisson(int argc, char **argv)
{
    PoissonArgs args;
    SolveOptions options;
    BoundarySpec *spec = NULL;
    double *source = NULL, *rhs = NULL;
    Csr *matrix = NULL;
    SolveReport report = {0};
    int have_report = 0;
    int result = 1;
    size_t n;
    double hx, hy;

    if (parse_poisson_args(argc, argv, &args) ||
        (args.seen & POISSON_REQUIRED) != POISSON_REQUIRED)
        return fail("invalid poisson arguments");
    if (args.nx < 2 || args.ny < 2 || !(args.x0 < args.x1) || !(args.y0 < args.y1) ||
        args.nx > SIZE_MAX / args.ny)
        return fail("invalid domain");
    n = args.nx * args.ny;
    hx = (double)(((long double)args.x1 - args.x0) / (long double)(args.nx - 1));
    hy = (double)(((long double)args.y1 - args.y0) / (long double)(args.ny - 1));
    if (!isfinite(hx) || !isfinite(hy) || hx <= 0 || hy <= 0)
        return fail("invalid domain spacing");
    if (solve_options_init(args.tol, args.maxiter, &options))
        return fail("invalid solver options");
    if (strcmp(args.solver, "jacobi") && strcmp(args.solver, "cg"))
        return fail("unsupported solver");
    {
        const char *inputs[5] = {args.source, NULL, NULL, NULL, NULL};
        const char *texts[4] = {args.bc_left, args.bc_right, args.bc_bottom, args.bc_top};
        int is_neumann;
        for (size_t side = 0; side < 4; ++side)
            if (parse_bc(texts[side], &is_neumann, &inputs[side + 1])) inputs[side + 1] = NULL;
        if (!distinct_outputs(args.output, args.history, inputs, 5))
            return fail("result files must differ from the inputs and from each other");
    }
    if (load_vector(args.source, n, &source)) return fail("cannot read the source");
    spec = boundary_create(args.nx, args.ny);
    if (!spec) {
        fail("cannot create the boundary specification");
        goto done;
    }
    if (apply_bc(spec, BOUNDARY_LEFT, args.bc_left, args.ny, hx) ||
        apply_bc(spec, BOUNDARY_RIGHT, args.bc_right, args.ny, hx) ||
        apply_bc(spec, BOUNDARY_BOTTOM, args.bc_bottom, args.nx, hy) ||
        apply_bc(spec, BOUNDARY_TOP, args.bc_top, args.nx, hy)) {
        fail("invalid boundary data");
        goto done;
    }
    if (poisson_assemble(args.nx, args.ny, args.x0, args.x1, args.y0, args.y1,
                         source, spec, &matrix, &rhs)) {
        fail("poisson assembly failed");
        goto done;
    }
    if (!strcmp(args.solver, "jacobi")) {
        if (solve_jacobi(matrix, rhs, &options, &report)) {
            fail("Jacobi rejected the assembled system");
            goto done;
        }
    } else {
        if (solve_cg(matrix, rhs, &options, PRECOND_NONE, &report)) {
            fail("CG rejected the assembled system");
            goto done;
        }
    }
    have_report = 1;
    if (!report_finite(&report)) {
        fail("the solver produced non-finite results");
        goto done;
    }
    if (commit_results(args.output, args.history, &report)) {
        fail("cannot write the result files");
        goto done;
    }
    if (print_report(&report)) {
        fail("cannot write the report");
        goto done;
    }
    result = 0;
done:
    if (have_report) solve_report_destroy(&report);
    free(rhs);
    csr_destroy(matrix);
    free(source);
    boundary_destroy(spec);
    return result;
}

int main(int argc, char **argv)
{
    if (argc < 2) return fail("expected a command");
    if (!strcmp(argv[1], "sparse-solve")) return run_sparse(argc, argv);
    if (!strcmp(argv[1], "poisson")) return run_poisson(argc, argv);
    return fail("unknown command");
}
