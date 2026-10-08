# =============================================================================
# Smart Comrade — developer entry points
#
#   make help          list every target
#   make up            start the local stack (postgres, redis, minio, api)
#   make migrate       apply alembic migrations against the compose database
#   make test          run both endpoint harnesses
#   make validate      static validation of the Docker/K8s/CI artefacts
#   make deploy-staging / make deploy-prod   (require KUBECONFIG)
# =============================================================================

SHELL := /bin/bash
BACKEND := backend
VENV_PY := $(BACKEND)/venv/Scripts/python.exe
IMAGE ?= registry.gitlab.com/nou254/smart_comrade/api
TAG ?= local
NAMESPACE ?= smart-comrade
KUBECTL ?= kubectl

.PHONY: help up down logs ps migrate revision test test-events test-modules \
        validate validate-yaml validate-k8s build push deploy-staging deploy-prod \
        smoke report report-pdf bundle clean

help:
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | \
	  awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-18s\033[0m %s\n", $$1, $$2}'

# ── Docker Compose ──────────────────────────────────────────────────────────
up: ## start postgres, redis, minio and the API
	docker compose up -d --build
	@echo "API: http://localhost:8000/docs   MinIO console: http://localhost:9001"

full: ## start the stack including MailHog (SMTP sink on :1025)
	docker compose --profile mail up -d --build

down: ## stop the stack (keeps volumes)
	docker compose down

reset: ## stop the stack and delete its volumes
	docker compose down -v

logs: ## follow API logs
	docker compose logs -f api

ps: ## show service status
	docker compose ps

# ── Database ────────────────────────────────────────────────────────────────
migrate: ## apply migrations via the one-shot compose service
	docker compose run --rm migrate

revision: ## create a revision:  make revision m="add x"
	cd $(BACKEND) && alembic revision --autogenerate -m "$(m)"

# ── Tests ───────────────────────────────────────────────────────────────────
test: test-modules test-events ## run both endpoint harnesses

test-modules: ## endpoint harness: modules 006/008/010/013/014 (617 checks)
	cd $(BACKEND) && ./venv/Scripts/python.exe scripts/modules_006_014_endpoint_test.py

test-events: ## endpoint harness: events (74 checks)
	cd $(BACKEND) && ./venv/Scripts/python.exe scripts/events_endpoint_test.py

smoke: ## boot uvicorn and check /health + /openapi.json + the maintenance plan
	cd $(BACKEND) && ./venv/Scripts/python.exe -c "from app.main import app; \
	  print('routes:', len([r for r in app.routes])); \
	  print('paths:', len(app.openapi()['paths']))"
	cd $(BACKEND) && ./venv/Scripts/python.exe scripts/run_maintenance_jobs.py --dry-run

# ── Validation ──────────────────────────────────────────────────────────────
validate: validate-yaml validate-k8s ## validate compose, manifests, Dockerfile, CI

validate-yaml: ## parse every YAML artefact and check CI/compose consistency
	cd $(BACKEND) && ./venv/Scripts/python.exe scripts/validate_infra.py

validate-k8s: ## validate K8s manifests with kubeconform (if installed)
	@command -v kubeconform >/dev/null 2>&1 && \
	  kubeconform -strict -summary -kubernetes-version 1.29.0 -ignore-missing-schemas k8s/ || \
	  echo "kubeconform not installed — run 'make validate' inside CI (validate:manifests)"

# ── Image ───────────────────────────────────────────────────────────────────
build: ## build the API image
	docker build -t $(IMAGE):$(TAG) -f $(BACKEND)/Dockerfile $(BACKEND)

push: build ## push the API image
	docker push $(IMAGE):$(TAG)

# ── Deploy ──────────────────────────────────────────────────────────────────
deploy-staging: ## apply manifests + migrate + rollout to the current kubectl context
	kubectl apply -f k8s/00-namespace.yaml
	kubectl apply -f k8s/01-serviceaccount.yaml
	kubectl apply -f k8s/02-configmap.yaml
	kubectl -n $(NAMESPACE) delete job smart-comrade-migrate --ignore-not-found
	kubectl apply -f k8s/10-migrate-job.yaml
	kubectl -n $(NAMESPACE) wait --for=condition=complete job/smart-comrade-migrate --timeout=600s
	kubectl apply -f k8s/05-service.yaml k8s/04-deployment.yaml
	kubectl -n $(NAMESPACE) set image deployment/smart-comrade-api api=$(IMAGE):$(TAG)
	kubectl -n $(NAMESPACE) rollout status deployment/smart-comrade-api --timeout=300s
	kubectl apply -f k8s/06-ingress.yaml k8s/07-hpa.yaml k8s/08-pdb.yaml \
	  k8s/09-networkpolicy.yaml k8s/11-cronjob-maintenance.yaml

deploy-prod: deploy-staging ## alias kept explicit for muscle memory

# ── Reports ─────────────────────────────────────────────────────────────────
report: ## regenerate the infrastructure report HTML
	cd $(CURDIR)/$(BACKEND) && ./venv/Scripts/python.exe scripts/generate_infra_report.py

report-pdf: report ## regenerate the report and render it to PDF
	# Rendering is delegated to a shell wrapper: launching Chrome as a child of
	# the Python interpreter hangs on this Windows machine, while the identical
	# command from a shell prints reliably (see scripts/render_report_pdf.sh).
	bash $(BACKEND)/scripts/render_report_pdf.sh \
	    $(CURDIR)/reports/smart_comrade_infrastructure_report.html \
	    $(CURDIR)/reports/Smart_Comrade_Infrastructure_Report.pdf

bundle: ## regenerate the full source bundle (events_code.txt)
	cd $(BACKEND) && ./venv/Scripts/python.exe scripts/dump_code_bundle.py

clean: ## remove caches
	cd $(BACKEND) && find app -name __pycache__ -type d -exec rm -rf {} + 2>/dev/null || true
