# Heroes in containers

**A machine can house many Heroes, each in a container of its own, for people who need not trust each other. This service does all that touches the machine: the container, its data, the limits, the wall around its network. Seven flows put the calls in order.**

![The seven flows, and what each of them touches](svg/heroes_machine.svg)

It was measured on 2 January 2027 on one machine (16 cores, Linux 6.8, Podman 4.9.3, NVMe), five Heroes of five programs each:

| What | Measured |
|---|---|
| a new Hero, from the call until its services answer | 2.3 to 2.7 s |
| memory of a Hero that does nothing | 72 to 77 MB |
| the same asleep | 17 MB, and 51 to 56 MB in swap |
| from the call to wake it until its router answers | 53 to 88 ms |

## What the machine needs

- Linux 6.8 with cgroup v2, and any filesystem with hard links for the folder of the Heroes, such as ext4, xfs or btrfs. All of that folder is on one filesystem;
- Podman as root. Docker cannot give each container users of its own;
- this service as root;
- nftables, for the wall;
- swap, for Heroes that sleep.

Keep the kernel and Podman up to date. All Heroes share one kernel, and a fault in it is a way out of every container. For people who are strangers to you and run any program they like, a virtual machine is the better wall.

## The flows

| Flow | What it does | When it fails |
|---|---|---|
| `hero_host_prepare` | Podman as the engine, ids for the containers, the wall, folders, two bases | run it again |
| `hero_release_add` | puts the programs in the store, and makes the data that new Heroes start from | takes away what it made |
| `hero_release_remove` | takes a release away, and from the store what no other release has | refuses one that a Hero runs |
| `hero_make` | data, a network, a container, and a wait until the services answer | takes away what it made, never a Hero that was there |
| `hero_update` | stops it cleanly and starts it on another release: key, data, name and container stay | puts programs and data back; the Hero runs again as before |
| `hero_remove` | container, network and data away. The data goes to `kept` unless you say no | |
| `hero_share` | runs one service once, for all Heroes | the one of before comes back |

```bash
hsal flow run hero_host_prepare
hsal flow run hero_release_add release=main_118 source=/root/hero/bin
hsal flow run hero_make name=anna release=main_118
```

After `hero_host_prepare` the setting `container.socket` is Podman: all calls of the domain `container` go there from then on.

## The folders

![Each program once, for all Heroes and all releases](svg/heroes_programs.svg)

All below `$PATH_VAR/heroes`, another place with the input `root`:

| Folder | What is in it |
|---|---|
| `store` | each program once, named by its hash, read-only |
| `releases/<release>` | a folder of hard links to the store |
| `templates/<release>` | the data that a new Hero starts from: one file, the list of its services |
| `programs/<hero>` | a link to the release that it runs |
| `data/<hero>` | its data, a plain folder |
| `kept` | data of Heroes that were taken away, and a copy during an update |
| `run/<hero>` | its sockets, new at each start |
| `shared/<service>` | the socket of a service that runs once for all |
| `image` | the recipes of the bases |

- **A program is there once**, on the disk and in memory, also when two releases have it. Who adds a release with one new program of thirty adds one file.
- **A template has no keys.** In it the services were only registered; none ever ran. Each Hero makes its keys at its first start, inside.
- **Data is a plain folder.** Copy it, look at it, back it up as any other. No snapshot is needed.

## An update

![An update in place, and the way back](svg/heroes_update.svg)

1. The Hero stops cleanly: hproc asks every service to end, and waits up to 25 seconds.
2. Its data is copied to `kept/<hero>_before`.
3. Its link goes to the new release, and the same container starts again.
4. All services answer: the copy goes. One does not: link and data go back, and it starts as before.

With a clean stop and a start, all of it took 9 seconds for five programs. On a filesystem that can share blocks (btrfs, xfs) the copy takes no time. **On ext4 it is a whole copy, and the Hero is off until it is made**: for 10 GB of data that can be a minute.

hproc inside a Hero does not look for updates itself. Its programs are read-only there.

## The base

The base is what a container has beside our programs. The input `image` of `hero_make` chooses it.

![The bases that we tried, and what runs on them](svg/heroes_bases.svg)

| Base | Size | What is in it | For |
|---|---|---|---|
| `localhost/hero_small:1`, the usual one | 27 MB | the libraries of our programs, `curl`, certificates. No shell, no Python, no package manager | all services but the agent |
| `localhost/hero_ubuntu:1` | 190 MB | Ubuntu 24.04 with a shell, Git and SSH | `blood_agent`, `blood_acp`, builds, and who works in it |
| any other image that is here | | needs glibc 2.38 or newer, and the folder `/root/hero` | you decide |

- **Alpine does not work.** Our programs need glibc, and Alpine has musl. We tried it, also with its layer for glibc programs: symbols are missing.
- **Only the data and `/tmp` can be written**, unless you say `read_only=false`.
- **What the small base cannot do:** a job of hproc that is a script, and everything that starts Git or a shell. Services start, as hproc starts them without a shell. That needs an hproc of 2 January 2027 or later.

## One service for all

A service that keeps nothing of its callers can run once for all Heroes. `blood_embedder` is one: its models take 3.3 GB on the disk, and much memory while it works.

![One service for all Heroes, at the usual place in each](svg/heroes_shared.svg)

```bash
hsal flow run hero_share service=blood_embedder program=hembed release=main_118
hsal flow run hero_make name=anna release=main_118 shared='["blood_embedder"]'
```

