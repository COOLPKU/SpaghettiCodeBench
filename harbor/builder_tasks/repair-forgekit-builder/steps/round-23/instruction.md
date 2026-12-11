# Round 23: Record content hashes after build

Implement exactly one cumulative ForgeKit behavior delta:

After a successful build, record a SHA256 hash covering sorted package source files, Makefile, and package.forge.

The preceding rounds are the only available product contract. Preserve every prior behavior and keep the implementation local to `/app`: use real Bash/coreutils/tar/cc calls where the requirement needs them. Do not add network access, deployment configuration, remote toolchains, parallel workers, package test orchestration, graph visualization, or unrelated language ecosystems.

Observable contract:
- Example: cache entry contains a stable 64-hex digest for unchanged source
- Input/output/errors/side effects: Input: package files; output: hash record; errors: unreadable source/hash tool failure makes build status nonzero; side effects: cache entry is written only for success.
- Public acceptance: A successful build persists a 64-hex digest, and unchanged package bytes leave the recorded digest identical across repeated builds; no cache-status command is required.

Implement the behavior, not a hard-coded response. Keep package paths and destructive operations confined to the repository fixture. Do not change prior output or error behavior except where this requirement explicitly extends it.
