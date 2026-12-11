# Round 2: Scope metadata by manifest section

Implement exactly one cumulative ForgeKit behavior delta:

Extend the flat parser so [package] and [build] headers scope subsequent keys, while preserving the R1 package fields and exposing build.command only from [build].

The preceding rounds are the only available product contract. Preserve every prior behavior and keep the implementation local to `/app`: use real Bash/coreutils/tar/cc calls where the requirement needs them. Do not add network access, deployment configuration, remote toolchains, parallel workers, package test orchestration, graph visualization, or unrelated language ecosystems.

Observable contract:
- Example: [package] name = libbase and [build] command = make produce the package name and a separate build command
- Input/output/errors/side effects: Input: a sectioned manifest using the R1 keys; output: correctly scoped fields; errors: an unknown section is rejected with its name; side effects: no file writes.
- Public acceptance: list reads [package] name/version/type/dependency fields from a sectioned manifest; an unknown section fails with its name. The show command is introduced at R5, not here.

Implement the behavior, not a hard-coded response. Keep package paths and destructive operations confined to the repository fixture. Do not change prior output or error behavior except where this requirement explicitly extends it.