- **It runs in a container of its own**, behind the wall, with the same isolation as a Hero.
- **Each Hero finds it at the usual place**, `sockets/local/blood_embedder`. Its programs see no difference. The Hero can use the socket, and cannot take it away or put another one there.
- **A new version comes at the same place.** Run `hero_share` with another release: Heroes go on without a restart.
- **The service has to know `HERO_SHARED=on`.** It then gives no caller more rights than another, as it cannot know who calls. So nobody is its administrator, and it counts no use.
- **One Hero can keep it busy for all.** A call has a greatest size, but there is no limit per Hero yet.

## Sleep

There are two kinds, and they work together.

![Two kinds of sleep, and what each leaves in memory](svg/heroes_sleep.svg)

**Each service by itself.** `hero_make` starts hproc with `HERO_SLEEP=on`. A service that nobody uses for five minutes ends, and hproc starts it again at the next call. Nobody has to wake it. The input `sleep=false` turns it off.

**The whole Hero**, with two calls and no flow, as it has to be quick:

1. `container_pause` stops its processes.
2. `container_reclaim` puts its memory in swap.

`container_unpause` wakes it. Nothing in it runs while it sleeps, also no timer: who sends it a request has to wake it first.

## All services in one Hero

31 programs, without windows, in a container that may take 1 GB. Measured with `research/full_hero.py` of blood_os_provider:

| | Own memory | Kernel | Files, can go at any time | In all |
|---|---|---|---|---|
| all up, after 20 seconds | 265 MB | 86 MB | 719 MB | 1,071 MB |
| services sleep, base `hero_ubuntu` | 75 MB | 19 MB | 29 MB | 123 MB |
| services sleep, base `hero_small` | 74 MB | 18 MB | 26 MB | 118 MB |

Nothing was killed for memory. The files in the first line are the models that the embedder fetched at that moment; the two others ran without an embedder, as with a shared one. The first and the last ran on the small base, where `hagent` does not start. Left out were `hledger`, which needs a ledger, and `hmeet`, which was not built.

## What keeps them apart

`container_create_isolated` gives a container:

| | |
|---|---|
| `own_users` | root inside is a user without any right outside. Its files still belong to root on the disk, so a copy fits every container |
| `read_only` | only its mounts and `/tmp` can be written |
| `cap_drop`, `no_new_privileges` | rights that it does not need |
| `pids_max`, `memory_low_bytes`, `swap_bytes`, `cpu_weight`, `log_max_bytes` | limits, beside `memory_bytes` and `cpus` of the spec |

It refuses a spec that is privileged or on the network of the host.

## The wall around the network

**A Hero reaches the internet, and nothing else.** Not this machine at any of its addresses, not the machines beside it, no private address, and no other Hero. This machine still reaches the Hero.

![Out to the internet, and nowhere else](svg/heroes_wall.svg)

| Method | What it does |
|---|---|
| `network_wall_set` | puts the wall up, or changes it at once for all. `allow_tcp`: ports of this machine that stay open to them. `closed`: more networks that they may not reach |
| `network_wall_status` | whether it is up, whether it comes back when the machine starts, and how much it stopped |
| `network_create_walled` | a network for one container. Refused while the wall is down |
| `network_wall_remove` | takes it down. Refused while there are walled networks |

- **It is one table of nftables, and it only takes away.** What your own rules close stays closed, and it looks at nothing but the bridges of walled networks.
- **Each Hero has a network of its own, and only goes out, by NAT.** No port is published, and it may not change its network: no `NET_ADMIN`, no `/dev/net/tun`. Its router has Mycelium in itself, so others reach it by its key.
- **It is there before the network** when the machine starts: `hero-wall.service` reads `/etc/hero_wall.nft`. Do not change that file by hand; `network_wall_set` writes it again.
- **Something that empties the whole firewall takes it down too**, such as `nft flush ruleset`. The status shows it, `hero_make` and `hero_update` then refuse, and `network_wall_set` puts it back. Heroes that run meanwhile are open, so look at the status regularly.
- **There is no IPv6** behind the wall, and names come from `1.1.1.1` and `8.8.8.8` unless the flow is told otherwise (`dns`).
- **It does not limit how much.** A Hero can still open very many connections, or send mail that nobody wants.
- **On a machine that has Docker too**, its firewall stops what comes from outside for a port that Podman published. That is so with the wall and without it. Heroes publish none.

Your networks are taken from this machine at the moment of `network_wall_set`. Did they change? Call it again.

## Two things to know

- **`container_limits_set` lasts until the container starts again.** Podman 4.9 then takes the limits that it was made with. Set them again after a start.
- **Never change something in the data of a Hero from outside.** Who lives in it can make a link that leads to your own files. The flows only look there, and the sockets have a folder of their own.

## Not here yet

- **A limit for the disk of each Hero.** A plain folder has none, so one Hero can fill the disk for all. Project quotas of ext4 and xfs could do it, and btrfs has its own (`btrfs_quota_limit`). No flow sets them.
- **A limit for each Hero at a shared service.**

## Snapshots as files, with btrfs

The flows need no btrfs. For who has it: `btrfs_send` writes a snapshot to a file, or only what changed since an older one. `btrfs_receive` makes a snapshot of it on another machine. Take such a file only from a machine that you trust. Stop a Hero before the last one, and never let two copies with the same key run.
