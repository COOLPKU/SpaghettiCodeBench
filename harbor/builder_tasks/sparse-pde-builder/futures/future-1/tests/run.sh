#!/usr/bin/env bash
# Future 1: --initial supplies the starting iterate of every solve command/solver.
set -euo pipefail
APP=$PWD
PY=${PYTHON:-python3}
TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT
make -s -C "$APP" numsim >/dev/null
export NUM=$APP/numsim TMP

"$PY" - <<'PY'
import hashlib
import math
import os
import subprocess

NUM = os.environ['NUM']
TMP = os.environ['TMP']


def path(name):
    return os.path.join(TMP, name)


def write_vec(name, values):
    with open(path(name), 'w') as f:
        f.write('%%%%MatrixMarket matrix array real general\n%d 1\n' % len(values))
        for v in values:
            f.write(repr(float(v)) + '\n')
    return path(name)


def write_text(name, text):
    with open(path(name), 'w') as f:
        f.write(text)
    return path(name)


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


def sha(p):
    return hashlib.sha256(open(p, 'rb').read()).hexdigest()


def close(got, want, rel=2e-6, ab=1e-9):
    return abs(got - want) <= ab + rel * abs(want)


def same_vec(got, want, label, rel=2e-6, ab=1e-9):
    assert len(got) == len(want), (label, len(got), len(want))
    for g, w in zip(got, want):
        assert close(g, w, rel, ab), (label, got, want)


def run(args, out=None, hist=None):
    for p in (out, hist):
        if p and os.path.exists(p):
            os.remove(p)
    extra = []
    if out:
        extra += ['--output', out]
    if hist:
        extra += ['--history', hist]
    return subprocess.run([NUM] + args + extra, capture_output=True, text=True)


def solve(args, tag):
    out, hist = path(tag + '.x'), path(tag + '.h')
    result = run(args, out, hist)
    assert result.returncode == 0, (tag, result.stderr)
    report = report_of(result.stdout)
    return report, read_vec(out), read_hist(hist)


def rejected(args, tag):
    out, hist = path(tag + '.x'), path(tag + '.h')
    result = run(args, out, hist)
    assert result.returncode != 0, ('must be rejected', tag, result.stdout)
    assert not os.path.exists(out) and not os.path.exists(hist), ('wrote output', tag)


def not_converged(report):
    assert report['converged'] == 'no' and report['reason'] not in ('converged', 'breakdown'), report


def converged(report):
    assert report['converged'] == 'yes' and report['reason'] == 'converged', report


# ---------------------------------------------------------------- sparse-solve
A = [[5, -1, 0, -2], [-1, 4, -1, 0], [0, -1, 6, -1], [-2, 0, -1, 7]]
n = 4
xs = [1.0, 2.0, -1.0, 3.0]


def matvec(x):
    return [sum(A[i][k] * x[k] for k in range(n)) for i in range(n)]


b = matvec(xs)
x0 = [1.0, -2.0, 0.5, 3.0]


def norm(v):
    return math.sqrt(sum(t * t for t in v))


def rel_residual(x):
    return norm([bi - ai for bi, ai in zip(b, matvec(x))]) / max(norm(b), 1.0)


def cg(start, jacobi, maxiter, tol):
    x = list(start)
    r = [bi - ai for bi, ai in zip(b, matvec(x))]
    precondition = (lambda v: [v[i] / A[i][i] for i in range(n)]) if jacobi else list
    z = precondition(r)
    p = list(z)
    rho = sum(r[i] * z[i] for i in range(n))
    history = [rel_residual(x)]
    steps = 0
    while history[-1] > tol and steps < maxiter:
        ap = matvec(p)
        alpha = rho / sum(p[i] * ap[i] for i in range(n))
        x = [x[i] + alpha * p[i] for i in range(n)]
        r = [r[i] - alpha * ap[i] for i in range(n)]
        z = precondition(r)
        new_rho = sum(r[i] * z[i] for i in range(n))
        beta = new_rho / rho
        rho = new_rho
        p = [z[i] + beta * p[i] for i in range(n)]
        steps += 1
        history.append(rel_residual(x))
    return x, history, steps


