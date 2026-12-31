# Operations

**What can take long is an operation: you get its id at once, and the work goes on without you.**

<!-- mdbooklet:image width="100%" align="center" caption="Lifecycle of an asynchronous Blood System SAL operation from queue to memory and SQLite archive" -->
![The life of an operation](svg/02_operation.svg)

Such a method has a second one beside it, with `_result` at its end. The first starts the work, the second gives what came out.

## Inspecting operations in Hero Navigator

In the System Navigator app (`hnav`), the **Operations** workspace shows live running, queued, finished, and archive-pending counts, lets you filter or cancel active operations, and opens a searchable structured log viewer whenever you select an operation row.

<!-- mdbooklet:image width="100%" align="center" caption="Operations workspace in hnav: live operation table with selected cmd.cmd_exec job and structured Operation Logs viewer" -->
![Operations view and structured log viewer in hnav](img/05_operations.png)

## How to start one

Each has a field `op`, and all in it is optional:

| Field | Meaning |
|---|---|
| `wait_ms` | wait so long for the end before the call answers |
| `title`, `tags` | to find it again |
| `keep` | store it, with its log and result, also when all goes well |
| `timeout_ms` | after this it is cancelled |
| `retention_s` | how long it stays in memory after its end |

## What happens to it

| State | Meaning |
|---|---|
| `queued` | it waits for a slot of its domain, or for a lock |
| `running` | it works. `op_logs` and the stream show what it says |
| `cancelling` | somebody called `op_cancel`, or its time is over |
| `succeeded`, `failed`, `cancelled` | over |

- **Locks.** Two operations that change the same path, repo, account or container never run at once. The second one waits, and keeps its place.
- **Slots.** Each domain runs so many at a time: `concurrency.*` in the [settings](06_settings.md).
- **Cancel.** The programs of an operation get SIGTERM, and after `exec.kill_grace_ms` SIGKILL: the whole group, so nothing stays behind.

## What stays

After its end an operation stays in memory for 5 minutes, or for an hour when it failed. One that failed, and one with `keep`, is also stored on the disk with its log. `op_archive_find` searches there, `op_archive_get` gives one, and `op_prune` deletes old ones.

**A command that ends with an error code is no failure of the operation:** the operation did its work, and the exit code is in the result.

## When the service stops or falls over

Its programs are stopped too. At the next start each operation that was cut off is stored as `failed`, with the error `interrupted` and the log up to then. Nothing is started again by itself: only you know whether that is safe.

<!-- mdbooklet:avoid-break-start -->

## Errors

| Code | Word | Meaning |
|---|---|---|
| -32602 | `invalid_input` | the request itself is wrong |
| -32004 | `not_found` | what you name is not there |
| -32009 | `already_exists`, `conflict` | it is there already, or something else is in the way |
| -32003 | `forbidden`, `path_denied` | the system does not let us, or the path policy does not let you |
| -32012 | `dependency_unavailable` | another service, or the network, does not answer |
| -32603 | `internal` | something that should not happen |

The words tell more than the numbers. In an operation they stand in `error.code`, with also `tool_missing`, `process_failed`, `timeout`, `cancelled` and `interrupted`.

<!-- mdbooklet:avoid-break-end -->

<!-- mdbooklet:page-break -->
