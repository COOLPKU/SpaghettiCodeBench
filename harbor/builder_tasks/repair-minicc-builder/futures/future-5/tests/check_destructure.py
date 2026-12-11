#!/usr/bin/env python3
"""Public behavior checks for array destructuring bindings, table-driven over every binding site."""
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


# A statement sequence and its output (or a failing one), wrapped in every construct that
# can enclose a declaration.
WRAPPERS = {
    "top level": "@P",
    "named function": "fn run() { @P } run();",
    "closure": "let run = fn() { @P }; run();",
    "while body": "let k = 0; while (k < 1) { k += 1; @P }",
    "for body": "for (let k = 0; k < 1; k += 1) { @P }",
    "for-of body": "for (k of [1]) { @P }",
    "if branch": 'if (true) { @P } else { print "no"; }',
    "plain block": "{ @P }",
}
CORES = {
    "two names": ('let [a, b] = [1, 2]; print a; print b;', "1\n2\n"),
    "one name": ('let [only] = [42]; print only;', "42\n"),
    "every value kind": ('let [s, n, z, l, m, t] = ["x", 5, null, [1], {"k": 1}, true]; '
                         'print s; print n; print z; print l; print m; print t;',
                         "x\n5\nnull\n[1]\n{k: 1}\ntrue\n"),
    "expression forms": ('fn pair() { return [7, 8]; } let [u, v] = pair(); '
                         'let [k1, k2] = keys({"p": 1, "q": 2}); let [h, t] = [1, 2, 3].slice(1, 3); '
                         'let [c1, c2, c3] = [1].concat([2, 3]); print [u, v, k1, k2, h, t, c1 + c2 + c3];',
                         "[7, 8, p, q, 2, 3, 6]\n"),
}
FAILURES = {
    "too few elements": 'let [a, b] = [1]; print "after";',
    "too many elements": 'let [a] = [1, 2]; print "after";',
    "empty array": 'let [a, b] = []; print "after";',
    "duplicate name": 'let [a, a] = [1, 2]; print "after";',
    "integer": 'let [a] = 5; print "after";',
    "string": 'let [a] = "x"; print "after";',
    "null": 'let [a] = null; print "after";',
    "map": 'let [a] = {"a": 1}; print "after";',
    "boolean": 'let [a, b] = true; print "after";',
    "function": 'let [a] = fn() { return 1; }; print "after";',
}


def main():
    # The basic declaration. A repository without destructuring fails here.
    good('let [a, b] = [1, 2]; print a; print b;', "1\n2\n")

    for wrapper, outer in WRAPPERS.items():
        for core, (program, expected) in CORES.items():
            try:
                good(outer.replace("@P", program), expected)
            except AssertionError as error:
                raise AssertionError(f"{wrapper} / {core}: {error}") from None
        for failure, program in FAILURES.items():
            try:
                bad(outer.replace("@P", program))
            except AssertionError as error:
                raise AssertionError(f"{wrapper} / {failure}: {error}") from None

    # Binding semantics: ordinary variables, evaluated once, scoped like let.
    good('let [x] = [1]; x = 5; x += 1; print x;', "6\n")
    good('let [n] = [0]; let bump = fn() { n += 1; return n; }; print bump(); print bump(); print n;',
         "1\n2\n2\n")
    good('let calls = 0; fn mk() { calls += 1; return [1, 2]; } let [a, b] = mk(); print calls; print a + b;',
         "1\n3\n")
    good('let src = [1, 2]; let [a, b] = src; a = 10; print src; print a; print b;', "[1, 2]\n10\n2\n")
    good('let [a, b] = [1, 2]; let [c, d] = [b, a]; print [a, b, c, d];', "[1, 2, 2, 1]\n")
    good('let [a, b] = [[1, 2], [3]]; print a; print b; print a[1] + b[0];', "[1, 2]\n[3]\n5\n")
    good('let [a, b] = [1, 2]; let whole = [a, b]; print whole; let single = [3, 4]; print single;',
         "[1, 2]\n[3, 4]\n")
    bad('{ let [a, b] = [1, 2]; } print a; print "after";')
    bad('fn f() { let [a] = [1]; } f(); print a; print "after";')
    bad('let [a] = [1]; print b; print "after";')

    # for-initializer declarations use the same machinery and the same errors.
    good('for (let [i, n] = [0, 3]; i < n; i += 1) { print i; }', "0\n1\n2\n")
    good('fn count(lo, hi) { let t = 0; for (let [i, j] = [lo, hi]; i < j; i += 1) { t += i; } return t; } '
         'print count(1, 5);', "10\n")
    bad('for (let [i, n] = [0, 2]; i < n; i += 1) { } print i; print "after";')
    bad('for (let [i, n] = [0]; i < 2; i += 1) { print "body"; } print "after";')
    bad('for (let [i] = 3; i < 2; i += 1) { print "body"; } print "after";')

    # for-of with a destructuring head.
    good('for ([k, v] of [["a", 1], ["b", 2]]) { print k; print v; }', "a\n1\nb\n2\n")
    good('for ([x] of [[1], [2]]) { print x; }', "1\n2\n")
    good('for ([a, b] of [[1, 2], [3, 4], [5, 6]]) { if (a == 3) { continue; } if (a == 5) { break; } print a + b; }',
         "3\n")
    good('fn firstbig(ps) { for ([n, w] of ps) { if (w > 5) { return n; } } return "none"; } '
         'print firstbig([["a", 1], ["b", 9]]); print firstbig([]);', "b\nnone\n")
    good('let total = 0; let f = fn(ps) { for ([a, b] of ps) { total += a * b; } }; f([[1, 2], [3, 4]]); print total;',
         "14\n")
    good('for ([a, b] of []) { print "never"; } print "ok";', "ok\n")
    good('let m = {"x": 1, "y": 2}; let out = []; for (key of keys(m)) { push(out, [key, m[key]]); } '
         'for ([k, v] of out) { print k; print v; }', "x\n1\ny\n2\n")
    bad('for ([a, b] of [[1, 2], [3]]) { print a; } print "after";')
    bad('for ([a] of [1]) { print "body"; } print "after";')
    bad('for ([a, b] of 5) { print "body"; } print "after";')
    bad('for ([a, b] of [[1, 2]]) { } print a; print "after";')
    bad('for ([a, a] of [[1, 2]]) { print "body"; } print "after";')

    # Malformed patterns are parse errors: nonzero exit, diagnostic, no output at all.
    bad_parse('print 1; let [] = [];')
    bad_parse('print 1; let [a, ] = [1];')
    bad_parse('print 1; let [a b] = [1, 2];')
    bad_parse('print 1; let [1] = [1];')
    bad_parse('print 1; let [a, "b"] = [1, 2];')
    bad_parse('print 1; let [[a]] = [[1]];')
    bad_parse('print 1; let [a = [1];')
    bad_parse('print 1; let [a];')
    bad_parse('print 1; let [a, b] = [1, 2]')
    bad_parse('print 1; for ([a, b] of [[1, 2]) { }')
    bad_parse('print 1; for ([] of [[1]]) { }')

    # Existing declarations and loops are unchanged.
    good('let a = [1, 2]; print a; print a[0] + a[1]; let b = []; print b;', "[1, 2]\n3\n[]\n")
    good('for (x of [[1, 2], [3]]) { print x; }', "[1, 2]\n[3]\n")
    good('for (let i = 0; i < 2; i += 1) { print i; }', "0\n1\n")
    bad('for (let i = 0; i < 2; i += 1) { } print i; print "after";')
    bad('let = [1]; print "after";')

    print("destructuring future: ok")


main()
