# What it is

**The machine below a Hero, as calls with a type: files, processes, commands, packages, containers, git and more.**

> **Part of Hero OS.** [Hero OS](https://bloodos.twin.tf/hero-os/) is all our apps together: one place to work for people and agents, on a machine that is yours. `hsal` is one of them.

A service that wants to unpack an archive, start a container or make an account should not have to write a script for it. It asks Blood System SAL. Every call declares its input and output types, checks which paths it may touch, and leaves an auditable trail. In Hero OS that contract is `hero_system_sal` (originally in Rust). Blood System SAL implements the same contract in the Blood language: its binary is `hsal`, its service is `blood_system_sal`, and its native desktop interface runs in Hero Navigator (`hnav`).

<!-- mdbooklet:image width="100%" align="center" caption="Blood System SAL architecture: callers, single SQLite store, and host subsystems" -->
![Who calls it, and what it works on](svg/01_overview.svg)

## Capability map

All 333 RPC methods span 17 operational domains plus `shared` common types (18 OSchema domains in total; full SVG diagrams are rendered at the end of this manual).

```mindmap
# Blood System SAL (18 Domains)
- Host & Telemetry
  - system (14)
  - process (11)
  - net (13)
- Files & Archives
  - path (26)
  - archive (5)
  - btrfs (10)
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
  - container (69)
  - guest (7)
```

<!-- mdbooklet:page-break -->

## What it can do

| Domain | Methods | What it is for |
|---|---|---|
| `path` | 26 | look at files, read, write, copy, move, remove, find, search in them, hash, watch |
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
| `container` | 69 | containers, images, volumes, networks, engines elsewhere, solutions |
| `guest` | 7 | containers that another Hero has on this machine |
| `btrfs` | 10 | subvolumes, snapshots, quotas |
| `op` | 12 | the operations: look, wait, cancel, keep, read their log |
| `log` | 6 | the log of the service |
| `config` | 5 | its settings |
| `shared` | types | shared enums, operation references, progress and error models |

## Three ideas to know

**An operation.** What can take long does not keep you waiting. The call gives an id at once, and the work goes on: with progress, a log, a time limit, and a result at the end. More in [Operations](05_operations.md).

**The path policy.** A caller names a path, and that path must lie in a folder that is allowed. Links are followed before that is decided, so a link does not lead out. More in [Security](07_security.md).

**No shell.** `cmd_exec` starts a program with a list of arguments. Nothing in an argument is ever more than text.

## Where it stands

State of 31 December 2026. **It runs beside the Rust service with a name, socket and SQLite store of its own, or takes over `hero_system_sal` in place via `make take-over`.** What was compared with Rust, and what was not tested yet, stands in [Blood and Rust](09_comparison.md).
