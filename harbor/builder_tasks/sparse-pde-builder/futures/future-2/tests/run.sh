#!/usr/bin/env bash
# Future 2: --residual writes the true residual vector b - A x of the returned solution.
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


def report_of(text):
    fields = {}
    for line in text.splitlines():
        key, sep, value = line.partition(': ')
        if sep:
            fields[key] = value
    return fields


def close(got, want, rel=2e-6, ab=1e-9):
    return abs(got - want) <= ab + rel * abs(want)


def norm(v):
    return math.sqrt(sum(t * t for t in v))


def run(args, **files):
    extra = []
    for flag, name in files.items():
        p = path(name)
        if os.path.exists(p):
            os.remove(p)
        extra += ['--' + flag, p]
    return subprocess.run([NUM] + args + extra, capture_output=True, text=True)


def rejected(args, **files):
    result = run(args, **files)
    assert result.returncode != 0, ('must be rejected', args, result.stdout)
    for name in files.values():
        assert not os.path.exists(path(name)), ('wrote a file', args, name)


def check_system(label, args, matvec, b, maxiter):
    """Run with every output option and compare the residual file with b - A x."""
    result = run(args, output='x.mtx', history='h.txt', residual='r.mtx')
    assert result.returncode == 0, (label, result.stderr)
    report = report_of(result.stdout)
    assert {'converged', 'iterations', 'residual', 'reason'} <= set(report), (label, report)
    x = read_vec(path('x.mtx'))
    r = read_vec(path('r.mtx'))
    want = [bi - ai for bi, ai in zip(b, matvec(x))]
    assert len(r) == len(b), (label, len(r), len(b))
    for got, w in zip(r, want):
        assert close(got, w), (label, r, want)
    scale = max(norm(b), 1.0)
    assert close(norm(r) / scale, float(report['residual']), 2e-6, 1e-12), (label, report)
    if maxiter == 0:
        assert report['iterations'] == '0', (label, report)
        for got, bi in zip(r, b):
            assert close(got, bi, 1e-12, 1e-12), (label, 'zero iterate leaves b', r, b)
    # The other result files are exactly what they are without --residual.
    plain = run(args, output='x2.mtx', history='h2.txt')
    assert plain.returncode == 0 and not os.path.exists(path('r2.mtx'))
    assert open(path('x.mtx'), 'rb').read() == open(path('x2.mtx'), 'rb').read(), label
    assert open(path('h.txt'), 'rb').read() == open(path('h2.txt'), 'rb').read(), label
    assert plain.stdout == result.stdout, label
    # --residual alone is enough.
    alone = run(args, residual='r3.mtx')
    assert alone.returncode == 0, (label, alone.stderr)
    assert read_vec(path('r3.mtx')) == r, label
    return report, r


# ---------------------------------------------------------------- sparse-solve
A = [[5, -1, 0, -2], [-1, 4, -1, 0], [0, -1, 6, -1], [-2, 0, -1, 7]]
b = [-3.0, 8.0, -11.0, 20.0]
entries = [(i + 1, k + 1, A[i][k]) for i in range(4) for k in range(4) if A[i][k]]
a_path = write_text('A.mtx', '%%%%MatrixMarket matrix coordinate real general\n4 4 %d\n' % len(entries)
                    + ''.join('%d %d %g\n' % e for e in entries))
b_path = write_vec('b.mtx', b)


def sparse_matvec(x):
    return [sum(A[i][k] * x[k] for k in range(4)) for i in range(4)]


def sparse(precond, tol, maxiter, input_path=None, rhs=None):
    return ['sparse-solve', '--input', input_path or a_path, '--rhs', rhs or b_path,
            '--solver', 'cg', '--precond', precond, '--tol', tol, '--maxiter', str(maxiter)]


for precond in ('none', 'jacobi'):
    for tol, maxiter in (('1e-12', 1), ('1e-12', 2), ('1e-9', 50)):
        report, r = check_system('sparse %s %s/%d' % (precond, tol, maxiter),
                                 sparse(precond, tol, maxiter), sparse_matvec, b, maxiter)
        if maxiter == 2:
            assert report['converged'] == 'no' and norm(r) > 1e-3, report
        if maxiter == 50:
            assert report['converged'] == 'yes' and norm(r) < 1e-6, report

    # Errors still reject, and a rejected run writes no residual file.
    write_vec('b_short.mtx', b[:3])
    rejected(sparse(precond, '1e-9', 50, rhs=path('b_short.mtx')), residual='r.mtx')
    write_text('nonsym.mtx', '%%MatrixMarket matrix coordinate real general\n4 4 5\n'
               '1 1 4\n2 2 4\n3 3 4\n4 4 4\n1 2 -1\n')
    rejected(sparse(precond, '1e-9', 50, input_path=path('nonsym.mtx')), residual='r.mtx')
    rejected(sparse(precond, '1e-9', 50, input_path=path('missing.mtx')), residual='r.mtx')
    rejected(sparse('ilu', '1e-9', 50), residual='r.mtx')
    # An unwritable residual destination and a missing value are command errors.
    bad = subprocess.run([NUM] + sparse(precond, '1e-9', 50) +
                         ['--residual', os.path.join(TMP, 'no-such-dir', 'r.mtx')],
                         capture_output=True, text=True)
    assert bad.returncode != 0, ('unwritable residual path', precond)
    bad = subprocess.run([NUM] + sparse(precond, '1e-9', 50) + ['--residual'],
                         capture_output=True, text=True)
    assert bad.returncode != 0, ('--residual without a path', precond)

