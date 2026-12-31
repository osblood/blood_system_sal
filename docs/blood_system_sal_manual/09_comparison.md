# Blood and Rust

**Of the 333 methods, 325 are written. The other eight refuse the call, and say so. What was compared with Rust, and what never ran, stands below.**

"Compared" is: the same calls go to the Rust service and to this one, both on this Hero, and the answers are put side by side by `compatibility_test/run.sh`. Times, ids and process numbers are left out, for they differ by nature.

## In numbers

State of 30 December 2026.

| Part | Cases | Differ | What was compared |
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
| `container` | 61 | 0 | containers, images, volumes, networks, files, clones, on Podman |
| `git` | 720 | 0 | each on its own copy of a repository, which is compared too |
| `guest`, `build`, and the rest | 44 | 0 | what is there, and refusals |

Some differences are known. The test names each of them with its reason, and does not count it.

## Not written

| Method | Why |
|---|---|
| `build_run` | it needs the whole library that builds Rust repos |
| `solution_build`, `solution_stage`, `solution_services` | they build the images of solutions, with that same library |
| `release_install`, `release_update`, `release_update_all`, `release_remove` | they stop and replace services that run, which could not be tried on the Hero where this was made |

A Hero that needs these keeps the Rust service.

## Written, and never run

**These change a machine in a way that we did not want on the Hero where this was made.** The commands that they would give are tested, and what they refuse is compared. That they work is not proven.

- accounts: make, delete, reset, limits, repair, prepare a host, and the network of an account
- packages: install, remove, update, upgrade; the build tools of `install_run`
- subvolumes, snapshots and quotas of btrfs
- everything over ssh: packages elsewhere, engines elsewhere and their tunnels
- images from and to a registry; `prune` of containers and images
- guests, and solutions that start, are exported or imported
- `system_free` on real folders, and the parts of the benchmark for disk and network
- `git` with a remote over https or ssh that really answers: only remotes on the same disk were used
- Docker as the engine: only Podman was there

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

So neither is faster in all. Of the 7 ms of a small call most is the router and the start of the program that calls. The Rust program was the one that was installed there; how it was built was not looked into. The program of Blood is 15 MB.
