# Round 3: Handle comments and continued values

Implement exactly one cumulative ForgeKit behavior delta:

Ignore blank/comment lines and join backslash-continued manifest values without retaining continuation backslashes.

The preceding rounds are the only available product contract. Preserve every prior behavior and keep the implementation local to `/app`: use real Bash/coreutils/tar/cc calls where the requirement needs them. Do not add network access, deployment configuration, remote toolchains, parallel workers, package test orchestration, graph visualization, or unrelated language ecosystems.

Observable contract:
- Example: deps = libbase, \ then libcrypto yields one dependency value 'libbase, libcrypto'
- Input/output/errors/side effects: Input: comments, blanks, and continued lines; output: one joined value; errors: an unterminated continuation is reported as a parse error; side effects: none.
- Public acceptance: list sees the joined dependency string and ignores comments.

Implement the behavior, not a hard-coded response. Keep package paths and destructive operations confined to the repository fixture. Do not change prior output or error behavior except where this requirement explicitly extends it.
