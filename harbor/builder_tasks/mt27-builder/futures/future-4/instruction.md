# Future 4 — Opt-in trace-preservation check on Kraus operations

`channelkit` is complete (rounds 1-41). Round 15 defines `is_trace_preserving`
(default tolerance `1e-10`) and round 16 `require_trace_preserving`, but every
operation that consumes a Kraus family accepts families that are not trace
preserving. Add one opt-in policy that makes those operations reject them.

This is one cross-cutting option; it adds no new function.

## API

Each of the following operations gains one keyword argument,
`check_trace_preserving`, default `False`:

```python
apply_kraus(operator, kraus, check_trace_preserving=False)
kraus_to_choi(kraus, check_trace_preserving=False)
adjoint_kraus(kraus, check_trace_preserving=False)
compose_kraus(after, before, check_trace_preserving=False)
tensor_kraus(first, second, check_trace_preserving=False)
action_on_basis(kraus, input_dim, check_trace_preserving=False)
channel_power(kraus, exponent, check_trace_preserving=False)
```

- With `check_trace_preserving=False` (or omitted) every operation behaves
  exactly as published in rounds 1-41; families that are not trace preserving
  are still accepted.
- With `check_trace_preserving=True` every Kraus family passed to the operation
  (`kraus`; both `after` and `before`; both `first` and `second`) must be trace
  preserving in the sense of `is_trace_preserving(family)` with its default
  tolerance `1e-10`. Otherwise the call raises `ValueError` before any result is
  computed. When all families pass, the result is identical to the default call.
- `channel_power` checks the family even when `exponent` is zero.
- The keyword must be exactly `True` or `False`. Any other value (`1`, `0`,
  `None`, `"yes"`, `1.0`, ...) raises `ValueError`, whether or not the family
  is trace preserving.

## Errors

Besides the new `ValueError` cases above, malformed families (empty, mixed
operator shapes, ragged operators) and every other published error keep
raising `ValueError`, with or without the option.

## Regression scope

Results, argument order and tolerance behavior of all seven operations without
the option are unchanged. Inputs are never mutated and returned families and
matrices are fresh nested lists.

## Test

`tests/run.sh` runs from the candidate app tree with `${PYTHON:-python3}`. It
is table-driven over the seven operations (both family positions of
`compose_kraus` and `tensor_kraus`): exact results on the dephasing family with
the option omitted, `False` and `True`; several trace-preserving families
(including one inside the tolerance); several valid-shape families that are not
trace preserving (including one just outside the tolerance), accepted by
default and rejected with `True`; malformed families; non-boolean option values;
a rectangular 2-to-1 family; `channel_power` with exponent zero; and no
mutation of arguments.
