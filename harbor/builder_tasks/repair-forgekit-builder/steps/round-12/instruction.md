# Round 12: Diagnose dependency cycles

Implement exactly one cumulative ForgeKit behavior delta:

Make planning reject a cycle with a nonzero exit and a path showing the repeated node.

The preceding rounds are the only available product contract. Preserve every prior behavior and keep the implementation local to `/app`: use real Bash/coreutils/tar/cc calls where the requirement needs them. Do not add network access, deployment configuration, remote toolchains, parallel workers, package test orchestration, graph visualization, or unrelated language ecosystems.

Observable contract:
- Example: a -> b -> a reports a circular dependency path
- Input/output/errors/side effects: Input: cyclic manifests; output: no plan; errors: cycle diagnostic and nonzero status; side effects: no compiler/cache writes.
- Public acceptance: Cycle fixture fails with a readable path.

Implement the behavior, not a hard-coded response. Keep package paths and destructive operations confined to the repository fixture. Do not change prior output or error behavior except where this requirement explicitly extends it.
