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

typedef struct {
    const char *input, *rhs, *solver, *precond;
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
    result = 0;
done:
    if (have_report) solve_report_destroy(&report);
    free(rhs);
    csr_destroy(matrix);
    return result;
}

int main(int argc, char **argv)
{
    if (argc < 2) return fail("expected a command");
    if (!strcmp(argv[1], "sparse-solve")) return run_sparse(argc, argv);
    return fail("unknown command");
}
