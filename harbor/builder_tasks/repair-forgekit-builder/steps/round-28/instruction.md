# Round 28: Invalidate affected dependents

Implement exactly one cumulative ForgeKit behavior delta:

Add ./forge cache invalidate --impact NAME to remove cache records for NAME and all transitive reverse dependents.

The preceding rounds are the only available product contract. Preserve every prior behavior and keep the implementation local to `/app`: use real Bash/coreutils/tar/cc calls where the requirement needs them. Do not add network access, deployment configuration, remote toolchains, parallel workers, package test orchestration, graph visualization, or unrelated language ecosystems.

Observable contract:
- Example: invalidate --impact libbase removes libbase, libnet, and app records but not an independent package
- Input/output/errors/side effects: Input: package/profile scope; output: removed-record list; errors: graph failure aborts before deletion; side effects: only impacted records are removed.
- Public acceptance: Building app after impact invalidation of libbase reruns libbase and app in dependency order, while an independent package remains cached.

Implement the behavior, not a hard-coded response. Keep package paths and destructive operations confined to the repository fixture. Do not change prior output or error behavior except where this requirement explicitly extends it.
