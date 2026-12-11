# Round 24: Skip a valid cached build

Implement exactly one cumulative ForgeKit behavior delta:

On a matching profile cache record and unchanged inputs, skip the real build command and report a cache hit.

The preceding rounds are the only available product contract. Preserve every prior behavior and keep the implementation local to `/app`: use real Bash/coreutils/tar/cc calls where the requirement needs them. Do not add network access, deployment configuration, remote toolchains, parallel workers, package test orchestration, graph visualization, or unrelated language ecosystems.

Observable contract:
- Example: second build reports cached and leaves a compiler invocation counter unchanged
- Input/output/errors/side effects: Input: unchanged package/profile; output: success/cache-hit status; errors: malformed cache is a miss, not success; side effects: no build output rewrite on hit.
- Public acceptance: CLI reports the package as cached.

Implement the behavior, not a hard-coded response. Keep package paths and destructive operations confined to the repository fixture. Do not change prior output or error behavior except where this requirement explicitly extends it.
