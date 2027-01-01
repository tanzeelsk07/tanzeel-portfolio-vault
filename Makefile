.PHONY: verify serve docker-build
verify:
	python3 tools/verify_vault.py
serve:
	python3 -m http.server 8080
docker-build:
	docker build -t tanzeel-portfolio-vault:2.0.0 .
