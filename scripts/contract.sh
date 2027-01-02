#!/usr/bin/env bash
# Copies the contract again from ../hero_system_sal; what is only ours stays. Commit it by itself.
set -euo pipefail
cd "$(dirname "$0")/.."
# What only we have: methods in files of their own, so that no method of the contract gets another id, and flows that use them.
ours=(oschemas/btrfs/95_streams.oschema oschemas/container/25_isolation.oschema oschemas/container/95_isolation_rpc.oschema
    oschemas/container/45_wall.oschema oschemas/container/96_wall_rpc.oschema
    oschemas/path/95_names.oschema oschemas/btrfs/intent.otoml oschemas/container/intent.otoml oschemas/path/intent.otoml
    flows/hero_host_prepare flows/hero_release_add flows/hero_release_remove flows/hero_share flows/hero_make flows/hero_update flows/hero_remove)
rsync -a --delete --exclude=/oschema --exclude=/happs --exclude=/happs2 "${ours[@]/#/--exclude=/}" "$@" ../hero_system_sal/services/hero_system_sal/ services/hero_system_sal/
git status --short services
