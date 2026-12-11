# Round 2: Collision-safe temporary names for long sources

Replace `temp_table_name` so long source names keep a deterministic SHA-1 digest: `"_sqlitebatch_tmp_" + source[:24] + "_" + sha1(source)[:8]`, exactly 50 characters. Distinct long names that share a prefix produce distinct temporary names.

Preserve all earlier published behavior. Implement this in the product namespace `sqlitebatch`. Use only the Python standard library; do not import the original upstream product.

Examples:
- temp_table_name("t" * 100) == "_sqlitebatch_tmp_" + "t" * 24 + "_" + sha1("t" * 100)[:8]
- Two 100-character names differing only in the last character map to different names.

Errors and side effects:
The existing ValueError contract for empty or non-string sources is preserved.
