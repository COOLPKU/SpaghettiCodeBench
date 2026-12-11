# Round 1: Discover one package with flat metadata

Implement exactly one cumulative ForgeKit behavior delta:

Add ./forge list to discover one fixture package.forge containing flat key=value lines and print its name, version, type, and direct dependency text.

The preceding rounds are the only available product contract. Preserve every prior behavior and keep the implementation local to `/app`: use real Bash/coreutils/tar/cc calls where the requirement needs them. Do not add network access, deployment configuration, remote toolchains, parallel workers, package test orchestration, graph visualization, or unrelated language ecosystems.

Observable contract:
- Example: packages/libbase/package.forge with name=libbase, version=1.0, type=library produces a line containing those values
- Input/output/errors/side effects: Input: one flat manifest path; output: one record on stdout; errors: missing manifest exits nonzero with a diagnostic; side effects: none beyond reads.
- Public acceptance: list output includes the fixture package metadata.

Implement the behavior, not a hard-coded response. Keep package paths and destructive operations confined to the repository fixture. Do not change prior output or error behavior except where this requirement explicitly extends it.
