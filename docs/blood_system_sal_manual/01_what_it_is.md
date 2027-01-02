# What it is

**`hsal` does work on your machine for other apps: it reads files, starts programs, makes containers, and says how the machine is doing.** An app asks for one thing, by name. It does not have to write a script for it.

> **Part of Hero OS.** [Hero OS](https://bloodos.twin.tf/hero-os/) is all our apps together: one place to work for people and agents, on a machine that is yours. `hsal` is one of them.

## Why we made it

An app wants to unpack an archive. Usually somebody writes a line for the shell, the program that runs typed commands. One day a file has a space or a `;` in its name, and the line does something that nobody asked for.

The same happens with each container, account or package. Every app has its own scripts, and each script has to think again about wrong names, about what may be touched, and about work that takes an hour. With `hsal` that is done once, in one place, for all apps.

## What it does

| Ask it to | For instance |
|---|---|
| work with files and archives | read, copy, find, search, pack, unpack |
| run a program | with input, a time limit, and a log |
| look at the machine | processor, memory, disks, processes, ports |
| look after software | packages, build tools, apps of a Hero |
| work with Git | look, commit, merge, fetch, send |
| run containers | on Docker or Podman, with their images and networks |
| manage accounts and disks | accounts of a Hero, snapshots on a Btrfs disk |

There are 347 such calls, which we call methods. [How it works](08_how_it_works.md) lists them by group. It also has a window, **System**, with an overview, your files, the work that runs and the settings: see [First start](02_first_start.md).

## How it fits together

<!-- mdbooklet:image width="100%" align="center" caption="Who asks, what hsal checks, what it works with, and what it keeps" -->
![Services, agents and a window ask hsal, which checks them and then works on your machine](svg/parts.svg)

1. A service asks straight, over a socket: a door for apps on the same machine. All others come through the router, which knows who they are.
2. `hsal` looks who asks. Only this Hero itself and its administrators may.
3. It looks at what is asked. A path must lie in a folder that is allowed.
4. Then it does the work: by itself, with the container engine, or with a tool of your system such as `git`.
5. What must stay is in one file on your disk: changed settings, the log, and work that failed or that you wanted to keep.

## What makes it different

- **No shell between you and your command.** You ask for a program and give a list of arguments. Nothing in an argument is ever more than text, so a `;` in a name does no harm.
- **A link does not lead out.** Links are followed first, and then `hsal` decides whether the place is allowed. See [Security](07_security.md).
- **Long work does not keep you waiting.** You get a number at once. With it you ask how far it is, read its log, or stop it. We call this an operation: see [Operations](05_operations.md).
- **The same calls as our Rust service, `hero_system_sal`.** So it can run beside that one, or take its place with `make take-over`.
- **It needs no database beside it.** It has one SQLite file of its own.

A shell script does better when you need something once, for yourself: you write it in a minute. And `hsal` is not faster in everything. A small call takes about as long as with the Rust service.

## How far it is

State of 31 December 2026.

- **It works:** all 347 methods are written, fourteen of which the Rust service has not. We sent the same requests to the Rust service and to this one, in more than 1,200 cases. None differed, but for a list of differences that we know and name.
- **Tried in containers:** installing and updating apps, packages on Ubuntu, and accounts.
- **Never really run:** work on another machine over SSH, packages on other systems than Ubuntu, and limits on a Btrfs disk, among others.
- **On a Mac** it runs, but containers were not tried there, and some things are for Linux only.
- **Not for production yet.** Blood, the language that it is written in, is young.

The whole list is in [Blood and Rust](09_comparison.md).

## Where to go

| You want to | Read |
|---|---|
| start it, and see the window | [First start](02_first_start.md) |
| copy a call that works | [Recipes](03_recipes.md) |
| look up a command | [The command line](04_commands.md) |
| follow or stop long work | [Operations](05_operations.md) |
| change what is allowed | [Settings](06_settings.md), [Security](07_security.md) |
| know all groups of methods | [How it works](08_how_it_works.md) |
| repair something | [When something is wrong](10_trouble.md) |
