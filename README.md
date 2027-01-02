# Blood System SAL

**The machine below a Hero, as calls with a type: files, processes, commands, packages, containers, git and more.** It is `hero_system_sal`, written again in the language Blood. The program is `hsal`, the service is `blood_system_sal`.

![Who calls it, and what it works on](docs/blood_system_sal_manual/svg/01_overview.svg)

> **Beside the Rust `hero_system_sal`, or in its place.** `make run` starts it as `blood_system_sal`, with a socket and data of its own. `make take-over` starts it as `hero_system_sal`, also on a Hero that has no Rust one: then `hsal` itself serves under that name. A Rust program and its files stay, and `make give-back` returns to them. Finished operations that Rust kept are not carried over.

## Why one wants it

- A service asks for work on the machine, and writes no scripts.
- Each call checks who asks, and which paths it may touch.
- Long work gives an id at once, with progress, a log, a time limit and a result.
- It has the same contract as the Rust one: 333 methods in 17 domains, and all are written. Fourteen more are only here, for [containers of others](docs/blood_system_sal_manual/03b_heroes_in_containers.md).

## Quick start

Linux or macOS, with [blood_lib](https://forge.ourworld.tf/blood_code/blood_lib) next to this checkout, and hero_proc and hero_router running.

```bash
make setup          # installs Blood 0.0.29 and the libraries, when they are missing
make run            # builds it, installs ~/hero/bin/hsal and starts it
hrouter call blood_system_sal system system_stats '{}'
```

## The commands one needs most

| Command | |
|---|---|
| `hsal --start`, `--stop`, `--restart` | under `hero_proc`, or in `screen` |
| `hsal --status` | exit code 0: it runs, 3: it does not |
| `hsal --logs -n 200 -f` | its last lines, and what follows |
| `make test`, `make test-integration`, `make test-compat` | the units, the running service, the same calls to Rust |

## The manual

| | |
|---|---|
| [What it is](docs/blood_system_sal_manual/01_what_it_is.md) | what it is, why we made it, how it fits together, and how far it is |
| [First start](docs/blood_system_sal_manual/02_first_start.md), [Recipes](docs/blood_system_sal_manual/03_recipes.md) | calls to copy |
| [Operations](docs/blood_system_sal_manual/05_operations.md), [Settings](docs/blood_system_sal_manual/06_settings.md) | long work, and what you can set |
| [Security](docs/blood_system_sal_manual/07_security.md) | who may call, and which paths |
| [How it works](docs/blood_system_sal_manual/08_how_it_works.md) | the folders, a call from start to end, and all domains |
| [Blood and Rust](docs/blood_system_sal_manual/09_comparison.md) | what differs, and what was not tested |

## Licence

Apache 2.0, copyright 2026 Incubaid NV, Belgium: `LICENSE`, `NOTICE`, `THIRD_PARTY.md`.
