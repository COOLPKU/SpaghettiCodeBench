# Round 34: Verify archive members

Implement exactly one cumulative ForgeKit behavior delta:

Add ./forge artifact verify PATH to reject a corrupt archive and require the expected build directory and deps.manifest members.

The preceding rounds are the only available product contract. Preserve every prior behavior and keep the implementation local to `/app`: use real Bash/coreutils/tar/cc calls where the requirement needs them. Do not add network access, deployment configuration, remote toolchains, parallel workers, package test orchestration, graph visualization, or unrelated language ecosystems.

Observable contract:
- Example: verify succeeds for a produced archive and fails for a truncated tarball
- Input/output/errors/side effects: Input: archive path; output: verification status; errors: unreadable/corrupt/missing-member archive exits nonzero; side effects: reads only.
- Public acceptance: Valid archive prints verified; corrupt archive prints a diagnostic.

Implement the behavior, not a hard-coded response. Keep package paths and destructive operations confined to the repository fixture. Do not change prior output or error behavior except where this requirement explicitly extends it.
