# Security

**Who may call this service can change all of the machine that its account can change. So only this Hero itself and its administrators may.**

hero_router says who is behind each call, and the service checks it for every method. Anybody else gets -32001, and the log says that it was refused.

## Which paths

<!-- mdbooklet:image width="100%" align="center" caption="Path policy evaluation pipeline: variable expansion, normalization, symlink resolution, and allow/deny enforcement" -->
![How a path is judged](svg/03_path.svg)

1. `~` and the variables of Hero are filled in. A variable that we do not know is an error.
2. `.` and `..` are taken out.
3. The links on the way are followed, up to where the path really leads.
4. That place must lie in `path.allow`, and for writing outside `path.deny`.

A search or a copy of a whole folder does the same for each file in it. What is denied is passed over, and the log says so.

## Archives from others

An archive can be made to do harm. Nothing in it gets out of the folder that you unpack it in:

- a name with `..` or `/` at its start is refused;
- a link that points outside is refused, and links that are each harmless but together lead out are too;
- links are made at the very end, so nothing is written through them;
- pipes and devices are left out.

A test tries each of these on this service and on the Rust one.

## Secrets

- What a request calls a secret does not come into the log.
- Headers of a download go to `curl` over its input. They never stand in the list of processes.
- A name and password in an address are taken out before it is shown.
- `system_env` shows `***` for what looks like a secret.

## Processes that get no signal

Process 1, this service and hero_proc. If one of them is in a tree, none of that tree gets a signal.

## Not for production yet

Blood is young, and its cryptography was not looked at by others. This service uses that only for sums of files. TLS is that of `curl`, and ssh that of your system.

<!-- mdbooklet:page-break -->
