# Round 5: Inspect one package

Implement exactly one cumulative ForgeKit behavior delta:

Add ./forge show NAME to print the selected package's parsed metadata without printing other packages.

The preceding rounds are the only available product contract. Preserve every prior behavior and keep the implementation local to `/app`: use real Bash/coreutils/tar/cc calls where the requirement needs them. Do not add network access, deployment configuration, remote toolchains, parallel workers, package test orchestration, graph visualization, or unrelated language ecosystems.

Observable contract:
- Example: forge show app prints app metadata and no libbase record
- Input/output/errors/side effects: Input: package name; output: metadata fields; errors: unknown package exits nonzero; side effects: none.
- Public acceptance: Selected package metadata is present and unrelated names are absent; show libbase displays the package fields and the separately scoped [build] command.

Implement the behavior, not a hard-coded response. Keep package paths and destructive operations confined to the repository fixture. Do not change prior output or error behavior except where this requirement explicitly extends it.
