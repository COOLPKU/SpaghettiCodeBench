#!/usr/bin/env python3
"""Public behavior checks for default parameter values, table-driven over every call path."""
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


# (prelude defining a callable with signature (a, b = 10), call template). The same
# function is reached through each path by which a Mini function can be invoked.
GO = ('fn go(g, n) { if (n == 0) { return g(); } if (n == 1) { return g(1); } '
      'if (n == 2) { return g(1, 2); } return g(1, 2, 3); } ')
PATHS = {
    "named function": ("fn f(a, b = 10) { return a + b; }", "f({args})"),
    "anonymous function value": ("let f = fn(a, b = 10) { return a + b; };", "f({args})"),
    "function value argument": (GO + "let f = fn(a, b = 10) { return a + b; };", "go(f, {count})"),
    "named function argument": (GO + "fn f(a, b = 10) { return a + b; }", "go(f, {count})"),
    "returned closure": ("fn make() { return fn(a, b = 10) { return a + b; }; }", "make()({args})"),
    "captured default": ("let k = 10; fn f(a, b = k) { return a + b; }", "f({args})"),
}
CALLS = [("", 0, False, None), ("1", 1, True, "11"), ("1, 2", 2, True, "3"), ("1, 2, 3", 3, False, None)]


def main():
    # The basic declaration. A repository without default parameters fails here.
    good('fn f(a, b = 10) { return a + b; } print f(1); print f(1, 2);', "11\n3\n")

    # Every call path honors the omitted default and the arity bounds.
    for name, (prelude, template) in PATHS.items():
        for args, count, accepted, value in CALLS:
            expression = template.format(args=args, count=count)
            source = f'{prelude} print {expression}; print "after";'
            try:
                if accepted:
                    good(source, f"{value}\nafter\n")
                else:
                    bad(source)
            except AssertionError as error:
                raise AssertionError(f"{name}, {count} arguments: {error}") from None

    # Defaults are evaluated at call time, in the callee scope, and only when omitted.
    good('let n = 1; fn f(x = n) { return x; } n = 5; print f(); n = 7; print f(); print f(0);',
         "5\n7\n0\n")
    good('let calls = 0; fn tick() { calls += 1; return calls; } fn f(a = tick()) { return a + a; } '
         'print f(7); print calls; print f(); print f(); print calls;', "14\n0\n2\n4\n2\n")
    good('fn f(a = []) { push(a, 1); return a; } print f(); print f(); print f([9]);',
         "[1]\n[1]\n[9, 1]\n")
    good('fn f(a, b = a + 1, c = a + b) { return [a, b, c]; } print f(1); print f(1, 5); print f(1, 5, 0);',
         "[1, 2, 3]\n[1, 5, 6]\n[1, 5, 0]\n")
    good('fn f(a = 5) { return a; } print f(null); print f();', "null\n5\n")
    good('fn f(s = "x", t = true, n = null, m = {"k": 1}, l = [1, 2]) { return [s, t, n, m, l]; } print f();',
         "[x, true, null, {k: 1}, [1, 2]]\n")
    good('fn f(a = 1) { a = a + 1; return a; } print f(); print f();', "2\n2\n")
    good('fn f(a = 1) {} print f(); print f(2);', "null\nnull\n")
    good('fn sq(x) { return x * x; } fn f(a, b = sq(a)) { return b; } print f(3); print f(3, 1);',
         "9\n1\n")
    good('fn make(base) { return fn(x, step = base) { return x + step; }; } '
         'let add2 = make(2); let add5 = make(5); print add2(1); print add5(1); print add2(1, 10);',
         "3\n6\n11\n")
    good('fn sum(n, acc = 0) { if (n == 0) { return acc; } return sum(n - 1, acc + n); } '
         'print sum(4); print sum(4, 100);', "10\n110\n")
    good('fn fact(n, acc = 1) { if (n <= 1) { return acc; } return fact(n - 1, acc * n); } print fact(5);',
         "120\n")

    # Evaluation order: arguments first, then the omitted defaults from left to right.
    good('let log = []; fn t(x) { push(log, x); return x; } '
         'fn f(a = t("a"), b = t("b")) { return 0; } f(); print log; f(1); print log; f(t("x")); print log;',
         "[a, b]\n[a, b, b]\n[a, b, b, x, b]\n")
    good('let log = []; fn t(x) { push(log, x); return x; } fn f(a, b = t("d")) { return 0; } '
         'f(t("arg")); print log;', "[arg, d]\n")

    # A default that fails is an error only when it is evaluated.
    good('fn f(a = 1 / 0) { return a; } print f(4);', "4\n")
    good('fn f(a = nope) { return 1; } print f(1);', "1\n")
    bad('fn f(a = 1 / 0) { return a; } print f(); print "after";')
    bad('fn f(a = nope) { return 1; } print f(); print "after";')
    bad('fn f(a = []) { return a[3]; } print f(); print "after";')

    # Functions without defaults keep their exact arity; builtins and methods are unchanged.
    good('fn f(a, b) { return a - b; } print f(5, 2);', "3\n")
    bad('fn f(a, b) { return a - b; } print f(5); print "after";')
    bad('fn f(a, b) { return a - b; } print f(5, 2, 1); print "after";')
    bad('let g = fn(a) { return a; }; print g(); print "after";')
    bad('fn f() { return 1; } print f(1); print "after";')
    bad('print len(); print "after";')
    bad('print len([1], [2]); print "after";')
    bad('print "abc".slice(1); print "after";')
    good('print len([1, 2]); print "abcd".slice(1, 3);', "2\nbc\n")

    # A required parameter cannot follow a default; malformed defaults are parse errors.
    bad_parse('print 1; fn f(a = 1, b) { return a; }')
    bad_parse('print 1; let f = fn(a = 1, b) { return a; };')
    bad_parse('print 1; fn f(a = ) { return a; }')
    bad_parse('print 1; fn f(a = 1 b = 2) { return a; }')

    print("default parameters future: ok")


main()
