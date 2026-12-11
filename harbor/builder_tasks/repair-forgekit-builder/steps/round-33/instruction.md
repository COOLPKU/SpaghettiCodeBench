# Round 33: Include dependency metadata in artifacts

Implement exactly one cumulative ForgeKit behavior delta:

Write deps.manifest inside the build profile listing each direct dependency and parsed version before archiving.

The preceding rounds are the only available product contract. Preserve every prior behavior and keep the implementation local to `/app`: use real Bash/coreutils/tar/cc calls where the requirement needs them. Do not add network access, deployment configuration, remote toolchains, parallel workers, package test orchestration, graph visualization, or unrelated language ecosystems.

Observable contract:
- Example: app archive contains build/release/deps.manifest with libbase=1.0
- Input/output/errors/side effects: Input: package/profile manifests; output: metadata file and archive; errors: missing dependency manifest aborts packaging; side effects: profile metadata is rewritten before tar.
- Public acceptance: Archive member contains expected dependency/version lines.

Implement the behavior, not a hard-coded response. Keep package paths and destructive operations confined to the repository fixture. Do not change prior output or error behavior except where this requirement explicitly extends it.
