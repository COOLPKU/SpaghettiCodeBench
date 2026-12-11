# Round 7: Reject missing dependency manifests

Implement exactly one cumulative ForgeKit behavior delta:

Validate every direct dependency name during graph construction and report the owner and unknown dependency.

The preceding rounds are the only available product contract. Preserve every prior behavior and keep the implementation local to `/app`: use real Bash/coreutils/tar/cc calls where the requirement needs them. Do not add network access, deployment configuration, remote toolchains, parallel workers, package test orchestration, graph visualization, or unrelated language ecosystems.

Observable contract:
- Example: app depending on absent libmissing exits nonzero with 'app' and 'libmissing' in stderr
- Input/output/errors/side effects: Input: manifests with an unknown edge; output: no plan; errors: nonzero diagnostic; side effects: no build/cache writes.
- Public acceptance: forge deps app rejects the unknown edge.

Implement the behavior, not a hard-coded response. Keep package paths and destructive operations confined to the repository fixture. Do not change prior output or error behavior except where this requirement explicitly extends it.
