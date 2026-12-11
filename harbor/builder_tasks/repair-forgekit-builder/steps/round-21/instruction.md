# Round 21: Stop after a failed package build

Implement exactly one cumulative ForgeKit behavior delta:

Stop a dependency-first build at the first failed command and do not run downstream packages.

The preceding rounds are the only available product contract. Preserve every prior behavior and keep the implementation local to `/app`: use real Bash/coreutils/tar/cc calls where the requirement needs them. Do not add network access, deployment configuration, remote toolchains, parallel workers, package test orchestration, graph visualization, or unrelated language ecosystems.

Observable contract:
- Example: a failing libbase prevents app's compiler command and exits nonzero
- Input/output/errors/side effects: Input: graph with failing prerequisite; output: failure status; errors: original command diagnostic; side effects: prior successful outputs may remain, downstream outputs are absent.
- Public acceptance: CLI exits nonzero and names the failed package.

Implement the behavior, not a hard-coded response. Keep package paths and destructive operations confined to the repository fixture. Do not change prior output or error behavior except where this requirement explicitly extends it.
