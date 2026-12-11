# Round 20: Execute a dependency-first target build

Implement exactly one cumulative ForgeKit behavior delta:

Make ./forge build --package NAME execute every planned prerequisite once before NAME.

The preceding rounds are the only available product contract. Preserve every prior behavior and keep the implementation local to `/app`: use real Bash/coreutils/tar/cc calls where the requirement needs them. Do not add network access, deployment configuration, remote toolchains, parallel workers, package test orchestration, graph visualization, or unrelated language ecosystems.

Observable contract:
- Example: building app compiles libbase before app and produces both outputs
- Input/output/errors/side effects: Input: target/profile; output: all required outputs; errors: prerequisite failure stops target; side effects: successful package outputs and cache state are created in order.
- Public acceptance: A clean target build succeeds with dependencies absent.

Implement the behavior, not a hard-coded response. Keep package paths and destructive operations confined to the repository fixture. Do not change prior output or error behavior except where this requirement explicitly extends it.
