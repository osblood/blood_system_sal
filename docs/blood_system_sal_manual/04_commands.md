# The command line

**`hsal` alone shows its help. It never starts a server by accident.**

| Command | What it does |
|---|---|
| `hsal --server` | the server, here in the foreground |
| `hsal --start`, `--stop`, `--restart` | under hero_proc, or in `screen` when that does not answer |
| `hsal --status` | does it run? Exit code 0: yes, 3: no |
| `hsal --health` | asks the running service |
| `hsal --logs -n 200 -f` | its last lines, and what follows |
| `hsal --list` | all that runs of this program |
| `hsal --register` | tells hero_proc how to run it, and starts nothing |
| `hsal --delete` | takes it out of hero_proc; its data stays |
| `hsal --version`, `--info`, `--meta` | who it is, and what is in the program |
| `hnav --app services/hero_system_sal/happs/system_sal` | opens the native System Navigator UI (`--light` for light theme) |

`--status`, `--list`, `--health`, `--version` and `--info` also take `--json`. A wrong command ends with 2.

The methods have no commands of their own. Use `hero_router call`, the `hnav` System app, a flow, or a client.

## With make, in the repo

| Command | What it does |
|---|---|
| `make build` | `target/hsal`, quickly |
| `make run` | build, install and restart |
| `make test` | the unit tests |
| `make test-integration` | the running service: its life, streams, a crash |
| `make test-compat` | the same calls to this one and to `hero_system_sal`, and compares |
| `make contract` | takes the schemas of `hero_system_sal` again |
| `make manual` | this book as an HTML ebook in `ebook/` (`hdocs build docs/blood_system_sal_manual` builds PDF + ebook into `~/Downloads/`) |
