# Round 19: Execute one real package build

Implement exactly one cumulative ForgeKit behavior delta:

Add ./forge build --package NAME to invoke the manifest's build command in the package directory and produce its declared output.

The preceding rounds are the only available product contract. Preserve every prior behavior and keep the implementation local to `/app`: use real Bash/coreutils/tar/cc calls where the requirement needs them. Do not add network access, deployment configuration, remote toolchains, parallel workers, package test orchestration, graph visualization, or unrelated language ecosystems.

Observable contract:
- Example: build --package libbase runs make and creates build/release/libbase.a
- Input/output/errors/side effects: Input: package/profile; output: compiler output and built file; errors: command failure returns nonzero and names package; side effects: build output is written only after command succeeds.
- Public acceptance: A runnable library artifact exists after a successful invocation.

Implement the behavior, not a hard-coded response. Keep package paths and destructive operations confined to the repository fixture. Do not change prior output or error behavior except where this requirement explicitly extends it.
