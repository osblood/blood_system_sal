# `system_smoke`

Read-only smoke test for the `system` and `install` domains of `blood_system_sal`:

1. `1_host_and_paths.hflow` — verifies `system_info`, `system_paths`, and `system_disks` return valid host metadata, Hero directories, and at least one mounted filesystem.
2. `2_live_metrics.hflow` — verifies `system_now`, `system_stats`, and `system_space` return live CPU/memory/disk readings.
3. `3_install_inventory.hflow` — verifies `install_list` and `install_status` (`base`, `rust`) return structured tool statuses.
