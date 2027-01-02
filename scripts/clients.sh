#!/usr/bin/env bash
# The calls that we make to hero_proc and hero_router, from their schemas. Only when those changed.
set -euo pipefail
cd "$(dirname "$0")/.."
python3 ../blood_lib/scripts/calls.py server/clients/hero_proc.blood sal.hero_proc hero_proc/services/hero_proc/oschemas hero_proc system:performance ssh:ssh_exec,ssh_copy jobs:job_info,job_logs,job_stop,service_list_full,service_get,service_set,service_exists,service_delete,service_quick_submit,service_start,service_stop,service_restart,service_status,service_status_full,service_wait,service_is_running,service_logs,run_quick_submit,run_status
python3 ../blood_lib/scripts/calls.py server/clients/secrets.blood sal.secrets hero_router/services/hero_router/oschemas hero_router secrets:secret_get_by_key,secret_set,secret_details_set,secret_delete
