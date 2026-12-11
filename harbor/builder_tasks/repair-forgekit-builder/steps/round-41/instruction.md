# Round 41: Publish the all-target report only after success

Implement exactly one cumulative ForgeKit behavior delta:

Make ./forge build --all --profile PROFILE execute the complete dependency plan and publish its report only after every package succeeds; on any failure, retain the previous report and do not publish a partial one.

The preceding rounds are the only available product contract. Preserve every prior behavior and keep the implementation local to `/app`: use real Bash/coreutils/tar/cc calls where the requirement needs them. Do not add network access, deployment configuration, remote toolchains, parallel workers, package test orchestration, graph visualization, or unrelated language ecosystems.

Observable contract:
- Example: A successful clean build writes a report listing every package; a later failing package leaves the prior report byte-identical and publishes no partial report.
- Input/output/errors/side effects: Input: repository/profile; output: complete build outputs/cache and a report only on success; errors: any graph/compiler failure is nonzero and preserves the prior report; side effects: real compiler/build outputs and cache updates for attempted packages, but no report replacement on failure.
- Public acceptance: A successful --all run publishes a report, while a forced failure leaves the prior report unchanged and returns nonzero. The R36 report CLI remains a live query; comparisons through that CLI use the same manifest set and build commands before and after the failed build.

Implement the behavior, not a hard-coded response. Keep package paths and destructive operations confined to the repository fixture. Do not change prior output or error behavior except where this requirement explicitly extends it.
