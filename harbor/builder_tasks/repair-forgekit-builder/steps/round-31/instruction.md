# Round 31: Clean all package build outputs

Implement exactly one cumulative ForgeKit behavior delta:

Add ./forge clean --all to remove every package build directory while preserving manifests, source files, cache records, artifacts, reports, and unrelated files.

The preceding rounds are the only available product contract. Preserve every prior behavior and keep the implementation local to `/app`: use real Bash/coreutils/tar/cc calls where the requirement needs them. Do not add network access, deployment configuration, remote toolchains, parallel workers, package test orchestration, graph visualization, or unrelated language ecosystems.

Observable contract:
- Example: clean --all removes every package build directory but leaves package.forge, src files, .forge_cache, artifacts, and reports
- Input/output/errors/side effects: Input: repository root; output: confirmation; errors: unsafe root or deletion failure is nonzero; side effects: only declared package build directories are removed.
- Public acceptance: Subsequent package output checks show no build directories while source remains readable.

Implement the behavior, not a hard-coded response. Keep package paths and destructive operations confined to the repository fixture. Do not change prior output or error behavior except where this requirement explicitly extends it.
