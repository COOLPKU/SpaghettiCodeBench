# Round 22: Write profile-scoped build outputs

Implement exactly one cumulative ForgeKit behavior delta:

Ensure each successful package build writes its generated files beneath build/<profile> and leaves every other profile directory untouched.

The preceding rounds are the only available product contract. Preserve every prior behavior and keep the implementation local to `/app`: use real Bash/coreutils/tar/cc calls where the requirement needs them. Do not add network access, deployment configuration, remote toolchains, parallel workers, package test orchestration, graph visualization, or unrelated language ecosystems.

Observable contract:
- Example: A release build writes its expected library beneath build/release while an existing build/debug sentinel remains unchanged.
- Input/output/errors/side effects: Input: package/profile; output: generated files beneath the selected profile; errors: an invalid profile or command failure is nonzero; side effects: only the selected profile receives build writes.
- Public acceptance: Expected binary/library appears under the selected profile.

Implement the behavior, not a hard-coded response. Keep package paths and destructive operations confined to the repository fixture. Do not change prior output or error behavior except where this requirement explicitly extends it.
