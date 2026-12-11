# Round 1: Track one local file

Implement this behavior in the localtrack package:

Implement Tracker(root).add(targets) for one existing regular file. Return one stage record with repository-relative path and lowercase SHA-256; write a JSON stage under .track/stages and the file bytes under .track/cache/<digest>.

Keep all state inside the supplied repository root. Preserve the previously defined contract and do not add excluded product surfaces.
