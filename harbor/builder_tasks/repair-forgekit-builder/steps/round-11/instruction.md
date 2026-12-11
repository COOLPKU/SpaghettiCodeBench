# Round 11: Resolve a full build order

Implement exactly one cumulative ForgeKit behavior delta:

Add ./forge plan --all to output every package in topological order, with prerequisites before dependents.

The preceding rounds are the only available product contract. Preserve every prior behavior and keep the implementation local to `/app`: use real Bash/coreutils/tar/cc calls where the requirement needs them. Do not add network access, deployment configuration, remote toolchains, parallel workers, package test orchestration, graph visualization, or unrelated language ecosystems.

Observable contract:
- Example: libbase precedes libnet and app in the plan
- Input/output/errors/side effects: Input: complete manifest graph; output: one ordered package list; errors: invalid edge fails; side effects: none.
- Public acceptance: Every dependency precedes its dependent.

Implement the behavior, not a hard-coded response. Keep package paths and destructive operations confined to the repository fixture. Do not change prior output or error behavior except where this requirement explicitly extends it.
