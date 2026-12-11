# Round 37: Scope reports by profile

Implement exactly one cumulative ForgeKit behavior delta:

Make ./forge report --profile PROFILE use only that profile's build and cache state.

The preceding rounds are the only available product contract. Preserve every prior behavior and keep the implementation local to `/app`: use real Bash/coreutils/tar/cc calls where the requirement needs them. Do not add network access, deployment configuration, remote toolchains, parallel workers, package test orchestration, graph visualization, or unrelated language ecosystems.

Observable contract:
- Example: release report says cached while debug report says no_cache for the same package
- Input/output/errors/side effects: Input: profile; output: profile-specific report; errors: unsupported profile exits nonzero; side effects: reads only.
- Public acceptance: Changing profile changes only profile-dependent status fields.

Implement the behavior, not a hard-coded response. Keep package paths and destructive operations confined to the repository fixture. Do not change prior output or error behavior except where this requirement explicitly extends it.