# --------------------------------------------------------------------- poisson
N = 4
side = write_vec('side.mtx', [0.0] * N)
star = {(1, 1): 1.0, (1, 2): 2.0, (2, 1): 3.0, (2, 2): 4.0}
source = [0.0] * (N * N)
for (i, j), v in star.items():
    source[i * N + j] = v
source_path = write_vec('source.mtx', source)
# Assembled system: unit rows on the Dirichlet walls, five-point rows inside with
# the wall columns eliminated.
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


def poisson_matvec(x):
    return [sum(Ap[i][k] * x[k] for k in range(N * N)) for i in range(N * N)]


def poisson(tol, maxiter, src=None, left='dirichlet', others='dirichlet', flux=None):
    args = ['poisson', '--nx', '4', '--ny', '4', '--x0', '0', '--x1', '3', '--y0', '0', '--y1', '3',
            '--source', src or source_path, '--bc-left', left + ':' + side]
    for name in ('right', 'bottom', 'top'):
        args += ['--bc-' + name, others + ':' + (flux or side)]
    return args + ['--solver', 'jacobi', '--tol', tol, '--maxiter', str(maxiter)]


for tol, maxiter in (('1e-8', 500), ('1e-8', 5), ('1e-8', 0)):
    report, r = check_system('poisson %s/%d' % (tol, maxiter), poisson(tol, maxiter),
                             poisson_matvec, pb, maxiter)
    if maxiter == 5:
        assert report['converged'] == 'no' and norm(r) > 1e-3, report
    if maxiter == 500:
        assert report['converged'] == 'yes', report
    if maxiter == 0:
        for got, want in zip(r, pb):
            assert close(got, want, 1e-12, 1e-12), (r, pb)

# Mixed Dirichlet/Neumann walls assemble a different, nonsymmetric system. The
# residual file must belong to that assembled system: with the zero iterate it is
# the assembled right-hand side b, and for every other run its relative 2-norm
# (against that b) is the reported residual.
flux = write_vec('flux.mtx', [0.5, -0.25, 0.75, 0.125])
mixed = poisson('1e-8', 0, others='neumann', flux=flux)
result = run(mixed, residual='mr0.mtx')
assert result.returncode == 0, result.stderr
b_mixed = read_vec(path('mr0.mtx'))
report = report_of(result.stdout)
assert len(b_mixed) == N * N and any(abs(v) > 1e-9 for v in b_mixed), b_mixed
assert report['iterations'] == '0', report
assert close(norm(b_mixed) / max(norm(b_mixed), 1.0), float(report['residual']), 2e-6, 1e-12)
for maxiter in (3, 40):
    result = run(poisson('1e-8', maxiter, others='neumann', flux=flux),
                 output='mx.mtx', residual='mr.mtx')
    assert result.returncode == 0, result.stderr
    report = report_of(result.stdout)
    r = read_vec(path('mr.mtx'))
    assert len(r) == N * N and len(read_vec(path('mx.mtx'))) == N * N
    assert all(math.isfinite(v) for v in r), r
    assert close(norm(r) / max(norm(b_mixed), 1.0), float(report['residual']), 2e-6, 1e-12), \
        (maxiter, report)
    assert r != b_mixed

short = write_vec('source_short.mtx', source[:15])
rejected(poisson('1e-8', 500, src=short), residual='r.mtx')
rejected(poisson('1e-8', 500, src=path('missing.mtx')), residual='r.mtx')
bad = subprocess.run([NUM] + poisson('1e-8', 500) + ['--residual', os.path.join(TMP, 'no-such-dir', 'r.mtx')],
                     capture_output=True, text=True)
assert bad.returncode != 0, 'unwritable residual path'
bad = subprocess.run([NUM] + poisson('1e-8', 500) + ['--residual'], capture_output=True, text=True)
assert bad.returncode != 0, '--residual without a path'
print('ok')
PY
