# Round 16: Emit dependency levels

Implement exactly one cumulative ForgeKit behavior delta:

Add ./forge plan --levels NAME to print prerequisite packages grouped into dependency levels, with every level sorted and every dependency in a later level than its prerequisite.

The preceding rounds are the only available product contract. Preserve every prior behavior and keep the implementation local to `/app`: use real Bash/coreutils/tar/cc calls where the requirement needs them. Do not add network access, deployment configuration, remote toolchains, parallel workers, package test orchestration, graph visualization, or unrelated language ecosystems.

Observable contract:
- Example: For libbase -> libnet -> app, --levels prints level 0 libbase, level 1 libnet, and level 2 app.
- Input/output/errors/side effects: Input: target and manifest graph; output: ordered level records; errors: unknown/cycle fails; side effects: none.
- Public acceptance: Independent packages share a level while dependent packages occupy later levels.

Implement the behavior, not a hard-coded response. Keep package paths and destructive operations confined to the repository fixture. Do not change prior output or error behavior except where this requirement explicitly extends it.
