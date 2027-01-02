# Heroes in containers

**A machine can house many Heroes, each in a container of its own, for people who need not trust each other. This service does all that touches the machine: the container, the volume, the limits, the wall around its network. Five flows put the calls in order.**

It was measured on 2 January 2027 on one machine (16 cores, Linux 6.8, Podman 4.9.3, btrfs on NVMe), five Heroes of five programs each:

| What | Measured |
|---|---|
| a new Hero, from the call until its services answer | 2.3 to 2.7 s |
| memory of a Hero that does nothing | 72 to 77 MB |
| the same asleep | 17 MB, and 51 to 56 MB in swap |
| from the call to wake it until its router answers | 53 to 88 ms |

## What the machine needs

- Linux 6.8 with cgroup v2, and btrfs for the folder of the Heroes;
- Podman as root. Docker cannot give each container users of its own;
- this service as root;
- nftables, for the wall;
- swap, for Heroes that sleep.

Keep the kernel and Podman up to date. All Heroes share one kernel, and a fault in it is a way out of every container. For people who are strangers to you and run any program they like, a virtual machine is the better wall.

## The flows

| Flow | What it does | When it fails |
|---|---|---|
| `hero_host_prepare` | Podman as the engine, ids for the containers, the wall, folders, the image | run it again |
| `hero_release_add` | copies the programs once, and makes the volume that new Heroes start from | takes away what it made |
| `hero_make` | a volume, a network, a container, and a wait until the services answer | takes away what it made, never a Hero that was there |
| `hero_update` | another release on the same volume: key, data and name stay | puts programs and data back; the Hero runs again as before |
| `hero_remove` | container, network and volume away, with a last snapshot | |

```bash
hsal flow run hero_host_prepare
hsal flow run hero_release_add release=main_118 source=/root/hero/bin
hsal flow run hero_make name=anna release=main_118
```

After `hero_host_prepare` the setting `container.socket` is Podman: all calls of the domain `container` go there from then on.

## Why it is fast

- **The programs are there once.** Every Hero has the same folder, only to read. So the memory that their code takes is there once too.
- **A volume is a snapshot.** It takes no time and no room.
- **The template has no keys.** In it the services were only registered; none ever ran. Each Hero makes its keys at its first start, inside. So a template can be copied without giving two Heroes one identity.

## Sleep

Two calls, and no flow, as it has to be quick:

1. `container_pause` stops its processes.
2. `container_reclaim` puts its memory in swap.

`container_unpause` wakes it. Nothing in it runs while it sleeps, also no timer: who sends it a request has to wake it first.

## What keeps them apart

`container_create_isolated` gives a container:

| | |
|---|---|
| `own_users` | root inside is a user without any right outside. Its files still belong to root on the disk, so a snapshot fits every container |
| `cap_drop`, `no_new_privileges` | rights that it does not need |
| `pids_max`, `memory_low_bytes`, `swap_bytes`, `cpu_weight`, `log_max_bytes` | limits, beside `memory_bytes` and `cpus` of the spec |

It refuses a spec that is privileged or on the network of the host.

## The wall around the network

**A Hero reaches the internet, and nothing else.** Not this machine at any of its addresses, not the machines beside it, no private address, and no other Hero. This machine still reaches the Hero.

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
- **Never change something in a volume from outside.** Who lives in it can make a link that leads to your own files. The flows only look there, and the sockets have a folder of their own.

## Not here yet

- **A limit for the disk of each Hero.** `btrfs_quota_enable_simple` and `btrfs_quota_limit` do it, and the flows do not call them: turning quotas on changes the format of the whole disk, and a kernel before 6.7 cannot mount it any more. So that is for you to decide.

## Snapshots as files

`btrfs_send` writes a snapshot to a file, or only what changed since an older one. `btrfs_receive` makes a snapshot of it on another machine. Take such a file only from a machine that you trust. Stop a Hero before the last one, and never let two copies with the same key run.
