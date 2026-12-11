# Round 8: Summarize graph shape

Implement exactly one cumulative ForgeKit behavior delta:

Add ./forge graph --stats to report package count, dependency-edge count, root count (packages with no direct dependencies), and leaf count (packages with no reverse dependents) for the manifest graph.

The preceding rounds are the only available product contract. Preserve every prior behavior and keep the implementation local to `/app`: use real Bash/coreutils/tar/cc calls where the requirement needs them. Do not add network access, deployment configuration, remote toolchains, parallel workers, package test orchestration, graph visualization, or unrelated language ecosystems.

Observable contract:
- Example: A three-package chain reports 3 packages, 2 edges, 1 root, and 1 leaf.
- Input/output/errors/side effects: Input: package manifests; output: one deterministic stats record; errors: parse or unknown-edge failure; side effects: none.
- Public acceptance: graph --stats prints the expected four counts for a fixture graph.

Implement the behavior, not a hard-coded response. Keep package paths and destructive operations confined to the repository fixture. Do not change prior output or error behavior except where this requirement explicitly extends it.
