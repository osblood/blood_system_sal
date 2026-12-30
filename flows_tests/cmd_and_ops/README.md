# `cmd_and_ops`

End-to-end test for `cmd` and `op` domains:

1. `1_which_and_exec.hflow` — resolves `sh` with `cmd_which`, executes an argv command with stdin via `cmd_exec`, waits on the op, and asserts `success == true`, `exit_code == 0`, and expected stdout.
2. `2_nonzero_and_logs.hflow` — executes a command exiting with code 7, verifies the op succeeds with `success == false` and `exit_code == 7`, and inspects `op_get` and `op_logs`.
3. `3_missing_program_refusal.hflow` — proves `cmd_which` fails on a nonexistent binary.
