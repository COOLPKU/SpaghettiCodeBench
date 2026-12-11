# Round 38: Export a JSON build report

Implement exactly one cumulative ForgeKit behavior delta:

Add ./forge report --json to emit valid JSON containing profile, package rows, cache state, and totals.

The preceding rounds are the only available product contract. Preserve every prior behavior and keep the implementation local to `/app`: use real Bash/coreutils/tar/cc calls where the requirement needs them. Do not add network access, deployment configuration, remote toolchains, parallel workers, package test orchestration, graph visualization, or unrelated language ecosystems.

Observable contract:
- Example: report --json parses as JSON and contains packages array and profile field
- Input/output/errors/side effects: Input: profile/repository; output: valid deterministic JSON; errors: serialization/read failure is nonzero; side effects: none.
- Public acceptance: JSON keys and row values represent the text report state.

Implement the behavior, not a hard-coded response. Keep package paths and destructive operations confined to the repository fixture. Do not change prior output or error behavior except where this requirement explicitly extends it.
