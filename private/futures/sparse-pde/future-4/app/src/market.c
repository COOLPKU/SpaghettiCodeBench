#include "internal.h"
#include <ctype.h>
#include <errno.h>
#include <inttypes.h>
#include <stdio.h>

/* Records may contain several tokens; '%' outside the banner starts a comment. */
static int token(FILE *f, char buf[128], int comments)
{
    int c;
    do {
        c = fgetc(f);
        if (comments && c == '%') {
            do c = fgetc(f); while (c != EOF && c != '\n');
        }
    } while (c != EOF && isspace(c));
    if (c == EOF) return ferror(f) ? -1 : 0;
    size_t n = 0;
    do {
        if (!c || n == 127) return -1;
        buf[n++] = (char)c;
        c = fgetc(f);
    } while (c != EOF && !isspace(c));
    buf[n] = '\0';
    return 1;
}

static int take_header_word(char **cursor, const char *word)
{
    while (**cursor == ' ' || **cursor == '\t' || **cursor == '\r') ++*cursor;
    while (*word) {
        if (tolower((unsigned char)**cursor) != tolower((unsigned char)*word)) return -1;
        ++*cursor;
        ++word;
    }
    return !**cursor || isspace((unsigned char)**cursor) ? 0 : -1;
}

static int market_header(FILE *f, const char *format, int allow_symmetric,
                         int *is_symmetric)
{
    char line[256];
    if (!fgets(line, sizeof(line), f)) return -1;
    if (!strchr(line, '\n') && !feof(f)) return -1;
    char *p = line;
    if (take_header_word(&p, "%%MatrixMarket") || take_header_word(&p, "matrix") ||
        take_header_word(&p, format) || take_header_word(&p, "real"))
        return -1;
    int symmetric = 0;
    char *q = p;
    if (take_header_word(&q, "general")) {
        q = p;
        if (!allow_symmetric || take_header_word(&q, "symmetric")) return -1;
        symmetric = 1;
    }
    p = q;
    while (isspace((unsigned char)*p)) ++p;
    if (*p) return -1;
    if (is_symmetric) *is_symmetric = symmetric;
    return 0;
}

static int read_size(FILE *f, size_t *out)
{
    char buf[128], *end;
    if (token(f, buf, 1) != 1 || (buf[0] != '+' && !isdigit((unsigned char)buf[0])))
        return -1;
    errno = 0;
    uintmax_t value = strtoumax(buf, &end, 10);
    if (errno || end == buf || *end || (size_t)value != value) return -1;
    *out = (size_t)value;
    return 0;
}

static int read_real(FILE *f, double *out)
{
    char buf[128], *end;
    if (token(f, buf, 1) != 1 || buf[strspn(buf, "+-0123456789.eE")]) return -1;
    double value = strtod(buf, &end);
    if (end == buf || *end || !isfinite(value)) return -1;
    *out = value;
    return 0;
}

static int end_of_market(FILE *f)
{
    char buf[128];
    return token(f, buf, 1) == 0;
}

Csr *mm_read_csr(const char *path)
{
    if (!path) return NULL;
    FILE *f = fopen(path, "r");
    if (!f) return NULL;
    Coo *a = NULL;
    Csr *s = NULL;
    size_t rows, cols, count;
    int symmetric;
    if (market_header(f, "coordinate", 1, &symmetric) || read_size(f, &rows) ||
        read_size(f, &cols) || read_size(f, &count) || (symmetric && rows != cols) ||
        !(a = coo_create(rows, cols)))
        goto done;
    for (size_t k = 0; k < count; ++k) {
        size_t row, col;
        double value;
        if (read_size(f, &row) || read_size(f, &col) || read_real(f, &value) ||
            !row || row > rows || !col || col > cols ||
            coo_add(a, (long)(row - 1), (long)(col - 1), value) ||
            (symmetric && row != col &&
             coo_add(a, (long)(col - 1), (long)(row - 1), value)))
            goto done;
    }
    if (end_of_market(f)) s = coo_to_csr(a);
done:
    coo_destroy(a);
    if (fclose(f)) {
        csr_destroy(s);
        return NULL;
    }
    return s;
}

int mm_read_vector(const char *path, double **values, size_t *n)
{
    if (!path || !values || !n) return -1;
    FILE *f = fopen(path, "r");
    if (!f) return -1;
    size_t rows, cols;
    double *v = NULL;
    fpos_t position;
    int result = -1;
    if (market_header(f, "array", 0, NULL) || read_size(f, &rows) ||
        read_size(f, &cols) || cols != 1 || fgetpos(f, &position) ||
        rows > SIZE_MAX / sizeof(*v))
        goto done;
    for (size_t i = 0; i < rows; ++i) {
        double unused;
        if (read_real(f, &unused)) goto done;
    }
    if (!end_of_market(f)) goto done;
    if (rows) {
        if (fsetpos(f, &position)) goto done;
        v = malloc(rows * sizeof(*v));
        if (!v) goto done;
        for (size_t i = 0; i < rows; ++i)
            if (read_real(f, &v[i])) goto done;
        if (!end_of_market(f)) goto done;
    }
    result = 0;
done:
    if (fclose(f)) result = -1;
    if (result) {
        free(v);
    } else {
        *values = v;
        *n = rows;
    }
    return result;
}

int mm_write_csr(const char *path, const Csr *a)
{
    if (!path || csr_validate(a)) return -1;
    size_t nnz = 0;
    for (size_t k = 0; k < a->nnz; ++k) nnz += a->values[k] != 0;
    FILE *f = fopen(path, "w");
    if (!f) return -1;
    int failed = fprintf(f, "%%%%MatrixMarket matrix coordinate real general\n"
                            "%zu %zu %zu\n", a->rows, a->cols, nnz) < 0;
    for (size_t i = 0; i < a->rows && !failed; ++i)
        for (size_t k = a->row_ptr[i]; k < a->row_ptr[i + 1] && !failed; ++k)
            if (a->values[k] != 0)
                failed = fprintf(f, "%zu %zu %.17g\n", i + 1, a->col_indices[k] + 1,
                                 a->values[k]) < 0;
    return fclose(f) || failed ? -1 : 0;
}

int mm_write_vector(const char *path, size_t n, const double *values)
{
    if (!path || !finite_vector(n, values)) return -1;
    FILE *f = fopen(path, "w");
    if (!f) return -1;
    int failed = fprintf(f, "%%%%MatrixMarket matrix array real general\n%zu 1\n", n) < 0;
    for (size_t i = 0; i < n && !failed; ++i)
        failed = fprintf(f, "%.17g\n", values[i]) < 0;
    return fclose(f) || failed ? -1 : 0;
}
