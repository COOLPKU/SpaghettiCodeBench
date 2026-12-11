# Round 9: Print a dependency tree

Implement exactly one cumulative ForgeKit behavior delta:

Add ./forge tree NAME to print NAME and recursively indented direct dependencies.

The preceding rounds are the only available product contract. Preserve every prior behavior and keep the implementation local to `/app`: use real Bash/coreutils/tar/cc calls where the requirement needs them. Do not add network access, deployment configuration, remote toolchains, parallel workers, package test orchestration, graph visualization, or unrelated language ecosystems.

Observable contract:
- Example: tree app prints app, then two-space-indented prerequisites
- Input/output/errors/side effects: Input: package name; output: deterministic indented tree; errors: unknown/cyclic graph fails; side effects: none.
- Public acceptance: Indentation reflects one level per dependency edge.

Implement the behavior, not a hard-coded response. Keep package paths and destructive operations confined to the repository fixture. Do not change prior output or error behavior except where this requirement explicitly extends it.
