#!/usr/bin/env bash
# Future 5: --solver/--precond/--tol/--maxiter become optional with fixed defaults.
set -euo pipefail
APP=$PWD
PY=${PYTHON:-python3}
TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT
make -s -C "$APP" numsim >/dev/null
export NUM=$APP/numsim TMP

"$PY" - <<'PY'
import itertools
import os
import subprocess

NUM = os.environ['NUM']
TMP = os.environ['TMP']
counter = [0]


def path(name):
    return os.path.join(TMP, name)


def write_text(name, text):
    with open(path(name), 'w') as f:
        f.write(text)
    return path(name)


def write_vec(name, values):
    return write_text(name, '%%%%MatrixMarket matrix array real general\n%d 1\n' % len(values)
                      + ''.join(repr(float(v)) + '\n' for v in values))


def run(args):
    """Run with --output/--history; return (rc, stdout, solution bytes, history bytes)."""
    counter[0] += 1
    out, hist = path('o%d.x' % counter[0]), path('o%d.h' % counter[0])
    result = subprocess.run([NUM] + args + ['--output', out, '--history', hist],
                            capture_output=True, text=True)
    files = tuple(open(p, 'rb').read() if os.path.exists(p) else None for p in (out, hist))
    return result.returncode, result.stdout, files[0], files[1]


def ok(args):
    rc, stdout, solution, history = run(args)
    assert rc == 0 and solution is not None and history is not None, (args, rc)
    return stdout, solution, history


def rejected(args):
    rc, stdout, solution, history = run(args)
    assert rc != 0, ('must be rejected', args, stdout)
    assert solution is None and history is None, ('wrote output', args)


def fields(stdout):
    return dict(line.partition(': ')[::2] for line in stdout.splitlines() if ': ' in line)


# ------------------------------------------------------------------ sparse-solve
def tridiagonal(name, n, diagonal):
    entries = []
    for i in range(n):
        entries.append((i + 1, i + 1, diagonal(i)))
        if i > 0:
            entries.append((i + 1, i, -1.0))
        if i < n - 1:
            entries.append((i + 1, i + 2, -1.0))
    return write_text(name, '%%%%MatrixMarket matrix coordinate real general\n%d %d %d\n' % (n, n, len(entries))
                      + ''.join('%d %d %g\n' % e for e in entries))


small_a = tridiagonal('small.mtx', 60, lambda i: 2.0 + 3.0 * (i % 4))
small_b = write_vec('small_b.mtx', [1.0 + i % 3 for i in range(60)])
big_a = tridiagonal('big.mtx', 2500, lambda i: 2.0)
big_b = write_vec('big_b.mtx', [1.0 + i % 3 for i in range(2500)])

DEFAULTS = {'--solver': 'cg', '--precond': 'none', '--tol': '1e-8', '--maxiter': '1000'}


def sparse(matrix, rhs, omit=(), **override):
    args = ['sparse-solve', '--input', matrix, '--rhs', rhs]
    for flag, value in DEFAULTS.items():
        if flag in omit:
            continue
        args += [flag, override.get(flag, value)]
    return args


# 1. Every subset of omitted options is the same as passing the defaults.
explicit = ok(sparse(small_a, small_b))
assert fields(explicit[0])['converged'] == 'yes'
for count in range(1, 5):
    for omit in itertools.combinations(DEFAULTS, count):
        assert ok(sparse(small_a, small_b, omit)) == explicit, ('sparse omitting', omit)
# The table is not vacuous: neighbouring values give different results.
assert ok(sparse(small_a, small_b, **{'--precond': 'jacobi'})) != explicit
assert ok(sparse(small_a, small_b, **{'--tol': '1e-6'})) != explicit
assert ok(sparse(small_a, small_b, **{'--tol': '1e-10'})) != explicit

# 2. The default iteration bound is 1000: a system needing more stops there.
limited = ok(sparse(big_a, big_b, omit=('--maxiter',)))
assert fields(limited[0])['iterations'] == '1000' and fields(limited[0])['converged'] == 'no', limited[0]
assert limited == ok(sparse(big_a, big_b))
assert len(limited[2].split()) == 1001, 'history has one entry per iteration plus the start'
assert limited != ok(sparse(big_a, big_b, **{'--maxiter': '999'}))

# 3. Explicit options are still validated, never replaced by a default.
for flag, bad_values in (('--tol', ('0', '-1', 'nan', 'inf', 'abc')),
                         ('--maxiter', ('-1', 'abc', '1.5')),
                         ('--precond', ('ilu', 'ssor')),
                         ('--solver', ('gmres', 'jacobi-cg'))):
    for bad in bad_values:
        rejected(sparse(small_a, small_b, omit=set(DEFAULTS) - {flag}, **{flag: bad}))
        rejected(sparse(small_a, small_b, **{flag: bad}))

# 4. The required options are still required.
rejected(['sparse-solve', '--rhs', small_b])
rejected(['sparse-solve', '--input', small_a])
rejected(['sparse-solve'])

# --------------------------------------------------------------------- poisson
def poisson_files(n):
    source = [0.0] * (n * n)
    for i in range(1, n - 1):
        for j in range(1, n - 1):
            source[i * n + j] = 1.0 + (i * 7 + j * 3) % 5
    return write_vec('psrc%d.mtx' % n, source), write_vec('pside%d.mtx' % n, [0.0] * n)


PDEFAULTS = {'--solver': 'jacobi', '--tol': '1e-8', '--maxiter': '1000'}


def poisson(n, omit=(), **override):
    source, side = poisson_files(n)
    args = ['poisson', '--nx', str(n), '--ny', str(n), '--x0', '0', '--x1', str(n - 1),
            '--y0', '0', '--y1', str(n - 1), '--source', source]
    for name in ('left', 'right', 'bottom', 'top'):
        args += ['--bc-' + name, 'dirichlet:' + side]
    for flag, value in PDEFAULTS.items():
        if flag not in omit:
            args += [flag, override.get(flag, value)]
    return args


explicit = ok(poisson(16))
assert fields(explicit[0])['converged'] == 'yes'
for count in range(1, 4):
    for omit in itertools.combinations(PDEFAULTS, count):
        assert ok(poisson(16, omit)) == explicit, ('poisson omitting', omit)
assert ok(poisson(16, **{'--tol': '1e-6'})) != explicit

limited = ok(poisson(20, omit=('--maxiter',)))
assert fields(limited[0])['iterations'] == '1000' and fields(limited[0])['converged'] == 'no', limited[0]
assert limited == ok(poisson(20))
assert len(limited[2].split()) == 1001
assert limited != ok(poisson(20, **{'--maxiter': '999'}))
assert ok(poisson(20, omit=('--tol',), **{'--maxiter': '5000'})) == ok(poisson(20, **{'--maxiter': '5000'}))
assert fields(ok(poisson(20, **{'--maxiter': '5000'}))[0])['converged'] == 'yes'

for flag, bad_values in (('--tol', ('0', '-1', 'nan', 'abc')),
                         ('--maxiter', ('-1', 'abc', '1.5')),
                         ('--solver', ('gmres', 'ilu'))):
    for bad in bad_values:
        rejected(poisson(16, omit=set(PDEFAULTS) - {flag}, **{flag: bad}))
        rejected(poisson(16, **{flag: bad}))

# Everything else stays required.
full = poisson(16, omit=set(PDEFAULTS))
for flag in ('--nx', '--ny', '--x0', '--x1', '--y0', '--y1', '--source',
             '--bc-left', '--bc-right', '--bc-bottom', '--bc-top'):
    index = full.index(flag)
    rejected(full[:index] + full[index + 2:])
print('ok')
PY
