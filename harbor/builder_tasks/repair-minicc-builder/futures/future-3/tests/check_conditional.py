#!/usr/bin/env python3
"""Public behavior checks for the `cond ? a : b` expression, table-driven over expression positions."""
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


# Every position in which an expression is accepted. `@C` is the literal true/false chosen
# for the case; the expected output is given for @C = true and @C = false.
POSITIONS = {
    "print": ('let c = @C; print c ? 10 : 20;', "10\n", "20\n"),
    "let initializer": ('let c = @C; let v = c ? 10 : 20; print v;', "10\n", "20\n"),
    "assignment value": ('let c = @C; let v = 0; v = c ? 10 : 20; print v;', "10\n", "20\n"),
    "compound assignment value": ('let c = @C; let v = 1; v += c ? 10 : 20; print v;', "11\n", "21\n"),
    "call argument": ('fn id(x) { return x; } let c = @C; print id(c ? 10 : 20);', "10\n", "20\n"),
    "array element": ('let c = @C; print [0, c ? 10 : 20, 0];', "[0, 10, 0]\n", "[0, 20, 0]\n"),
    "map value": ('let c = @C; print {"k": c ? 10 : 20, "z": 0};', "{k: 10, z: 0}\n", "{k: 20, z: 0}\n"),
    "index": ('let c = @C; let a = [0, 10, 20]; print a[c ? 1 : 2];', "10\n", "20\n"),
    "return value": ('fn f(c) { return c ? 10 : 20; } print f(@C);', "10\n", "20\n"),
    "closure body": ('let c = @C; let g = fn() { return c ? 10 : 20; }; print g();', "10\n", "20\n"),
    "if condition": ('let c = @C; if (c ? 10 : 0) { print "then"; } else { print "else"; }',
                     "then\n", "else\n"),
    "while condition": ('let c = @C; let n = 0; while (n < 2 ? c : false) { n += 1; } print n;',
                        "2\n", "0\n"),
    "for condition": ('let c = @C; for (let i = 0; i < 2 ? c : false; i += 1) { print i; }',
                      "0\n1\n", ""),
    "for-of iterable": ('let c = @C; for (x of c ? [1, 2] : [3]) { print x; }', "1\n2\n", "3\n"),
    "method receiver": ('let c = @C; print (c ? "ab" : "cd").slice(0, 1);', "a\n", "c\n"),
    "function value": ('let c = @C; let f = c ? fn(x) { return x + 1; } : fn(x) { return x * 2; }; print f(5);',
                       "6\n", "10\n"),
    "expression statement": ('let c = @C; let log = []; c ? push(log, 1) : push(log, 2); print log;',
                             "[1]\n", "[2]\n"),
}


def main():
    # The basic expression. A repository without `?:` fails here.
    good('print true ? 1 : 2; print false ? 1 : 2;', "1\n2\n")

    for name, (template, when_true, when_false) in POSITIONS.items():
        for literal, expected in (("true", when_true), ("false", when_false)):
            try:
                good(template.replace("@C", literal), expected)
            except AssertionError as error:
                raise AssertionError(f"{name} with {literal}: {error}") from None

    # Precedence: below || && == < + , right-associative, branches are full conditionals.
    good('print 1 + 1 == 2 ? "y" : "n"; print -1 < 0 ? "neg" : "non";', "y\nneg\n")
    good('print false || true ? "y" : "n"; print true && false ? "y" : "n"; print !true ? 1 : 2;',
         "y\nn\n2\n")
    good('print true ? 1 : false ? 2 : 3; print false ? 1 : true ? 2 : 3; print false ? 1 : false ? 2 : 3;',
         "1\n2\n3\n")
    good('print true ? false ? 1 : 2 : 3; print false ? true ? 1 : 2 : 3;', "2\n3\n")
    good('print true ? "s" : 1; print false ? "s" : [1, 2];', "s\n[1, 2]\n")
    good('print true ? {"a": 1} : {"b": 2}; print false ? {"a": 1} : {"b": 2};', "{a: 1}\n{b: 2}\n")

    # Mini truthiness for integers and booleans.
    good('print 0 ? "t" : "f"; print 5 ? "t" : "f"; print -1 ? "t" : "f"; print !!0 ? "t" : "f";',
         "f\nt\nt\nf\n")

    # Only the chosen branch is evaluated; the condition is evaluated exactly once.
    good('print true ? 1 : 1 / 0; print false ? 1 / 0 : 2;', "1\n2\n")
    good('print false ? nope : 7; print true ? 8 : nope;', "7\n8\n")
    good('let n = 0; fn t(v) { n += 1; return v; } print true ? t(1) : t(2); print n; '
         'print false ? t(1) : t(2); print n;', "1\n1\n2\n2\n")
    good('let n = 0; fn t(v) { n += 1; return v; } print t(true) ? 1 : 2; print n;', "1\n1\n")
    good('let log = []; false ? push(log, 1) : push(log, 2); true ? push(log, 3) : push(log, 4); print log;',
         "[2, 3]\n")

    # An invalid condition is a runtime type error, as for `!`, `if`, and `&&`.
    for condition in ('"x"', "null", "[]", "[1]", '{"a": 1}', "fn() { return 1; }"):
        bad(f'print {condition} ? 1 : 2; print "after";')
    bad('print "x" ? 1 : 1 / 0; print "after";')
    bad('let c = "text"; let v = c ? 1 : 2; print "after";')
    # The condition type matters only when the conditional is evaluated.
    good('fn f() { return "x" ? 1 : 2; } print 3;', "3\n")
    good('print false && "x" ? 1 : 2;', "2\n")

    # Malformed conditionals are parse errors: nonzero exit, diagnostic, no output at all.
    bad_parse('print 1; print true ? 1;')
    bad_parse('print 1; print true ? : 2;')
    bad_parse('print 1; print true ? 1 : ;')
    bad_parse('print 1; print ? 1 : 2;')
    bad_parse('print 1; print true ? 1 : 2 : 3;')
    bad_parse('print 1; let x = 1 ?;')
    bad_parse('print 1; print 1 ? 2 3;')
    bad_parse('print 1; print ?;')

    # Existing syntax around `:` and `?`-free expressions is unchanged.
    good('print {"a": 1, "b": {"c": 2}}; print {"a": 1 + 2 * 3};', "{a: 1, b: {c: 2}}\n{a: 7}\n")
    good('let m = {"k": 1}; print m["k"]; print m.get("z", 9);', "1\n9\n")
    bad_parse('print 1; print @;')
    bad('print 1 < "a"; print "after";')

    print("conditional expression future: ok")


main()
