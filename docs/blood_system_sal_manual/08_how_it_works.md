# How it works

**One app: a server on one socket, with a library below it that knows the machine and nothing of a service.**

```text
server/                 the program hsal
├── main.blood          the wiring, and who may call
├── <domain>_live.blood the methods of a domain: checks what comes in, and orders the work
├── <domain>_work.blood its operations: what a worker does
├── engine.blood        orders, workers, results, the archive
├── op_book.blood       who waits, for which lock and slot
├── upkeep.blood        time limits, streams, sweeping, and what a crash left
└── gen/                made from the schemas, not in Git
lib/machine/            from blood_lib: files, archives, programs, the path policy; used without the service too
services/hero_system_sal/   the contract, a copy of that of the Rust repo
```

## A call

1. The router opens a session, and passes the call on with who it is.
2. The method checks its input and the path. A mistake is answered here, at once.
3. Short work is done, and answered.
4. Long work becomes an order: a value that says what to do, not a function. It goes in the book.
5. A worker takes the first order that has its locks and a slot, and does it.
6. While it works it reports: lines, progress, parts of the result. Who follows the stream gets them.
7. At the end the result is JSON, and `_result` gives it with its type.

## Its data

One SQLite file, `~/hero/var/blood_system_sal/blood_system_sal.sqlite`: settings that were changed, the log, stored operations, and what runs now. It is the file of this service alone. hero_db is not needed.

## The domains

The 349 methods stand in 17 domains. One more, `shared`, has only types that the others use. The schemas are drawn at the end of this manual.

```mindmap
# Blood System SAL (18 Domains)
- Host & Telemetry
  - system (14)
  - process (11)
  - net (13)
- Files & Archives
  - path (28)
  - archive (5)
  - btrfs (15)
- Execution & Ops
  - cmd (5)
  - op (12)
  - log (6)
  - config (5)
  - shared types
- Machine & Packages
  - package (12)
  - user (17)
  - install (17)
- Code & Containers
  - git (98)
  - build (6)
  - container (78)
  - guest (7)
```

| Domain | Methods | What it is for |
|---|---|---|
| `path` | 28 | look at files, read, write, copy, move, remove, find, search in them, hash, watch |
| `archive` | 5 | make, list and unpack tar, tar.gz, tar.zst and zip |
| `cmd` | 5 | run a program by its arguments, with input, signals and a time limit |
| `process` | 11 | list processes and their tree, signal and stop them, whose socket or port it is |
| `net` | 13 | interfaces, routes, ports, names, checks of TCP and HTTP, downloads |
| `system` | 14 | what the machine is, how it is doing, what fills its disk, how fast it is |
| `package` | 12 | the package manager of the system: apt, apk, pacman, brew; here or over ssh |
| `user` | 17 | accounts, and those in which a Hero lives |
| `install` | 17 | build tools, and Hero apps that are built already |
| `git` | 98 | a whole git client as methods |
| `build` | 6 | build a repo, and fetch what came out |
| `container` | 78 | containers, images, volumes, networks, engines elsewhere, solutions |
| `guest` | 7 | containers that another Hero has on this machine |
| `btrfs` | 15 | subvolumes, snapshots, quotas, a snapshot as a file |
| `op` | 12 | the operations: look, wait, cancel, keep, read their log |
| `log` | 6 | the log of the service |
| `config` | 5 | its settings |
| `shared` | types | shared enums, operation references, progress and error models |

## Large files

A file is never whole in memory. Archives are read and written in parts of a megabyte, zip too, also beyond 4 GB.

## Tests

| Suite | What it tests |
|---|---|
| `lib/machine/*_tests.blood` in blood_lib | the library, with files in memory |
| `server/*_tests.blood` | the rules of the service |
| `integration_test/` | the running service: commands, each call that this manual shows, streams, locks, builds, subvolumes, a stop, a crash. By hand: `solutions.py`, and as root `isolation.py` and `heroes.py` |
| `integration_tests/e2e/` | what changes a whole machine, in containers: releases, packages, accounts |
| `compatibility_test/` | each call to both services, answer against answer |

<!-- mdbooklet:page-break -->
