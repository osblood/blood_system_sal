# `git_sandbox`

End-to-end test for the in-process `git` domain inside an isolated repository under `$PATH_VAR/test_sal_hflow_git_sandbox`:

1. `1_init_repo.hflow` — removes any leftover sandbox, initializes a fresh git repo (`git.repo_init`), and verifies `git.repo_probe`.
2. `2_commit_and_log.hflow` — writes a file via `path_write`, commits it (`git.commit_create` with `stage='all'`), and verifies `git.log` and clean `git.status`.
3. `3_branch_and_tag.hflow` — creates a branch (`git.branch_create`), verifies `git.branch_list`, creates an annotated tag (`git.tag_create`), and verifies `git.tag_list`.
4. `90_teardown.hflow` — removes the sandbox directory and asserts it no longer exists.
