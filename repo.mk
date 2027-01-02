# blood_system_sal: the contract is that of hero_system_sal, the service has a name of its own
# The program is hsal (server/): the server and the command line. The service keeps the name blood_system_sal.
NAME     = hsal
CONTRACT = hero_system_sal

##@ blood_system_sal
# What only we have: methods in files of their own, so that no method of the contract gets another id, and flows that use them.
OURS = oschemas/btrfs/95_streams.oschema oschemas/container/25_isolation.oschema oschemas/container/95_isolation_rpc.oschema \
       oschemas/container/45_wall.oschema oschemas/container/96_wall_rpc.oschema \
       oschemas/path/95_names.oschema oschemas/btrfs/intent.otoml oschemas/container/intent.otoml oschemas/path/intent.otoml \
       flows/hero_host_prepare flows/hero_release_add flows/hero_release_remove flows/hero_share flows/hero_make flows/hero_update flows/hero_remove
.PHONY: contract
contract: ## Copy the contract again from ../hero_system_sal; what is only ours stays. Commit it by itself
	@rsync -a --delete --exclude=/oschema --exclude=/happs --exclude=/happs2 $(addprefix --exclude=/,$(OURS)) ../hero_system_sal/services/hero_system_sal/ services/hero_system_sal/
	@git status --short services

.PHONY: manual
manual: ## The manual as one HTML file, in ebook/ (needs hdocs, of blood_doc_generator)
	@hdocs check docs/blood_system_sal_manual >/dev/null && hdocs build docs/blood_system_sal_manual -f ebook --strict -o ebook --output-name blood-system-sal

.PHONY: clients
clients: ## The calls that we make to hero_proc and hero_router, from their schemas (only when they changed)
	@python3 ../blood_lib/scripts/calls.py server/clients/hero_proc.blood sal.hero_proc hero_proc/services/hero_proc/oschemas hero_proc system:performance ssh:ssh_exec,ssh_copy jobs:job_info,job_logs,job_stop,service_list_full,service_get,service_set,service_exists,service_delete,service_quick_submit,service_start,service_stop,service_restart,service_status,service_status_full,service_wait,service_is_running,service_logs,run_quick_submit,run_status
	@python3 ../blood_lib/scripts/calls.py server/clients/secrets.blood sal.secrets hero_router/services/hero_router/oschemas hero_router secrets:secret_get_by_key,secret_set,secret_details_set,secret_delete

RUST_KEPT = $(HOME)/hero/var/hero_system_sal_rust
IN_PLACE = $(HOME)/hero/var/blood_system_sal/in_place
.PHONY: take-over swap give-back
take-over: release swap ## Put it in the place of hero_system_sal. A Rust program is kept. Again later: installs a new version

# hsal itself serves as hero_system_sal: no program of the old name is left. For another user: sudo env HOME=/root make swap BIN=/root/hero/bin
swap:
	@test -x target/$(NAME)
	@mkdir -p -m 700 $(RUST_KEPT) $(HOME)/hero/var/blood_system_sal
	@# Out under its own name, before the note gives it the other one.
	@if [ ! -e $(IN_PLACE) ] && [ -x $(BIN)/$(NAME) ]; then $(BIN)/$(NAME) --stop; $(BIN)/$(NAME) --delete; fi
	@# The program of the old name goes out, and is kept.
	@if [ -x $(BIN)/hero_system_sal ]; then set -e; \
	    $(BIN)/hero_system_sal --stop; $(BIN)/hero_system_sal --delete; \
	    if $(BIN)/hero_system_sal --info 2>&1 | grep -q blood_system_sal; then mv -f $(BIN)/hero_system_sal $(RUST_KEPT)/hero_system_sal_blood; \
	    else mv -f $(BIN)/hero_system_sal $(RUST_KEPT)/hero_system_sal; fi; \
	elif [ -e $(IN_PLACE) ] && [ -x $(BIN)/$(NAME) ]; then $(BIN)/$(NAME) --stop; fi
	@touch $(IN_PLACE)
	@cp target/$(NAME) $(BIN)/$(NAME).new && mv -f $(BIN)/$(NAME).new $(BIN)/$(NAME)
	@rm -f $(HOME)/hero/var/sockets/local/hero_system_sal/rpc.sock
	@$(BIN)/$(NAME) --start

give-back: ## Put the kept Rust program back. Its own files were never touched
	@test -x $(RUST_KEPT)/hero_system_sal
	@$(BIN)/$(NAME) --stop; $(BIN)/$(NAME) --delete
	@rm -f $(IN_PLACE)
	@cp -p $(RUST_KEPT)/hero_system_sal $(BIN)/hero_system_sal.new && mv -f $(BIN)/hero_system_sal.new $(BIN)/hero_system_sal
	@$(BIN)/hero_system_sal --start
