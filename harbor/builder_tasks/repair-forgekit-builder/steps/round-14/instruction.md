# Round 14: Compute transitive impact

Implement exactly one cumulative ForgeKit behavior delta:

Add ./forge impact NAME to print NAME and every reverse-dependent package in build order.

The preceding rounds are the only available product contract. Preserve every prior behavior and keep the implementation local to `/app`: use real Bash/coreutils/tar/cc calls where the requirement needs them. Do not add network access, deployment configuration, remote toolchains, parallel workers, package test orchestration, graph visualization, or unrelated language ecosystems.

Observable contract:
- Example: impact libbase includes libbase, libnet, and app but not an unrelated tool
- Input/output/errors/side effects: Input: package; output: impacted names in topological order; errors: unknown/cycle fails; side effects: none.
- Public acceptance: All and only transitive reverse dependents are printed.

Implement the behavior, not a hard-coded response. Keep package paths and destructive operations confined to the repository fixture. Do not change prior output or error behavior except where this requirement explicitly extends it.
