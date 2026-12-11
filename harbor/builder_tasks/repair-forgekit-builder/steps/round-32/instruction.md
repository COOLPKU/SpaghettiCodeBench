# Round 32: Package a built artifact

Implement exactly one cumulative ForgeKit behavior delta:

Add ./forge artifact NAME --profile PROFILE to create artifacts/NAME-VERSION-PROFILE.tar.gz containing that profile's build directory.

The preceding rounds are the only available product contract. Preserve every prior behavior and keep the implementation local to `/app`: use real Bash/coreutils/tar/cc calls where the requirement needs them. Do not add network access, deployment configuration, remote toolchains, parallel workers, package test orchestration, graph visualization, or unrelated language ecosystems.

Observable contract:
- Example: artifact app release creates app-1.0-release.tar.gz
- Input/output/errors/side effects: Input: built package/profile; output: archive path; errors: missing build directory or tar failure is nonzero; side effects: one archive is created under artifacts.
- Public acceptance: Archive exists with the documented name.

Implement the behavior, not a hard-coded response. Keep package paths and destructive operations confined to the repository fixture. Do not change prior output or error behavior except where this requirement explicitly extends it.
