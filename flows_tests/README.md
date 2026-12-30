# `blood_system_sal` Flow Tests

End-to-end hflow test scenarios for `blood_system_sal`, executed on `hero_reflex` via `lab test --hflow`.

## Scenarios

| Scenario | What it proves |
|---|---|
| `system_smoke` | Host metadata (`system_info`), Hero paths, mounted disks, live metrics (`system_now`, `system_stats`, `system_space`), and build-tool inventory (`install_list`, `install_status`). |
| `path_and_archive` | Directory creation, file write/read, SHA-256 hashing, `path_grep`, missing-file refusal, `tar_gz` archive create/list/extract round-trip, and clean teardown. |
| `cmd_and_ops` | `cmd_which`, `cmd_exec` with stdin and stdout verification, non-zero exit code handling (`success = false`), `op_get` + `op_logs` inspection, and missing-program refusal. |
| `git_sandbox` | Isolated git repository init, probe, file write + `commit_create`, `log`, `status`, branch creation/listing, tag creation/listing, and clean teardown. |

## Running

Requires `hsal` and `hero_reflex` running locally:

```bash
# Dry-run: list discovered scenarios and entry flows
lab test --hflow --dry-run

# Run every scenario
lab test --hflow

# Run a single scenario
lab test --hflow --scenario path_and_archive
```
