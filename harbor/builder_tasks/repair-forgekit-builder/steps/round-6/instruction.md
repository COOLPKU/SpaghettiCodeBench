# Round 6: Read direct dependencies

Implement exactly one cumulative ForgeKit behavior delta:

Add ./forge deps NAME to print only the selected manifest's direct dependencies in declared order.

The preceding rounds are the only available product contract. Preserve every prior behavior and keep the implementation local to `/app`: use real Bash/coreutils/tar/cc calls where the requirement needs them. Do not add network access, deployment configuration, remote toolchains, parallel workers, package test orchestration, graph visualization, or unrelated language ecosystems.

Observable contract:
- Example: forge deps app prints libbase then libcrypto when declared as 'libbase, libcrypto'
- Input/output/errors/side effects: Input: package name; output: direct dependency names; errors: unknown package fails; side effects: none.
- Public acceptance: Only direct dependencies are printed, preserving declaration order.

Implement the behavior, not a hard-coded response. Keep package paths and destructive operations confined to the repository fixture. Do not change prior output or error behavior except where this requirement explicitly extends it.
