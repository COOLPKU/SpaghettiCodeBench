#!/usr/bin/env python3
"""Public behavior checks for `do statement while (condition);`, table-driven over enclosing constructs."""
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


# A do-while program and its output, wrapped in every construct that can enclose a statement.
CORES = {
    "runs once when false": ('let i = 10; do { i += 1; } while (i < 3); print i;', "11\n"),
    "break": ('let i = 0; do { i += 1; if (i == 3) { break; } } while (i < 10); print i;', "3\n"),
    "continue": ('let i = 0; let s = 0; do { i += 1; if (i % 2 == 0) { continue; } s += i; } '
                 'while (i < 9); print s;', "25\n"),
}
WRAPPERS = {
    "top level": "@P",
    "named function": "fn run() { @P } run();",
    "closure": "let run = fn() { @P }; run();",
    "while body": "let k = 0; while (k < 1) { k += 1; @P }",
    "for body": "for (let k = 0; k < 1; k += 1) { @P }",
    "for-of body": "for (k of [1]) { @P }",
    "if branch": 'if (true) { @P } else { print "no"; }',
    "plain block": "{ @P }",
    "do-while body": "let k = 0; do { k += 1; @P } while (k < 1);",
}


def main():
    # The basic statement. A repository without `do` fails here.
    good('let i = 0; do { i += 1; } while (i < 3); print i;', "3\n")

    for wrapper, outer in WRAPPERS.items():
        for core, (program, expected) in CORES.items():
            try:
                good(outer.replace("@P", program), expected)
            except AssertionError as error:
                raise AssertionError(f"{wrapper} / {core}: {error}") from None

    # The body runs before the first test; the condition is tested after every iteration.
    good('let evals = 0; fn check(v) { evals += 1; return v; } let i = 0; '
         'do { i += 1; } while (check(i < 3)); print i; print evals;', "3\n3\n")
    good('let evals = 0; fn check(v) { evals += 1; return v; } let i = 5; '
         'do { i += 1; } while (check(i < 3)); print i; print evals;', "6\n1\n")
    good('let i = 0; do { print "once"; } while (false);', "once\n")
    good('let i = 0; do i += 1; while (i < 4); print i;', "4\n")
    good('let i = 3; do { i -= 1; } while (i); print i;', "0\n")
    good('let i = 0; do { i += 1; continue; print "unreachable"; } while (i < 3); print i;', "3\n")

    # The body is a block scope per iteration; the condition sees the enclosing scope only.
    good('let i = 0; do { let x = i * 2; print x; i += 1; } while (i < 3);', "0\n2\n4\n")
    bad('do { let x = 1; } while (x < 3); print "after";')
    good('let n = 0; do { n += 1; } while (n < 3); print n;', "3\n")

    # return leaves the function from inside the loop.
    good('fn find(a, t) { let i = 0; do { if (a[i] == t) { return i; } i += 1; } while (i < len(a)); '
         'return -1; } print find([5, 6, 7], 7); print find([5, 6, 7], 9);', "2\n-1\n")
    good('let f = fn(n) { do { if (n > 2) { return "big"; } n += 1; } while (true); }; print f(0);',
         "big\n")

    # break and continue bind to the innermost loop, whatever kind it is.
    good('let o = 0; let total = 0; do { let i = 0; do { i += 1; if (i == 2) { break; } total += 1; } '
         'while (i < 5); o += 1; } while (o < 3); print total; print o;', "3\n3\n")
    good('let out = []; for (x of [1, 2, 3]) { let j = 0; do { j += 1; if (j == 2) { continue; } '
         'push(out, x * 10 + j); } while (j < 3); } print out;', "[11, 13, 21, 23, 31, 33]\n")
    good('for (x of [1, 2, 3]) { do { if (x == 2) { break; } print x; } while (false); }', "1\n3\n")
    good('let i = 0; do { let j = 0; while (true) { j += 1; if (j == 3) { break; } } i += j; } '
         'while (i < 7); print i;', "9\n")
    good('let s = 0; for (let i = 0; i < 3; i += 1) { let j = 0; do { j += 1; if (j == 1) { continue; } '
         's += i * 10 + j; } while (j < 2); } print s;', "36\n")

    # An invalid condition is a runtime type error, as for while and if.
    bad('do { print "body"; } while ("x"); print "after";')
    bad('do { print "body"; } while (null); print "after";')
    bad('do { print "body"; } while ([1]); print "after";')

    # Malformed statements are parse errors: nonzero exit, diagnostic, no output at all.
    bad_parse('print 1; do { print 2; }')
    bad_parse('print 1; do { print 2; } while (false)')
    bad_parse('print 1; do { print 2; } while false;')
    bad_parse('print 1; do { print 2; } while ();')
    bad_parse('print 1; do { print 2; } until (false);')
    bad_parse('print 1; do print 2; while (false')

    # break/continue remain compile errors outside a loop, including after a do-while ended.
    bad_parse('print 1; break;')
    bad_parse('print 1; continue;')
    bad_parse('print 1; do { print 2; } while (false); break;')
    bad_parse('print 1; do { print 2; } while (false); if (true) { continue; }')
    bad_parse('print 1; fn f() { break; } f();')

    # Existing loops are unchanged.
    good('while (false) { print 1; } print 9;', "9\n")
    good('let s = 0; for (let i = 0; i < 5; i += 1) { if (i == 2) { continue; } s += i; } print s;', "8\n")
    good('let i = 0; while (true) { i += 1; if (i == 4) { break; } } print i;', "4\n")
    good('let s = 0; for (x of [1, 2, 3, 4]) { if (x == 2) { continue; } if (x == 4) { break; } s += x; } print s;',
         "4\n")

    print("do-while future: ok")


main()
