# blood_system_sal: the contract is that of hero_system_sal, the service has a name of its own
# The program is hsal (server/): the server and the command line. The service keeps the name blood_system_sal.
NAME     = hsal
CONTRACT = hero_system_sal

##@ blood_system_sal
.PHONY: contract
contract: ## Copy the contract again from ../hero_system_sal. Commit it by itself
	@rsync -a --delete --exclude=/oschema ../hero_system_sal/services/hero_system_sal/ services/hero_system_sal/
	@git status --short services

.PHONY: manual
manual: ## The manual as one HTML file, in ebook/ (needs hdocs, of blood_doc_generator)
	@hdocs check docs/blood_system_sal_manual >/dev/null && hdocs build docs/blood_system_sal_manual -f ebook --strict -o ebook
