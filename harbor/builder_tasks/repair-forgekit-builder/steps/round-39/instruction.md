# Round 39: Validate one manifest against build rules

Implement exactly one cumulative ForgeKit behavior delta:

Add ./forge validate NAME to check required name/version/type/build command fields, package directory, source directory, and Makefile before building.

The preceding rounds are the only available product contract. Preserve every prior behavior and keep the implementation local to `/app`: use real Bash/coreutils/tar/cc calls where the requirement needs them. Do not add network access, deployment configuration, remote toolchains, parallel workers, package test orchestration, graph visualization, or unrelated language ecosystems.

Observable contract:
- Example: a manifest missing version fails validation with a field-specific error
- Input/output/errors/side effects: Input: package; output: valid status; errors: missing/invalid fields or required files exit nonzero; side effects: no build/cache/artifact writes.
- Public acceptance: Valid fixture passes and invalid fixture identifies the missing rule.

Implement the behavior, not a hard-coded response. Keep package paths and destructive operations confined to the repository fixture. Do not change prior output or error behavior except where this requirement explicitly extends it.
