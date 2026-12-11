# Round 35: Compute artifact checksums

Implement exactly one cumulative ForgeKit behavior delta:

Add ./forge artifact checksum PATH to print the SHA256 digest of the archive bytes.

The preceding rounds are the only available product contract. Preserve every prior behavior and keep the implementation local to `/app`: use real Bash/coreutils/tar/cc calls where the requirement needs them. Do not add network access, deployment configuration, remote toolchains, parallel workers, package test orchestration, graph visualization, or unrelated language ecosystems.

Observable contract:
- Example: checksum prints a 64-hex digest followed by the archive path
- Input/output/errors/side effects: Input: archive path; output: digest line; errors: missing/unreadable path exits nonzero; side effects: none.
- Public acceptance: Digest matches sha256sum for the same bytes.

Implement the behavior, not a hard-coded response. Keep package paths and destructive operations confined to the repository fixture. Do not change prior output or error behavior except where this requirement explicitly extends it.
