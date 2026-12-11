# Round 18: Preview a selected plan

Implement exactly one cumulative ForgeKit behavior delta:

Add ./forge build --dry-run NAME to print the exact package/profile actions without invoking make or cc.

The preceding rounds are the only available product contract. Preserve every prior behavior and keep the implementation local to `/app`: use real Bash/coreutils/tar/cc calls where the requirement needs them. Do not add network access, deployment configuration, remote toolchains, parallel workers, package test orchestration, graph visualization, or unrelated language ecosystems.

Observable contract:
- Example: dry-run app prints prerequisite actions and exits zero while no build directory is created
- Input/output/errors/side effects: Input: target/profile; output: ordered action lines; errors: graph/profile failure; side effects: no compiler, cache, or artifact writes.
- Public acceptance: Plan output lists each action in execution order.

Implement the behavior, not a hard-coded response. Keep package paths and destructive operations confined to the repository fixture. Do not change prior output or error behavior except where this requirement explicitly extends it.
