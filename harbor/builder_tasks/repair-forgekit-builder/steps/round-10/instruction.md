# Round 10: Compute a transitive dependency closure

Implement exactly one cumulative ForgeKit behavior delta:

Add ./forge deps --all NAME to emit each transitive prerequisite once in dependency-first traversal order.

The preceding rounds are the only available product contract. Preserve every prior behavior and keep the implementation local to `/app`: use real Bash/coreutils/tar/cc calls where the requirement needs them. Do not add network access, deployment configuration, remote toolchains, parallel workers, package test orchestration, graph visualization, or unrelated language ecosystems.

Observable contract:
- Example: app -> libnet -> libbase prints libbase once even when reached by two paths
- Input/output/errors/side effects: Input: target; output: unique transitive names; errors: unknown/cycle fails; side effects: none.
- Public acceptance: Direct and indirect prerequisites appear, with no duplicate names.

Implement the behavior, not a hard-coded response. Keep package paths and destructive operations confined to the repository fixture. Do not change prior output or error behavior except where this requirement explicitly extends it.
