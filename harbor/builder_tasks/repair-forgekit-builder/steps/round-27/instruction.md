# Round 27: Invalidate one package cache

Implement exactly one cumulative ForgeKit behavior delta:

Add ./forge cache invalidate NAME [--profile PROFILE] to remove only the selected package's cache record(s).

The preceding rounds are the only available product contract. Preserve every prior behavior and keep the implementation local to `/app`: use real Bash/coreutils/tar/cc calls where the requirement needs them. Do not add network access, deployment configuration, remote toolchains, parallel workers, package test orchestration, graph visualization, or unrelated language ecosystems.

Observable contract:
- Example: invalidating app release leaves app debug and libbase release records intact
- Input/output/errors/side effects: Input: package and optional profile; output: confirmation/status; errors: unknown package or unsafe path fails; side effects: selected cache files are removed.
- Public acceptance: Invalidating app release makes its next build run again, while app debug and libbase release remain cache hits.

Implement the behavior, not a hard-coded response. Keep package paths and destructive operations confined to the repository fixture. Do not change prior output or error behavior except where this requirement explicitly extends it.