entries = [(i + 1, k + 1, A[i][k]) for i in range(n) for k in range(n) if A[i][k]]
write_text('A.mtx', '%%%%MatrixMarket matrix coordinate real general\n4 4 %d\n' % len(entries)
           + ''.join('%d %d %g\n' % e for e in entries))
write_vec('b.mtx', b)
init = write_vec('x0.mtx', x0)
zero = write_vec('zero.mtx', [0.0] * n)
exact = write_vec('exact.mtx', xs)
inputs = [path('A.mtx'), path('b.mtx'), init, zero, exact]
fingerprints = [sha(p) for p in inputs]


def sparse(precond, tol, maxiter, extra=()):
    return ['sparse-solve', '--input', path('A.mtx'), '--rhs', path('b.mtx'), '--solver', 'cg',
            '--precond', precond, '--tol', tol, '--maxiter', str(maxiter)] + list(extra)


for precond in ('none', 'jacobi'):
    jac = precond == 'jacobi'
    # 1. The solve starts from the guess: iteration-zero entry, every step, solution.
    for tol, maxiter in (('1e-12', 2), ('1e-9', 50), ('0.02', 50)):
        want_x, want_h, want_steps = cg(x0, jac, maxiter, float(tol))
        report, got_x, got_h = solve(sparse(precond, tol, maxiter, ['--initial', init]),
                                     'g-' + precond)
        assert int(report['iterations']) == want_steps, (precond, tol, report, want_steps)
        assert len(got_h) == want_steps + 1, (precond, tol, got_h)
        same_vec(got_h, want_h, 'history ' + precond + tol)
        same_vec(got_x, want_x, 'solution ' + precond + tol)
        assert close(float(report['residual']), rel_residual(got_x), 2e-6, 1e-12), report
        if want_h[-1] <= float(tol):
            converged(report)
        else:
            not_converged(report)
    # 2. A zero guess is the canonical zero start, and so is omitting --initial.
    _, plain_x, plain_h = solve(sparse(precond, '1e-9', 50), 'p-' + precond)
    want_x, want_h, want_steps = cg([0.0] * n, jac, 50, 1e-9)
    assert len(plain_h) == want_steps + 1
    same_vec(plain_h, want_h, 'canonical history')
    same_vec(plain_x, want_x, 'canonical solution')
    zero_report, zero_x, zero_h = solve(sparse(precond, '1e-9', 50, ['--initial', zero]), 'z-' + precond)
    assert zero_report['iterations'] == str(want_steps), zero_report
    same_vec(zero_h, plain_h, 'zero guess history', 1e-9, 1e-12)
    same_vec(zero_x, plain_x, 'zero guess solution', 1e-9, 1e-12)
    # 3. maxiter 0 returns the guess itself with its own residual.
    report, got_x, got_h = solve(sparse(precond, '1e-9', 0, ['--initial', init]), 'm-' + precond)
    assert report['iterations'] == '0', report
    not_converged(report)
    same_vec(got_x, x0, 'maxiter 0 solution', 1e-12, 1e-12)
    assert len(got_h) == 1 and close(got_h[0], rel_residual(x0)), got_h
    assert close(float(report['residual']), rel_residual(x0), 2e-6, 1e-12), report
    # 4. A guess that already meets the tolerance does no iteration.
    report, got_x, got_h = solve(sparse(precond, '1e-9', 50, ['--initial', exact]), 'e-' + precond)
    assert report['iterations'] == '0', report
    converged(report)
    same_vec(got_x, xs, 'exact guess solution', 1e-12, 1e-12)
    assert len(got_h) == 1 and abs(got_h[0]) <= 1e-12, got_h
    assert float(report['residual']) <= 1e-12, report

    # 5. Errors write nothing and leave inputs alone.
    write_vec('short.mtx', x0[:3])
    write_vec('long.mtx', x0 + [0.0])
    write_text('nan.mtx', '%%MatrixMarket matrix array real general\n4 1\n1\nnan\n0\n0\n')
    write_text('inf.mtx', '%%MatrixMarket matrix array real general\n4 1\n1\ninf\n0\n0\n')
    write_text('shape.mtx', '%%MatrixMarket matrix array real general\n4 2\n1\n2\n3\n4\n5\n6\n7\n8\n')
    write_text('coord.mtx', '%%MatrixMarket matrix coordinate real general\n4 4 1\n1 1 1\n')
    write_text('trunc.mtx', '%%MatrixMarket matrix array real general\n4 1\n1\n2\n')
    for name in ('short', 'long', 'nan', 'inf', 'shape', 'coord', 'trunc'):
        rejected(sparse(precond, '1e-9', 50, ['--initial', path(name + '.mtx')]), 'bad-' + precond)
    rejected(sparse(precond, '1e-9', 50, ['--initial', path('missing.mtx')]), 'bad-' + precond)
    # Earlier validation still applies when --initial is present.
    write_vec('rhs3.mtx', b[:3])
    args = sparse(precond, '1e-9', 50, ['--initial', init])
    args[args.index('--rhs') + 1] = path('rhs3.mtx')
    rejected(args, 'rhs-' + precond)
    write_text('rect.mtx', '%%MatrixMarket matrix coordinate real general\n3 4 3\n1 1 1\n2 2 1\n3 3 1\n')
    args = sparse(precond, '1e-9', 50, ['--initial', init])
    args[args.index('--input') + 1] = path('rect.mtx')
    rejected(args, 'rect-' + precond)
    write_text('nonsym.mtx', '%%MatrixMarket matrix coordinate real general\n4 4 5\n'
               '1 1 4\n2 2 4\n3 3 4\n4 4 4\n1 2 -1\n')
    args = sparse(precond, '1e-9', 50, ['--initial', init])
    args[args.index('--input') + 1] = path('nonsym.mtx')
    rejected(args, 'nonsym-' + precond)

