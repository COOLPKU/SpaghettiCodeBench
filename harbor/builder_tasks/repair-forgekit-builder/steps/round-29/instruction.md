# Round 29: Report cache status

Implement exactly one cumulative ForgeKit behavior delta:

Add ./forge cache status to classify each package/profile as cached, stale src, stale dep NAME, or no_cache.

The preceding rounds are the only available product contract. Preserve every prior behavior and keep the implementation local to `/app`: use real Bash/coreutils/tar/cc calls where the requirement needs them. Do not add network access, deployment configuration, remote toolchains, parallel workers, package test orchestration, graph visualization, or unrelated language ecosystems.

Observable contract:
- Example: status prints no_cache for a fresh package and stale dep libbase after dependency edit
- Input/output/errors/side effects: Input: repository and optional package/profile filters; output: deterministic status rows; errors: invalid filter fails; side effects: reads only.
- Public acceptance: All four status categories have stable text.

Implement the behavior, not a hard-coded response. Keep package paths and destructive operations confined to the repository fixture. Do not change prior output or error behavior except where this requirement explicitly extends it.
