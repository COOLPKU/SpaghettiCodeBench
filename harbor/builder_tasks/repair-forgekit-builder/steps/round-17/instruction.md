# Round 17: Select a build profile

Implement exactly one cumulative ForgeKit behavior delta:

Accept --profile debug|release and pass profile-specific flags to the selected package's real build command.

The preceding rounds are the only available product contract. Preserve every prior behavior and keep the implementation local to `/app`: use real Bash/coreutils/tar/cc calls where the requirement needs them. Do not add network access, deployment configuration, remote toolchains, parallel workers, package test orchestration, graph visualization, or unrelated language ecosystems.

Observable contract:
- Example: debug and release builds use separate build directories and distinct flags
- Input/output/errors/side effects: Input: profile flag; output: profile-specific build result; errors: unsupported profile exits nonzero; side effects: writes only selected profile output.
- Public acceptance: debug build output is under build/debug and release under build/release.

Implement the behavior, not a hard-coded response. Keep package paths and destructive operations confined to the repository fixture. Do not change prior output or error behavior except where this requirement explicitly extends it.
