# When something is wrong

**Start with `hsal --status` and `hsal --logs -n 50`.**

| You see | Do this |
|---|---|
| `outside the allowed roots` | the folder is not in `path.allow`. Add it with `config_set`, or work below your home |
| `is in a denied root`, `is always denied` | it is, or leads to, a folder in `path.deny`. Look where its links go |
| `tool_missing` | install the program that it names |
| `only this Hero itself and its administrators may call it` | the caller needs an admin grant in hero_router |
| an operation stays `queued` | `op_get` says what it waits for: a lock of another operation, or a slot |
| `no operation op_... (expired or never existed)` | it ended longer than `op.retention_s` ago. Start it with `keep`, or ask sooner |
| `error.code` is `interrupted` | the service stopped while it ran. Look at its log, and start it again when that is safe |
| `dependency_unavailable` from `net` | the other side does not answer. The text says what `curl` said |
| a package cannot be installed, `a password is required` | the account may not use `sudo` without a password |
| `path.watching` comes and changes do not | some file systems tell nothing: those over the network, and `/proc` |
| the service does not start | `hsal --server` in a terminal shows why |

## Take it away

```bash
hsal --delete                          # out of hero_proc
rm -r ~/hero/var/blood_system_sal      # its settings, log and stored operations
```

<!-- mdbooklet:page-break -->
