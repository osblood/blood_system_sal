# First start

**You need Linux on x86_64 or macOS, and the repo `blood_lib` beside this one. hero_proc and hero_router should run.**

```bash
cd ~/hero/code/blood_system_sal
make setup        # Blood 0.0.28 and the libraries, when they are missing
make run          # builds it, puts it in ~/hero/bin/hsal, and starts it under hero_proc
hsal --status     # "running": exit code 0
```

## The first call

The service speaks binary RPC on one socket. `hero_router call` turns JSON into that. It is part of the router in Blood (blood_router), which is called `hrouter` where it runs beside the Rust one:

```bash
hero_router call blood_system_sal system system_stats '{}'
hero_router call blood_system_sal path path_stat '{"req":{"path":"~/hero","follow_symlinks":true}}'
```

The answer is JSON. A refusal has a number and says why:

```text
error -32003: /etc is outside the allowed roots
```

## An operation

```bash
hero_router call blood_system_sal cmd cmd_exec '{"req":{"program":"uname","args":["-a"],"op":{"wait_ms":5000}}}'
```

With `wait_ms` the call waits that long for the end. You get the id, the state, and whether it is done. Then ask for the result:

```bash
hero_router call blood_system_sal cmd cmd_exec_result '{"op_id":"op_..."}'
```

## Tools that it calls

Files, archives, processes, sockets and streams need nothing. For the rest it calls programs of your system. One that is missing gives the error `tool_missing`, with its name.

| For | It calls |
|---|---|
| `net`: interfaces; HTTP and downloads | `ip`; `curl` |
| `git` | `git` |
| `package` | the package manager, with `sudo -n` when you are not root |
| `user`, `btrfs` | `useradd`, `usermod`, `btrfs` and their like |
| everything over ssh | `ssh` |

`container` speaks to the socket of Docker or Podman itself.
