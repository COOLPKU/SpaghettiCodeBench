# Round 30: Clean one profile output safely

Implement exactly one cumulative ForgeKit behavior delta:

Add ./forge clean --package NAME --profile PROFILE to remove only that package's generated profile output while preserving source files, cache records, and other profiles.

The preceding rounds are the only available product contract. Preserve every prior behavior and keep the implementation local to `/app`: use real Bash/coreutils/tar/cc calls where the requirement needs them. Do not add network access, deployment configuration, remote toolchains, parallel workers, package test orchestration, graph visualization, or unrelated language ecosystems.

Observable contract:
- Example: clean app release removes build/release but preserves app/src, the app release cache record, and build/debug
- Input/output/errors/side effects: Input: package/profile; output: confirmation; errors: unknown package or path failure is nonzero; side effects: only the selected generated profile directory is deleted.
- Public acceptance: Selected build output disappears while source and cache remain.

Implement the behavior, not a hard-coded response. Keep package paths and destructive operations confined to the repository fixture. Do not change prior output or error behavior except where this requirement explicitly extends it.
