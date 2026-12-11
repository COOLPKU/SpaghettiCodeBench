# Round 25: Invalidate on own-source change

Implement exactly one cumulative ForgeKit behavior delta:

Treat a package cache as stale when any hashed source, Makefile, or package.forge byte changes.

The preceding rounds are the only available product contract. Preserve every prior behavior and keep the implementation local to `/app`: use real Bash/coreutils/tar/cc calls where the requirement needs them. Do not add network access, deployment configuration, remote toolchains, parallel workers, package test orchestration, graph visualization, or unrelated language ecosystems.

Observable contract:
- Example: editing libbase/src/base.c causes the next build to invoke cc again
- Input/output/errors/side effects: Input: changed own file; output: stale/miss then rebuilt output; errors: rebuild failure propagates; side effects: cache record is replaced after success.
- Public acceptance: Changing source causes the next build to perform work rather than use the old cache record.

Implement the behavior, not a hard-coded response. Keep package paths and destructive operations confined to the repository fixture. Do not change prior output or error behavior except where this requirement explicitly extends it.
