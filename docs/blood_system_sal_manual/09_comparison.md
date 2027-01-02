# Blood and Rust

**All 333 methods of the contract are written, and fourteen that only we have ([Heroes in containers](03b_heroes_in_containers.md)). What was compared with Rust, what ran in containers of its own, and what never ran, stands below.**

"Compared" is: the same calls go to the Rust service and to this one, both on this Hero, and the answers are put side by side by `compatibility_test/run.sh`. Times, ids and process numbers are left out, for they differ by nature.

## In numbers

State of 31 December 2026.

| Part | Cases | Diff | What was compared |
|---|---|---|---|
| `cmd`, `op`, `log`, `config` | 61 | 0 | commands with input, limits, cancel, logs, settings |
| `path` | 62 | 0 | reading, writing, copies, links, search, sums, refusals |
| `process` | 31 | 0 | lists, trees, signals, sockets, ports |
| `net` | 46 | 0 | interfaces, checks, waiting, downloads |
| `archive` | 37 | 0 | all formats, each opened by the other, and harmful archives |
| `system` | 24 | 0 | what the machine is, disks, space |
| `package` | 43 | 0 | what is installed, search, refusals |
| `install` | 47 | 0 | tools, builds of the farm, refusals |
| `user` | 44 | 0 | what is there, repairs that are not done, refusals |
| `btrfs` | 38 | 0 | what is there, refusals |
| `container` | 61 | 0 | containers, images, volumes, networks, files, clones, on Podman and on Docker |
| `git` | 720 | 0 | each on its own copy of a repository, which is compared too |
| `guest`, `build`, solutions, and the rest | 51 | 0 | what is there, and refusals |

Some differences are known. The test names each of them with its reason, and does not count it.

## Tried in containers

Some methods change a whole machine, or replace programs that run. Those ran in containers, and there is a test for each.

| What | Test |
|---|---|
| `release_install`, `release_update`, `release_update_all`, `release_remove`: also a build that does not start, and the way back | `lab test --hflow --scenario releases` |
| packages: index, install, update, remove, on Ubuntu | `lab test --hflow --scenario machine` |
| accounts: prepare the machine, make, limits, repair, reset, delete | the same |
| taking the name `hero_system_sal` on a Hero without the Rust app | the same |
| `build_run`: real builds of a small Rust repo | `integration_test/builds.py` |
| `solution_build` and its stages, start, export, import, and a build that is stopped | `integration_test/solutions.py`, by hand: the first time takes ten minutes |
| subvolumes and snapshots of btrfs | `integration_test/subvolumes.py`, on the disk of this Hero |

An image was also sent to a registry and fetched again, once, by hand.

## What the builds need

- **`build_run` and the solutions call the Rust `lab`.** On a Hero where `lab` is ours, that is `lab_rust`.
- `lab` does not send a build made here to the pool. With `pool: true` you get a warning, not an error.
- A solutions build needs `FORGE_TOKEN` in the settings, since the repos are private. Only the steps that fetch a repo get it, while they run. That no image has it is part of the test.

## Written, and never run

**That these work is not proven.** The commands that they would give are tested, and what they refuse is compared.

- a build of the solutions with `compile`, `production`, a push, or more than the core services
- `release_install` with the real build farm, and the handing on of builds to other Heroes
- the network of an account, and accounts on a machine with systemd: in the container the test made the cgroup itself
- packages on anything but Ubuntu; the build tools of `install_run`
- quotas of btrfs: they are of the whole disk
- everything over ssh: packages elsewhere, engines elsewhere and their tunnels
- guests; `prune` of containers and images
- `system_free` on real folders, and the parts of the benchmark for disk and network
- `git` with a remote over https or ssh that really answers: only remotes on the same disk were used
- on Docker: solutions and releases. The 61 container cases of the comparison ran there too, with Docker 29, and were the same

## On macOS

It runs there, and was compared with the Rust service on a Mac with Apple silicon. What /proc says on Linux comes from the library `mac_proc` of blood_lib.

- Of processes of another account it knows the name, the parent, the owner and the start; processor time, memory and files are 0 or not there.
- Sockets and listeners are those of our own account. Whether a port is free is also tried, so that is right for all.
- Btrfs, and Hero users of their own (`user_create` and the like), are refused as Linux only. Rust tried the last.
- `net_routes` works. In Rust it is Linux only.
- There are no temperatures and no figures of the graphics chip; `missing` says so.
- Containers were not tried: this Mac had no engine.

## What is different

| | Rust | Blood |
|---|---|---|
| Where it stores things | `hero_db` | one SQLite file of its own, so it needs no other service |
| Lines of the log | also go to `hero_logger` | stay in its own log |
| HTTP and downloads | built in | `curl`. The words of an error differ, the code does not |
| A search in a place that is not there | finds nothing | `not_found` |
| Pipes and devices in an archive | made | left out, with a warning |
| Addresses of an interface | without those of the link | with them, as `link` |
| `system_free` | every build folder with the mark | only below the builds, the caches and the temp folder |
| A signal to hero_proc in Blood, `hproc` | allowed | refused, as for the Rust one |
| `solution_start` of a box that is there, on Podman | takes it for one of another image, and replaces it with all that is in it | keeps it, unless you ask for `reset` |
| A build of the solutions | fails at the first private repo | has the key for the Forge while it fetches |
| `btrfs_subvolume_create` and `btrfs_snapshot` | only right below a mount point | in any folder on btrfs |
| `path_watch` | tells of a rename, and of reading | tells of made, changed and removed |

In `git`:

| | Rust | Blood |
|---|---|---|
| What does the work | a library in the program | the program `git` |
| A push to a folder on this disk whose hook refuses | goes through: no hook runs | refused, as git does |
| Checkout of a branch that another work tree has | refused, with files changed already | refused, and nothing changed |
| A new name for the current branch | the log of HEAD loses its last line | the log stays whole |
| A filter program that the settings of a repo name | does not run | runs. So work only in repos that you trust |

The screens in `services/hero_system_sal/happs2` are those of the Rust repo. They call `hero_system_sal`, so they show that service and not this one.

## Speed

Middle times in milliseconds, each measured several times, by turns, through hero_router. A Hero on 30 December 2026; `compatibility_test/speed.py` measures it again.

| Work | Rust | Blood |
|---|---|---|
| one small call, `path_exists` | 6.6 | 7.3 |
| a command, `true` | 14.5 | 16.7 |
| all processes | 105 | 20 |
| find by name in 3,000 files | 24 | 22 |
| search in 3,000 files | 77 | 36 |
| sha256 of 256 MB | 160 | 173 |
| tar.gz of 3,000 files | 69 | 68 |
| tar.zst of 256 MB | 413 | 395 |

```chart
type   = "bar"
title  = "Median Call Latency: Rust vs Blood (ms, lower is faster)"
height = 360
x      = ["path_exists", "cmd true", "process_list", "path_find", "path_grep", "sha256 256M", "tar.gz 3k", "tar.zst 256M"]

[[series]]
name = "Rust (hero_system_sal)"
data = [6.6, 14.5, 105.0, 24.0, 77.0, 160.0, 69.0, 413.0]

[[series]]
name = "Blood (hsal)"
data = [7.3, 16.7, 20.0, 22.0, 36.0, 173.0, 68.0, 395.0]
```

Neither is faster in all cases: of the 7 ms on a small call, most is the router and client startup. The Blood binary (`hsal`) is 15 MB.

<!-- mdbooklet:page-break -->
