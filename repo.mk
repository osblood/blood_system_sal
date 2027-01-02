# blood_system_sal: the contract is that of hero_system_sal, the service has a name of its own
# The program is hsal (server/): the server and the command line. The service keeps the name blood_system_sal.
NAME     = hsal
CONTRACT = hero_system_sal

##@ blood_system_sal
# What is special here stands in scripts/, for make and for hlab (hlab.toml).
.PHONY: contract manual clients take-over swap give-back
contract: ## Copy the contract again from ../hero_system_sal; what is only ours stays. Commit it by itself
	@scripts/contract.sh

manual: ## The manual as one HTML file, in ebook/ (needs hdocs, of blood_doc_generator)
	@hdocs check docs/blood_system_sal_manual >/dev/null && hdocs build docs/blood_system_sal_manual -f ebook --strict -o ebook --output-name blood-system-sal

clients: ## The calls that we make to hero_proc and hero_router, from their schemas (only when they changed)
	@scripts/clients.sh

take-over: release swap ## Put it in the place of hero_system_sal. A Rust program is kept. Again later: installs a new version

# For another user: sudo env HOME=/root make swap BIN=/root/hero/bin
swap:
	@PATH_BIN=$(BIN) scripts/place.sh take

give-back: ## Put the kept Rust program back. Its own files were never touched
	@PATH_BIN=$(BIN) scripts/place.sh give
