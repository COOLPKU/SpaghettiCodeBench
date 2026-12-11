# Round 40: Diagnose the repository graph and tools

Implement exactly one cumulative ForgeKit behavior delta:

Add ./forge diagnose to validate all manifests, the acyclic graph, and availability of bash, tar, sha256sum, and cc in one deterministic report.

The preceding rounds are the only available product contract. Preserve every prior behavior and keep the implementation local to `/app`: use real Bash/coreutils/tar/cc calls where the requirement needs them. Do not add network access, deployment configuration, remote toolchains, parallel workers, package test orchestration, graph visualization, or unrelated language ecosystems.

Observable contract:
- Example: diagnose reports package count, graph status, and each required tool
- Input/output/errors/side effects: Input: repository and PATH; output: deterministic diagnostics; errors: any failed check returns nonzero; side effects: no build/cache/artifact writes.
- Public acceptance: Healthy fixture reports all checks passed.

Implement the behavior, not a hard-coded response. Keep package paths and destructive operations confined to the repository fixture. Do not change prior output or error behavior except where this requirement explicitly extends it.
