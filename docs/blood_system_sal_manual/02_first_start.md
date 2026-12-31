# First start & 5-minute walkthrough

**In five minutes you can start `hsal`, open the native System app in Hero Navigator (`hnav`), and inspect host health, disks, files, packages, containers, and Git repositories.**

You need Linux (`x86_64`) or macOS, the `blood_lib` checkout beside this repo, and `hero_proc` + `hero_router` running.

```bash
cd ~/hero/code/blood_system_sal
make setup        # Blood 0.0.28 and shared libraries, when missing
make run          # builds target/hsal, installs ~/hero/bin/hsal, starts under hero_proc
hsal --status     # "running": exit code 0
```

## Minute 1–3: Open the System app in Hero Navigator (`hnav`)

Launch the bundled System happ directly from the checkout (use `--light` for light theme, or omit it for your default theme):

```bash
~/hero/bin/hnav --app ~/hero/code/blood_system_sal/services/hero_system_sal/happs/system_sal
```

The left navigation bar exposes four live workspaces: **Overview**, **Files**, **Operations**, and **Config**. The bottom-left status indicator confirms the host name, platform, and live SAL connection.

### 1. Check CPU, memory, load, and top processes

The **Overview** view opens directly on live host telemetry refreshed every 5 seconds, surfacing any disk or resource warnings at the top above the four headline metric cards and the sortable **Top Processes** table.

<!-- mdbooklet:image width="100%" align="center" caption="System Overview in Hero Navigator (hnav): live CPU, memory, load average, process count, disk alerts, and top processes" -->
![System Overview in hnav](img/01_system_overview.png)

### 2. Inspect volumes and mounted filesystems

Click **Volumes & Disks** to inspect filesystem usage pills and mount details across every mounted volume on the host.

<!-- mdbooklet:image width="100%" align="center" caption="Volumes & Disks tab: per-volume usage status pills and mounted filesystem capacities" -->
![Volumes and Disks view in hnav](img/02_volumes_disks.png)

### 3. Verify host facts and Hero workspace paths

Switch to **Host & Paths** to verify OS version, kernel, CPU model, memory capacity, and every resolved Hero directory (`$PATH_CODE`, `$PATH_VAR`, `$PATH_BIN`, `$PATH_SOCKETS`, logs, and config).

<!-- mdbooklet:image width="100%" align="center" caption="Host & Paths tab: static host facts alongside resolved Hero OS directory roots" -->
![Host and Paths view in hnav](img/03_host_paths.png)

### 4. Browse directories and preview files safely

Open **Files** from the sidebar, enter any allowed path (such as `$PATH_CODE/blood_system_sal`), and click **Go**. Clicking any file loads its metadata (`path_stat`) and content preview (`path_read`) in the right-hand pane while enforcing `path.allow` and `path.deny`.

<!-- mdbooklet:image width="100%" align="center" caption="Files workspace: three-pane directory tree, filterable entry table, and live metadata + file content preview" -->
![Files browser in hnav](img/04_files_browser.png)

## Minute 4–5: Inspect host, disks, packages, containers, and Git via RPC

The service speaks binary RPC on `rpc_bin.sock`. `hero_router call` translates JSON requests into typed binary RPC calls (in Blood router checkouts, the binary may also be invoked as `hrouter`):

```bash
# Host telemetry & mounted disks
hero_router call blood_system_sal system system_stats '{}'
hero_router call blood_system_sal system system_disks '{}'

# Path metadata (with symlink resolution & policy enforcement)
hero_router call blood_system_sal path path_stat '{"req":{"path":"~/hero","follow_symlinks":true}}'

# Detected OS package manager (apt, apk, pacman, or brew)
hero_router call blood_system_sal package package_manager '{}'

# Active container engine socket forwards (use container_list once Docker/Podman is running)
hero_router call blood_system_sal container engine_forward_list '{}'

# Git repository status (branch, ahead/behind, modified & untracked paths)
hero_router call blood_system_sal git status "{\"input\":{\"at\":{\"path\":\"$HOME/hero/code/blood_system_sal\"}}}"
```

Every answer is structured JSON. Policy or validation refusals return a deterministic error code and explanation:

```text
error -32003: /etc is outside the allowed roots
```

## Run your first background operation

Long-running work returns an operation id immediately. Passing `op.wait_ms` waits up to that duration before replying:

```bash
hero_router call blood_system_sal cmd cmd_exec '{"req":{"program":"uname","args":["-a"],"op":{"wait_ms":5000}}}'
```

Then fetch the typed outcome with the matching `_result` method (or inspect its live log in the **Operations** tab of `hnav`):

```bash
hero_router call blood_system_sal cmd cmd_exec_result '{"op_id":"op_..."}'
```

## Tools that it calls

Files, archives, processes, sockets, and streams need no external binaries. For host-managed subsystems, `hsal` invokes standard OS tools and reports `tool_missing` (with the binary name) if one is absent.

| For | It calls |
|---|---|
| `net`: interfaces; HTTP and downloads | `ip`; `curl` |
| `git` | `git` |
| `package` | the OS package manager (`apt`, `apk`, `pacman`, `brew`), with `sudo -n` when non-root |
| `user`, `btrfs` | `useradd`, `usermod`, `btrfs` and related utilities |
| remote host operations | `ssh` |

`container` speaks directly to the Docker or Podman Unix socket without shelling out to a CLI.
