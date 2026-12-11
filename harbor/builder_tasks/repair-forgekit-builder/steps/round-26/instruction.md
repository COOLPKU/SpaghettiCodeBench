# Round 26: Invalidate on dependency change

Implement exactly one cumulative ForgeKit behavior delta:

Store and compare transitive dependency hashes so a dependent rebuilds when any prerequisite content changes.

The preceding rounds are the only available product contract. Preserve every prior behavior and keep the implementation local to `/app`: use real Bash/coreutils/tar/cc calls where the requirement needs them. Do not add network access, deployment configuration, remote toolchains, parallel workers, package test orchestration, graph visualization, or unrelated language ecosystems.

Observable contract:
- Example: editing libbase makes app's dependency cache stale and rebuilds app after libbase
- Input/output/errors/side effects: Input: changed transitive dependency; output: affected cache misses; errors: absent dependency hash is a miss; side effects: updated records after successful builds.
- Public acceptance: An unchanged build invokes neither package command; changing libbase then invokes libbase followed by app.

Implement the behavior, not a hard-coded response. Keep package paths and destructive operations confined to the repository fixture. Do not change prior output or error behavior except where this requirement explicitly extends it.
