"""Explicit small Match adapter for engineering scores; frozen U2/E are unchanged."""
import ast
from static_source_context import CreationCognitive
from structural_candidates import position

VERSION = 'literal-capture-match-adapter-v1'
RULES = {
    'version': VERSION,
    'dispatch': 'one nested flow contribution for the Match construct; visit its subject',
    'case_body': 'one extra nesting level under dispatch; guarded body adds another level',
    'guard': 'one nested conditional contribution under dispatch, plus ordinary expression contributions',
    'patterns_supported': ['literal constants', 'singletons', 'wildcard/capture/as with supported inner pattern'],
    'patterns_unmeasured': ['class', 'sequence', 'mapping', 'or', 'qualified-value/descriptor patterns'],
    'interpretation': 'source control-flow convention, not full pattern-evaluation complexity or a Sonar equivalence claim',
}


def supported(pattern):
    if isinstance(pattern, ast.MatchSingleton):
        return True
    if isinstance(pattern, ast.MatchValue):
        value = pattern.value
        return isinstance(value, ast.Constant) or (
            isinstance(value, ast.UnaryOp) and isinstance(value.op, (ast.UAdd, ast.USub))
            and isinstance(value.operand, ast.Constant)
            and type(value.operand.value) in (int, float, complex))
    if isinstance(pattern, ast.MatchAs):
        return pattern.pattern is None or supported(pattern.pattern)
    return False


class PatternCognitive(CreationCognitive):
    def visit_Match(self, node):
        self.add(node, 'match-dispatch')
        self.visit(node.subject)
        for case in node.cases:
            if not supported(case.pattern):
                self.unsupported.append({'kind': 'UnsupportedMatchPattern:' + type(case.pattern).__name__,
                                         **position(case.pattern)})
            if case.guard is not None:
                self.nesting += 1
                self.add(case.guard, 'match-case-guard')
                self.visit(case.guard)
                self.nesting -= 1
            self.scan(case.body, 1 + int(case.guard is not None))
