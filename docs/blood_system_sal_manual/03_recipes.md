# Recipes

**Each of these is a call that you can copy. A test sends them just as they stand here.**

`op` with `wait_ms` waits for the end. The answer then has the `op_id`, and the method with `_result` at its end gives what came out: see [Operations](05_operations.md).

## Files

Write a file. `atomic` puts it there in one go, so nobody reads half of it:

```bash
hero_router call blood_system_sal path path_write '{"req":{"path":"$PATH_VAR/test_recipes/tree/note.txt","data":"TODO: hello","mode":"overwrite","parents":true,"atomic":true}}'
```

Find files by name:

```bash
hero_router call blood_system_sal path path_find '{"req":{"root":"$PATH_VAR/test_recipes","name_glob":["*.txt"],"include_hidden":false,"respect_gitignore":true,"follow_symlinks":false,"op":{"wait_ms":9000}}}'
```

Search in them:

```bash
hero_router call blood_system_sal path path_grep '{"req":{"root":"$PATH_VAR/test_recipes","pattern":"TODO","fixed_string":true,"case_insensitive":false,"respect_gitignore":true,"include_hidden":false,"binary":false,"op":{"wait_ms":9000}}}'
```

## Archives

```bash
hero_router call blood_system_sal archive archive_create '{"req":{"dest":"$PATH_VAR/test_recipes/a.tar.zst","root":"$PATH_VAR/test_recipes/tree","format":"auto","exclude":["target",".git"],"overwrite":true,"op":{"wait_ms":60000}}}'
```

```bash
hero_router call blood_system_sal archive archive_list '{"req":{"src":"$PATH_VAR/test_recipes/a.tar.zst","format":"auto"}}'
```

```bash
hero_router call blood_system_sal archive archive_extract '{"req":{"src":"$PATH_VAR/test_recipes/a.tar.zst","dest":"$PATH_VAR/test_recipes/out","format":"auto","overwrite":true,"op":{"wait_ms":60000}}}'
```

`auto` looks at the name, and for a file that is there also at what is in it.

## Run a program

```bash
hero_router call blood_system_sal cmd cmd_exec '{"req":{"program":"uname","args":["-a"],"op":{"wait_ms":5000}}}'
```

## Wait until a service answers

```bash
hero_router call blood_system_sal net net_http_wait '{"req":{"check":{"url":"http://127.0.0.1:9988/health"},"timeout_ms":10000,"op":{"wait_ms":10000}}}'
```

## Get a file

```bash
hero_router call blood_system_sal net net_download '{"req":{"url":"http://127.0.0.1:9988/health","dest":"$PATH_VAR/test_recipes/health.json","extract":false,"overwrite":true,"op":{"wait_ms":30000}}}'
```

Give `sha256` to know that it is the right one: the file gets its name only when it is whole and its sum is right. With `"extract":true` it is unpacked in `dest`, and the archive itself is gone afterwards.

## Who uses this port

```bash
hero_router call blood_system_sal process process_by_port '{"port":9988}'
```

To stop a process, `process_kill` takes `{"req":{"pid":12345,"tree":true}}`. Each gets SIGTERM first, and after `grace_ms` SIGKILL. With `tree` all processes below it go too.

## Take a folder away

```bash
hero_router call blood_system_sal path path_remove '{"req":{"path":"$PATH_VAR/test_recipes","recursive":true,"missing_ok":true,"op":{"wait_ms":9000}}}'
```

## Follow what happens

Live streams come over HTTP through hero_router, as server-sent events:

```bash
curl -N --unix-socket ~/hero/var/sockets/local/hero_router/rpc.sock \
  "http://x/local/blood_system_sal/api/path/events?path=$HOME/hero/var/out"
```

| Stream | Address | Events |
|---|---|---|
| one operation | `api/op/events?op_id=` | `op.state`, `op.log`, `op.progress`, `op.item`, `op.lagged`, `op.done` |
| the log | `api/log/events` | `log.line`, `log.lagged` |
| the machine | `api/system/events` | `system.stats`, `system.now` |
| a path | `api/path/events?path=` | `path.watching`, `path.change`, `path.lagged` |