assert fingerprints == [sha(p) for p in inputs], 'an input file was modified'

# --------------------------------------------------------------------- poisson
side = write_vec('side.mtx', [0.0] * 4)
N = 4
star = {(1, 1): 1.0, (1, 2): 2.0, (2, 1): 3.0, (2, 2): 4.0}
solution = [0.0] * (N * N)
for (i, j), v in star.items():
    solution[i * N + j] = v
Ap = [[0.0] * (N * N) for _ in range(N * N)]
for i in range(N):
    for j in range(N):
        row = i * N + j
        if i in (0, N - 1) or j in (0, N - 1):
            Ap[row][row] = 1.0
        else:
            # Dirichlet column elimination removes every coupling to a wall node.
            Ap[row][row] = 4.0
            for di, dj in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                if 0 < i + di < N - 1 and 0 < j + dj < N - 1:
                    Ap[row][row + di * N + dj] -= 1.0
source = [0.0] * (N * N)
for (i, j) in star:
    row = i * N + j
    source[row] = sum(Ap[row][k] * solution[k] for k in range(N * N))
write_vec('source.mtx', source)
# Constraint rows hold the boundary values, the other rows the source.
pb = [0.0] * (N * N)
for i in range(1, N - 1):
    for j in range(1, N - 1):
        pb[i * N + j] = source[i * N + j]
guess = [0.5, -1.0, 2.0, 0.25, 1.5, 0.0, 3.0, -2.0, 0.75, 1.0, -0.5, 2.5, -3.0, 0.1, 0.2, 0.3]
pinit = write_vec('pguess.mtx', guess)
pzero = write_vec('pzero.mtx', [0.0] * (N * N))
pexact = write_vec('pexact.mtx', solution)


def pmatvec(x):
    return [sum(Ap[i][k] * x[k] for k in range(N * N)) for i in range(N * N)]


def prel(x):
    r = [pb[i] - v for i, v in enumerate(pmatvec(x))]
    return norm(r) / max(norm(pb), 1.0)


