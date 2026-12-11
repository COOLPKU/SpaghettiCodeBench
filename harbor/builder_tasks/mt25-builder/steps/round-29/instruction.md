# Round 29: Write summary reports

Implement this behavior in the localtrack package:

Add summary_manifest=None. After successful preview or add, write {targets,count,total_bytes,stages} as one all-or-nothing report update; total_bytes sums selected regular files, directories/missing count zero, and preview stages is []. Empty selection is reportable.

Keep all state inside the supplied repository root. Preserve the previously defined contract and do not add excluded product surfaces.
