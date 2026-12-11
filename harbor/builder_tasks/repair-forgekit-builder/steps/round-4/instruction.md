# Round 4: List packages deterministically

Implement exactly one cumulative ForgeKit behavior delta:

Make ./forge list enumerate every directory containing package.forge in lexical package-name order.

The preceding rounds are the only available product contract. Preserve every prior behavior and keep the implementation local to `/app`: use real Bash/coreutils/tar/cc calls where the requirement needs them. Do not add network access, deployment configuration, remote toolchains, parallel workers, package test orchestration, graph visualization, or unrelated language ecosystems.

Observable contract:
- Example: libbase and app are printed in the same order over repeated runs
- Input/output/errors/side effects: Input: packages directory; output: sorted package records; errors: unreadable packages directory exits nonzero; side effects: none.
- Public acceptance: Two package records appear in lexical order.

Implement the behavior, not a hard-coded response. Keep package paths and destructive operations confined to the repository fixture. Do not change prior output or error behavior except where this requirement explicitly extends it.
