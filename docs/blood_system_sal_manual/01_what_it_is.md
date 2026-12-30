# What it is

**The machine below a Hero, as calls with a type: files, processes, commands, packages, containers, git and more.**

A service that wants to unpack an archive, start a container or make an account should not have to write a script for it. It asks this one. Every call says what goes in and what comes out, checks which paths it may touch, and leaves a trail. In Hero OS that is `hero_system_sal`, a program in Rust. Blood System SAL does the same work, written in the language Blood. Its program is called `hsal`, its service `blood_system_sal`.

![Who calls it, and what it works on](svg/01_overview.svg)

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
| `install` | 17 | build tools, and Hero programs that are built already |
| `git` | 98 | a whole git client as methods |
| `build` | 6 | build a repo, and fetch what came out |
| `container` | 69 | containers, images, volumes, networks, engines elsewhere, solutions |
| `guest` | 7 | containers that another Hero has on this machine |
| `btrfs` | 10 | subvolumes, snapshots, quotas |
| `op` | 12 | the operations: look, wait, cancel, keep, read their log |
| `log` | 6 | the log of the service |
| `config` | 5 | its settings |

## Three ideas to know

**An operation.** What can take long does not keep you waiting. The call gives an id at once, and the work goes on: with progress, a log, a time limit, and a result at the end. More in [Operations](05_operations.md).

**The path policy.** A caller names a path, and that path must lie in a folder that is allowed. Links are followed before that is decided, so a link does not lead out. More in [Security](07_security.md).

**No shell.** `cmd_exec` starts a program with a list of arguments. Nothing in an argument is ever more than text.

## Where it stands

State of 30 December 2026. **It runs beside the Rust one, with a name, a socket and data of its own.** No Hero depends on it yet. What was compared with Rust, and what was not tested, stands in [Blood and Rust](09_comparison.md).
