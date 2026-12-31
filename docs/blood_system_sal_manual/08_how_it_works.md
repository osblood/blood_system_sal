# How it works

**One program: a server on one socket, with a library below it that knows the machine and nothing of a service.**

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

## Large files

A file is never whole in memory. Archives are read and written in parts of a megabyte, zip too, also beyond 4 GB.

## Tests

| Suite | What it tests |
|---|---|
| `lib/machine/*_tests.blood` in blood_lib | the library, with files in memory |
| `server/*_tests.blood` | the rules of the service |
| `integration_test/` | the running service: commands, each call that this manual shows, streams, locks, builds, subvolumes, a stop, a crash. By hand: `solutions.py` |
| `integration_tests/e2e/` | what changes a whole machine, in containers: releases, packages, accounts |
| `compatibility_test/` | each call to both services, answer against answer |

<!-- mdbooklet:page-break -->
