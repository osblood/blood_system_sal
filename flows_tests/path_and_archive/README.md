# `path_and_archive`

End-to-end filesystem and archive test under `$PATH_VAR/test_sal_hflow_path_archive`:

1. `1_setup_workspace.hflow` — removes any leftover test directory, creates `src/`, and writes two test files.
2. `2_read_hash_grep.hflow` — reads file content, verifies SHA-256 hashing (`path_hash`), searches via `path_grep`, and asserts that reading a nonexistent file fails as expected.
3. `3_archive_roundtrip.hflow` — packs `src/` into a `.tar.gz` archive (`archive_create`), lists entries (`archive_list`), extracts into `out/` (`archive_extract`), and verifies extracted content matches.
4. `90_teardown.hflow` — removes the test directory and asserts it no longer exists.