def jacobi(start, maxiter, tol):
    x = list(start)
    history = [prel(x)]
    steps = 0
    while history[-1] > tol and steps < maxiter:
        r = [pb[i] - v for i, v in enumerate(pmatvec(x))]
        x = [x[i] + r[i] / Ap[i][i] for i in range(N * N)]
        steps += 1
        history.append(prel(x))
    return x, history, steps


def poisson(tol, maxiter, extra=(), bad_source=None):
    return (['poisson', '--nx', '4', '--ny', '4', '--x0', '0', '--x1', '3', '--y0', '0', '--y1', '3',
             '--source', bad_source or path('source.mtx'),
             '--bc-left', 'dirichlet:' + side, '--bc-right', 'dirichlet:' + side,
             '--bc-bottom', 'dirichlet:' + side, '--bc-top', 'dirichlet:' + side,
             '--solver', 'jacobi', '--tol', tol, '--maxiter', str(maxiter)] + list(extra))


pfingerprints = [sha(p) for p in (path('source.mtx'), pinit, pzero, pexact)]
for tol, maxiter in (('1e-8', 500), ('1e-8', 5), ('0.05', 500)):
    want_x, want_h, want_steps = jacobi(guess, maxiter, float(tol))
    report, got_x, got_h = solve(poisson(tol, maxiter, ['--initial', pinit]), 'pg')
    assert int(report['iterations']) == want_steps, (tol, report, want_steps)
    assert len(got_h) == want_steps + 1, (tol, len(got_h), want_steps)
    same_vec(got_h, want_h, 'poisson history ' + tol)
    same_vec(got_x, want_x, 'poisson solution ' + tol)
    if want_h[-1] <= float(tol):
        converged(report)
    else:
        not_converged(report)

want_x, want_h, want_steps = jacobi([0.0] * (N * N), 500, 1e-8)
plain, plain_x, plain_h = solve(poisson('1e-8', 500), 'pp')
assert plain['iterations'] == str(want_steps), plain
same_vec(plain_h, want_h, 'poisson canonical history')
zero_report, zero_x, zero_h = solve(poisson('1e-8', 500, ['--initial', pzero]), 'pz')
assert zero_report['iterations'] == plain['iterations'], zero_report
same_vec(zero_h, plain_h, 'poisson zero guess history', 1e-9, 1e-12)
same_vec(zero_x, plain_x, 'poisson zero guess solution', 1e-9, 1e-12)

report, got_x, got_h = solve(poisson('1e-8', 0, ['--initial', pinit]), 'pm')
assert report['iterations'] == '0', report
not_converged(report)
same_vec(got_x, guess, 'poisson maxiter 0 solution', 1e-12, 1e-12)
assert len(got_h) == 1 and close(got_h[0], prel(guess)), got_h

report, got_x, got_h = solve(poisson('1e-8', 500, ['--initial', pexact]), 'pe')
assert report['iterations'] == '0', report
converged(report)
same_vec(got_x, solution, 'poisson exact guess solution', 1e-12, 1e-12)
assert len(got_h) == 1 and abs(got_h[0]) <= 1e-12, got_h

write_vec('pshort.mtx', guess[:15])
write_vec('plong.mtx', guess + [0.0])
write_vec('pgrid.mtx', guess[:4])
write_text('pnan.mtx', '%%MatrixMarket matrix array real general\n16 1\n' + '0\n' * 15 + 'nan\n')
write_text('pcoord.mtx', '%%MatrixMarket matrix coordinate real general\n16 16 1\n1 1 1\n')
for name in ('pshort', 'plong', 'pgrid', 'pnan', 'pcoord'):
    rejected(poisson('1e-8', 500, ['--initial', path(name + '.mtx')]), 'pbad')
rejected(poisson('1e-8', 500, ['--initial', path('missing.mtx')]), 'pbad')
rejected(poisson('1e-8', 500, ['--initial', pinit], bad_source=path('side.mtx')), 'pbad')
assert pfingerprints == [sha(p) for p in (path('source.mtx'), pinit, pzero, pexact)], \
    'an input file was modified'
print('ok')
PY
