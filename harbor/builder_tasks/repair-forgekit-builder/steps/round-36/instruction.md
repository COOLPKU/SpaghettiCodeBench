# Round 36: Emit a deterministic text build report

Implement exactly one cumulative ForgeKit behavior delta:

Add ./forge report to print one deterministic row per package containing version, type, build status, and cache status.

The preceding rounds are the only available product contract. Preserve every prior behavior and keep the implementation local to `/app`: use real Bash/coreutils/tar/cc calls where the requirement needs them. Do not add network access, deployment configuration, remote toolchains, parallel workers, package test orchestration, graph visualization, or unrelated language ecosystems.

Observable contract:
- Example: report includes package/version/type/status/cached columns with one row for every package
- Input/output/errors/side effects: Input: repository/profile; output: text rows; errors: invalid profile fails; side effects: reads only.
- Public acceptance: Report has a stable header and one row per package.

Implement the behavior, not a hard-coded response. Keep package paths and destructive operations confined to the repository fixture. Do not change prior output or error behavior except where this requirement explicitly extends it.
