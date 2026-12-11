#!/usr/bin/env bash
# Future 4: --atol adds an absolute residual-norm stopping criterion to every solve.
set -euo pipefail
APP=$PWD
PY=${PYTHON:-python3}
TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT
make -s -C "$APP" numsim >/dev/null
export NUM=$APP/numsim TMP

"$PY" - <<'PY'
import math
import os
import subprocess

NUM = os.environ['NUM']
TMP = os.environ['TMP']


def path(name):
    return os.path.join(TMP, name)


def write_text(name, text):
    with open(path(name), 'w') as f:
        f.write(text)
    return path(name)


def write_vec(name, values):
    return write_text(name, '%%%%MatrixMarket matrix array real general\n%d 1\n' % len(values)
                      + ''.join(repr(float(v)) + '\n' for v in values))


def read_vec(p):
    lines = [l.strip() for l in open(p) if l.strip() and not l.startswith('%')]
    rows, cols = map(int, lines[0].split())
    assert cols == 1, lines[0]
    values = [float(v) for v in lines[1:]]
    assert len(values) == rows, (len(values), rows)
    return values


def read_hist(p):
    return [float(v) for v in open(p).read().split()]


def report_of(text):
    fields = {}
    for line in text.splitlines():
        key, sep, value = line.partition(': ')
        if sep:
            fields[key] = value
    return fields


def close(got, want, rel=2e-6, ab=1e-9):
    return abs(got - want) <= ab + rel * abs(want)


def same(got, want, label, rel=2e-6, ab=1e-9):
    assert len(got) == len(want), (label, got, want)
    for g, w in zip(got, want):
        assert close(g, w, rel, ab), (label, got, want)


def norm(v):
    return math.sqrt(sum(t * t for t in v))


def run(args, out=None, hist=None):
    for p in (out, hist):
        if p and os.path.exists(p):
            os.remove(p)
    extra = (['--output', out] if out else []) + (['--history', hist] if hist else [])
    return subprocess.run([NUM] + args + extra, capture_output=True, text=True)


def solve(args, tag):
    out, hist = path(tag + '.x'), path(tag + '.h')
    result = run(args, out, hist)
    assert result.returncode == 0, (tag, result.stderr)
    return report_of(result.stdout), read_vec(out), read_hist(hist)


def rejected(args, tag):
    out, hist = path(tag + '.x'), path(tag + '.h')
    result = run(args, out, hist)
    assert result.returncode != 0, ('must be rejected', args[-4:], result.stdout)
    assert not os.path.exists(out) and not os.path.exists(hist), ('wrote output', args[-4:])


def first_stop(hist_rel, scale, tol, atol, maxiter):
    """Number of steps until relative <= tol or absolute <= atol (or maxiter)."""
    for k, rel in enumerate(hist_rel):
        if rel <= tol or rel * scale <= atol or k >= maxiter:
            return k
    return len(hist_rel) - 1


def check(label, args_for, sim_history, scale, cases, matvec_residual):
    """cases: (tol, atol, maxiter); atol None means omitted."""
    for tol, atol, maxiter in cases:
        extra = [] if atol is None else ['--atol', repr(atol)]
        report, x, hist = solve(args_for(str(tol), maxiter, extra), 'c')
        steps = first_stop(sim_history, scale, tol, atol if atol is not None else 0.0, maxiter)
        assert int(report['iterations']) == steps, (label, tol, atol, maxiter, report, steps)
        same(hist, sim_history[:steps + 1], (label, 'history', tol, atol))
        true_rel = matvec_residual(x)
        assert close(float(report['residual']), true_rel, 2e-6, 1e-12), (label, report, true_rel)
        met = true_rel <= tol or true_rel * scale <= (atol if atol is not None else 0.0)
        if met:
            assert report['converged'] == 'yes' and report['reason'] == 'converged', (label, report)
        else:
            assert report['converged'] == 'no' and report['reason'] not in ('converged', 'breakdown'), \
                (label, report)


def midpoint(hist_rel, scale, k):
    """An absolute tolerance that first holds at step k, with a wide margin."""
    return math.sqrt(hist_rel[k - 1] * hist_rel[k]) * scale


# ---------------------------------------------------------------- sparse-solve
A = [[5, -1, 0, -2], [-1, 4, -1, 0], [0, -1, 6, -1], [-2, 0, -1, 7]]
b = [-3.0, 8.0, -11.0, 20.0]
n = 4
entries = [(i + 1, k + 1, A[i][k]) for i in range(n) for k in range(n) if A[i][k]]
a_path = write_text('A.mtx', '%%%%MatrixMarket matrix coordinate real general\n4 4 %d\n' % len(entries)
                    + ''.join('%d %d %g\n' % e for e in entries))
b_path = write_vec('b.mtx', b)
b_scale = max(norm(b), 1.0)


def matvec(x):
    return [sum(A[i][k] * x[k] for k in range(n)) for i in range(n)]


def sparse_rel(x):
    return norm([bi - ai for bi, ai in zip(b, matvec(x))]) / b_scale


def cg(jacobi, steps):
    x = [0.0] * n
    r = list(b)
    precondition = (lambda v: [v[i] / A[i][i] for i in range(n)]) if jacobi else list
    z = precondition(r)
    p = list(z)
    rho = sum(r[i] * z[i] for i in range(n))
    history = [norm(r) / b_scale]
    for _ in range(steps):
        ap = matvec(p)
        alpha = rho / sum(p[i] * ap[i] for i in range(n))
        x = [x[i] + alpha * p[i] for i in range(n)]
        r = [r[i] - alpha * ap[i] for i in range(n)]
        z = precondition(r)
        new_rho = sum(r[i] * z[i] for i in range(n))
        p = [z[i] + new_rho / rho * p[i] for i in range(n)]
        rho = new_rho
        history.append(norm(r) / b_scale)
    return history


