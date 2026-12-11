#!/usr/bin/env python3
"""Public behavior checks for `const` bindings, table-driven over every assignment path."""
import pathlib
import subprocess
import sys
import tempfile

MINICC = sys.argv[1]


def run(source):
    with tempfile.TemporaryDirectory() as directory:
        case = pathlib.Path(directory) / "case.mini"
        case.write_text(source, encoding="utf-8")
        return subprocess.run([MINICC, str(case)], capture_output=True, text=True,
                              encoding="utf-8", timeout=20)


def good(source, expected):
    result = run(source)
    assert result.returncode == 0, (source, result.returncode, result.stdout, result.stderr)
    assert result.stdout == expected, (source, result.stdout, expected)


def bad(source):
    """A runtime error: nonzero exit, a diagnostic, and nothing executed after the fault."""
    result = run(source)
    assert result.returncode != 0, (source, result.stdout, result.stderr)
    assert result.stderr.strip(), (source, result.stderr)
    assert "after" not in result.stdout, (source, result.stdout)


def bad_parse(source):
    """A front-end error: nonzero exit, a diagnostic, and no program output at all."""
    result = run(source)
    assert result.returncode != 0, (source, result.stdout, result.stderr)
    assert result.stderr.strip(), (source, result.stderr)
    assert result.stdout == "", (source, result.stdout)


OPERATORS = ["=", "+=", "-=", "*=", "/=", "%="]

# Every path through which an existing binding can be rebound.
CONTEXTS = {
    "top level": 'const c = 10; c {op} 2; print "after";',
    "nested block": 'const c = 10; { c {op} 2; } print "after";',
    "executed if branch": 'const c = 10; if (c > 5) { c {op} 2; } else { print "no"; } print "after";',
    "while body": 'const c = 10; let i = 0; while (i < 3) { c {op} 2; i += 1; } print "after";',
    "for step": 'const c = 10; for (let i = 0; i < 3; c {op} 2) { i += 1; } print "after";',
    "for-of body": 'const c = 10; for (x of [1, 2]) { c {op} 2; } print "after";',
    "named function": 'const c = 10; fn f() { c {op} 2; } f(); print "after";',
    "closure value": 'const c = 10; let g = fn() { c {op} 2; }; g(); print "after";',
    "closure argument": 'const c = 10; fn call(f) { return f(); } call(fn() { c {op} 2; }); print "after";',
    "const for-of variable": 'for (const x of [1, 2]) { x {op} 1; } print "after";',
}


def main():
    # The basic declaration. A repository without `const` fails here.
    good('const x = 5; print x;', "5\n")

    # const bindings hold every value kind and read like let bindings.
    good('const n = 7; print n + 1;', "8\n")
    good('const s = "hi"; const b = true; const z = null; print s; print b; print z;',
         "hi\ntrue\nnull\n")
    good('const a = [1, 2]; const m = {"k": 1}; print a; print m;', "[1, 2]\n{k: 1}\n")
    good('const f = fn(x) { return x * 2; }; print f(4);', "8\n")
    good('const a = 2; const b = a * 3; print b;', "6\n")
    good('const n = 2; fn twice() { return n * 2; } print twice();', "4\n")
    good('fn make(v) { const k = v; return fn() { return k; }; } '
         'let f = make(1); let g = make(2); print f(); print g(); print f();', "1\n2\n1\n")
    good('for (let i = 0; i < 3; i += 1) { const sq = i * i; print sq; }', "0\n1\n4\n")

    # Rebinding a const fails at every assignment path and for every operator.
    for name, template in CONTEXTS.items():
        for op in OPERATORS:
            try:
                bad(template.replace("{op}", op))
            except AssertionError as error:
                raise AssertionError(f"{name} with {op}: {error}") from None
    bad('const s = "a"; s += "b"; print "after";')

    # The error occurs when the assignment executes, not when it is parsed.
    good('const c = 1; if (false) { c = 2; } print c;', "1\n")
    good('const c = 1; fn f() { c = 2; } print c;', "1\n")
    good('const c = 1; let g = fn() { c += 1; }; print c;', "1\n")
    good('const c = 1; while (false) { c = 2; } for (x of []) { c = 3; } print c;', "1\n")

    # Only the binding is constant; another binding of the same name stays mutable.
    good('const c = 1; fn f(c) { c = c + 1; return c; } print f(10); print c;', "11\n1\n")
    good('const c = 1; let g = fn(c) { c += 5; return c; }; print g(1); print c;', "6\n1\n")
    good('let n = 1; n = 2; n += 3; print n;', "5\n")
    good('let c = 0; let bump = fn() { c = c + 1; return c; }; print bump(); print bump();', "1\n2\n")

    # Constants bind the name, not the aggregate: elements can still change.
    good('const a = [1, 2]; a[0] = 9; a[1] = a[1] + 5; push(a, 7); print a;', "[9, 7, 7]\n")
    good('const m = {"k": 1}; m["k"] = 2; m["n"] = 3; print m; print delete(m, "k"); print m;',
         "{k: 2, n: 3}\ntrue\n{n: 3}\n")
    good('const g = [[1], [2]]; g[0][0] = 5; g[1][0] = 8; print g;', "[[5], [8]]\n")
    good('let b = [1]; const a = b; b = [2]; print a; print b;', "[1]\n[2]\n")

    # const for-of binding is read-only but otherwise an ordinary loop variable.
    good('let s = 0; for (const x of [1, 2, 3]) { s += x; } print s;', "6\n")
    good('let s = 0; for (const x of [1, 2, 3, 4]) { if (x == 2) { continue; } if (x == 4) { break; } s += x; } print s;',
         "4\n")
    good('fn first(a) { for (const x of a) { return x; } return null; } print first([7, 8]); print first([]);',
         "7\nnull\n")

    # Earlier published errors are unchanged.
    bad('q = 1; print "after";')
    bad('fn f() { zzz = 1; } f(); print "after";')
    bad('const c = 1; print d; print "after";')
    bad_parse('print 1; const x;')
    bad_parse('print 1; const x = ;')
    bad_parse('print 1; const = 1;')
    bad_parse('print 1; const x = 1')

    print("const future: ok")


main()
