# blood_system_sal: the contract is that of hero_system_sal, the service has a name of its own
# The program is hsal (server/): the server and the command line. The service keeps the name blood_system_sal.
NAME     = hsal
CONTRACT = hero_system_sal

##@ blood_system_sal
.PHONY: contract
contract: ## Copy the contract again from ../hero_system_sal. Commit it by itself
	@rsync -a --delete --exclude=/oschema --exclude=/happs --exclude=/happs2 ../hero_system_sal/services/hero_system_sal/ services/hero_system_sal/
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

# Without a Rust program (hero_system_sal) hsal itself serves under that name. For another user: sudo env HOME=/root make swap BIN=/root/hero/bin
swap:
	@test -x target/$(NAME)
	@mkdir -p -m 700 $(RUST_KEPT) $(HOME)/hero/var/blood_system_sal
	@# Out under its own name, before the note gives it the other one.
	@if [ ! -e $(IN_PLACE) ] && [ -x $(BIN)/$(NAME) ]; then $(BIN)/$(NAME) --stop; $(BIN)/$(NAME) --delete; fi
	@if [ -x $(BIN)/hero_system_sal ]; then set -e; \
	    $(BIN)/hero_system_sal --info 2>&1 | grep -q blood_system_sal || cp -p $(BIN)/hero_system_sal $(RUST_KEPT)/hero_system_sal; \
	    $(BIN)/hero_system_sal --stop; \
	elif [ -e $(IN_PLACE) ]; then $(BIN)/$(NAME) --stop; fi
	@touch $(IN_PLACE)
	@# Its own name stays as a command. It is this same build: an older one does not know that it may not start a server.
	@cp target/$(NAME) $(BIN)/$(NAME).new && mv -f $(BIN)/$(NAME).new $(BIN)/$(NAME)
	@if [ -x $(BIN)/hero_system_sal ]; then cp target/$(NAME) $(BIN)/hero_system_sal.new && mv -f $(BIN)/hero_system_sal.new $(BIN)/hero_system_sal; fi
	@rm -f $(HOME)/hero/var/sockets/local/hero_system_sal/rpc.sock
	@if [ -x $(BIN)/hero_system_sal ]; then $(BIN)/hero_system_sal --start; else $(BIN)/$(NAME) --start; fi

give-back: ## Put the kept Rust program back. Its own files were never touched
	@test -x $(RUST_KEPT)/hero_system_sal
	@if [ -x $(BIN)/hero_system_sal ]; then $(BIN)/hero_system_sal --stop; else $(BIN)/$(NAME) --stop; $(BIN)/$(NAME) --delete; fi
	@rm -f $(IN_PLACE)
	@cp -p $(RUST_KEPT)/hero_system_sal $(BIN)/hero_system_sal.new && mv -f $(BIN)/hero_system_sal.new $(BIN)/hero_system_sal
	@$(BIN)/hero_system_sal --start