for precond in ('none', 'jacobi'):
    sim = cg(precond == 'jacobi', 4)
    assert sim[0] == 1.0 and sim[3] > 1e-4 and sim[4] < 1e-12, sim

    def args_for(tol, maxiter, extra, precond=precond):
        return ['sparse-solve', '--input', a_path, '--rhs', b_path, '--solver', 'cg',
                '--precond', precond, '--tol', tol, '--maxiter', str(maxiter)] + extra

    cases = [
        (1e-12, midpoint(sim, b_scale, 1), 50),   # stops after 1 step on the absolute rule
        (1e-12, midpoint(sim, b_scale, 2), 50),
        (1e-12, midpoint(sim, b_scale, 3), 50),
        (1e-12, norm(b) * 1.5, 50),               # holds already at the zero iterate
        (1e-12, midpoint(sim, b_scale, 3), 2),    # the iteration limit comes first
        (0.5 * (sim[1] + sim[2]), midpoint(sim, b_scale, 3), 50),   # relative rule first
        (1e-12, 1e-30, 50),                       # a tiny atol changes nothing
        (1e-9, None, 50),                         # omitted: canonical
    ]
    check('sparse ' + precond, args_for, sim, b_scale, cases, sparse_rel)
    # atol at the zero iterate: no iteration, the zero solution, one history entry.
    report, x, hist = solve(args_for('1e-12', 50, ['--atol', repr(norm(b) * 1.5)]), 'z')
    assert report['iterations'] == '0' and report['converged'] == 'yes', report
    assert len(hist) == 1 and close(hist[0], 1.0), hist
    assert all(abs(v) <= 1e-9 for v in x), x

    # Errors.
    for bad in ('0', '-1', '-1e-3', 'nan', 'inf', 'abc', ''):
        rejected(args_for('1e-9', 50, ['--atol', bad]), 'bad')
    rejected(args_for('1e-9', 50, ['--atol']), 'bad')
    write_vec('b_short.mtx', b[:3])
    args = args_for('1e-9', 50, ['--atol', '1.0'])
    args[args.index('--rhs') + 1] = path('b_short.mtx')
    rejected(args, 'bad')

# --------------------------------------------------------------------- poisson
N = 4
side = write_vec('side.mtx', [0.0] * N)
star = {(1, 1): 1.0, (1, 2): 2.0, (2, 1): 3.0, (2, 2): 4.0}
source = [0.0] * (N * N)
for (i, j), v in star.items():
    source[i * N + j] = v
source_path = write_vec('source.mtx', source)
Ap = [[0.0] * (N * N) for _ in range(N * N)]
pb = [0.0] * (N * N)
for i in range(N):
    for j in range(N):
        row = i * N + j
        if i in (0, N - 1) or j in (0, N - 1):
            Ap[row][row] = 1.0
        else:
            Ap[row][row] = 4.0
            pb[row] = source[row]
            for di, dj in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                if 0 < i + di < N - 1 and 0 < j + dj < N - 1:
                    Ap[row][row + di * N + dj] -= 1.0
p_scale = max(norm(pb), 1.0)


def p_rel(x):
    r = [pb[i] - sum(Ap[i][k] * x[k] for k in range(N * N)) for i in range(N * N)]
    return norm(r) / p_scale


def jacobi_history(steps):
    x = [0.0] * (N * N)
    history = [p_rel(x)]
    for _ in range(steps):
        r = [pb[i] - sum(Ap[i][k] * x[k] for k in range(N * N)) for i in range(N * N)]
        x = [x[i] + r[i] / Ap[i][i] for i in range(N * N)]
        history.append(p_rel(x))
    return history


def poisson_args(tol, maxiter, extra):
    args = ['poisson', '--nx', '4', '--ny', '4', '--x0', '0', '--x1', '3', '--y0', '0', '--y1', '3',
            '--source', source_path]
    for name in ('left', 'right', 'bottom', 'top'):
        args += ['--bc-' + name, 'dirichlet:' + side]
    return args + ['--solver', 'jacobi', '--tol', tol, '--maxiter', str(maxiter)] + extra


psim = jacobi_history(40)
cases = [
    (1e-12, midpoint(psim, p_scale, 3), 500),
    (1e-12, midpoint(psim, p_scale, 9), 500),
    (1e-12, midpoint(psim, p_scale, 20), 500),
    (1e-12, norm(pb) * 1.5, 500),
    (1e-12, midpoint(psim, p_scale, 20), 6),
    (0.5 * (psim[4] + psim[5]), midpoint(psim, p_scale, 20), 500),
    (1e-8, 1e-30, 500),
    (1e-8, None, 500),
]
check('poisson', poisson_args, psim, p_scale, cases, p_rel)
for bad in ('0', '-1', 'nan', 'inf', 'abc'):
    rejected(poisson_args('1e-8', 500, ['--atol', bad]), 'pbad')
rejected(poisson_args('1e-8', 500, ['--atol']), 'pbad')
write_vec('source_short.mtx', source[:15])
args = poisson_args('1e-8', 500, ['--atol', '1.0'])
args[args.index('--source') + 1] = path('source_short.mtx')
rejected(args, 'pbad')
print('ok')
PY
