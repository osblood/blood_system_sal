# Settings

**All settings are in the service itself. They are read with `config_list` and changed with `config_set`, and most count at once.**

In Hero Navigator (`hnav`), the **Config** workspace lists all 43 settings with type filter pills (`bytes`, `duration_ms`, `duration_s`, `log_level`, `path_list`, `str`, `u32`), highlights active overrides, and lets you edit or reset values with confirmation dialogs.

<!-- mdbooklet:image width="100%" align="center" caption="SAL Configuration workspace in hnav: 43 typed runtime settings, type filters, defaults, and override status" -->
![SAL Configuration view in hnav](img/06_config.png)

```bash
hrouter call blood_system_sal config config_set '{"req":{"key":"cmd.default_timeout_ms","value":"900000","note":"slow builds"}}'
hrouter call blood_system_sal config config_reset '{"key":"cmd.default_timeout_ms"}'
```

| Setting | Default | Meaning |
|---|---|---|
| `path.allow` | your home, and the folders of Hero | where callers may read and write |
| `path.deny` | `~/.ssh`, `~/.gnupg`, and more | never written, also inside an allowed folder |
| `cmd.default_timeout_ms`, `cmd.max_timeout_ms` | 10 minutes, 24 hours | |
| `cmd.max_output_bytes` | 4 MB | of each stream; the log has every line all the same |
| `exec.kill_grace_ms` | 5 seconds | between SIGTERM and SIGKILL |
| `op.retention_s`, `op.error_retention_s` | 5 minutes, 1 hour | how long an operation stays in memory |
| `op.archive_max_age_d` | 0: for ever | when stored operations are deleted |
| `concurrency.<domain>` | 1 to 16 | how many run at once |
| `container.socket` | empty: look for it | the socket of Docker or Podman |
| `log.level` | `info` | |

`config_list` shows all of them, with their limits and a text for each. A value that is out of bounds is refused.

`path.allow` and `path.deny` are lists in JSON, and may name `$HOME`, `$PATH_VAR` and the other folders of Hero. A few denied paths are built in and cannot be taken away.

## Where programs come from

`release_install`, `release_update`, `release_check`, `release_latest` and `release_place` take the newest good build of a repository. Its owner decides from where:

| Owner | From | Another one |
|---|---|---|
| `blood_code` | the build master, `https://builds.twin.tf` | `HERO_BUILDS_URL` |
| all others | the build farm, through `hero_router`, or its public download | `HERO_BUILD_FARM`, `HERO_BUILD_FARM_URL` |

Each program of Blood is asked for by its SHA-256 and checked against it. There are only builds of public repositories, for `linux-x86_64` and `macos-arm64`. They have no install report: `report` is empty. With `farm_url`, `release_place` asks that farm, also for Blood.

<!-- mdbooklet:page-break -->
