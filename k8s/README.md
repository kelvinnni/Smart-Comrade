# Smart Comrade — Kubernetes deployment

Manifest set for the Smart Comrade API. Image:
`registry.gitlab.com/nou254/smart_comrade/api`.

## Files

| # | File | Object(s) | Purpose |
|---|------|-----------|---------|
| 00 | `00-namespace.yaml` | Namespace | `smart-comrade`, Pod Security Admission `restricted` |
| 01 | `01-serviceaccount.yaml` | ServiceAccount | identity for pods, no API token projected |
| 02 | `02-configmap.yaml` | ConfigMap | non-secret `Settings` values |
| 03 | `03-secret.example.yaml` | Secret (template) | every credential key the app reads |
| 04 | `04-deployment.yaml` | Deployment | 3 replicas, hardened, zero-downtime rollout |
| 05 | `05-service.yaml` | Service ×2 | ClusterIP `:80` + headless internal `:8000` |
| 06 | `06-ingress.yaml` | Ingress | TLS + HSTS + scheduler-path blocking |
| 07 | `07-hpa.yaml` | HorizontalPodAutoscaler | 3→12 replicas on CPU/memory |
| 08 | `08-pdb.yaml` | PodDisruptionBudget | `minAvailable: 2` |
| 09 | `09-networkpolicy.yaml` | NetworkPolicy ×5 | default-deny + explicit allows |
| 10 | `10-migrate-job.yaml` | Job | `alembic upgrade head`, once per release |
| 11 | `11-cronjob-maintenance.yaml` | CronJob | scheduler/expiry jobs every 15 min |
| — | `kustomization.yaml` | Kustomization | `kubectl apply -k k8s/` |

## Prerequisites

* Kubernetes ≥ 1.27 (HPA `autoscaling/v2`, PDB `policy/v1`).
* [ingress-nginx](https://kubernetes.github.io/ingress-nginx/) in namespace
  `ingress-nginx`, [cert-manager](https://cert-manager.io/) with a
  `letsencrypt-prod` ClusterIssuer, and `metrics-server` for the HPA.
* PostgreSQL 18 and Redis 7 reachable from the cluster (managed services, or
  in-cluster with `app: postgres` / `app: redis` labels so the NetworkPolicy
  allows egress to them).

## Deploy

```bash
# 1. Namespace + identity + config
kubectl apply -f k8s/00-namespace.yaml
kubectl apply -f k8s/01-serviceaccount.yaml
kubectl apply -f k8s/02-configmap.yaml

# 2. Credentials (never commit real values — see 03-secret.example.yaml)
kubectl -n smart-comrade create secret generic smart-comrade-secrets \
  --from-literal=SECRET_KEY="$(openssl rand -hex 48)" \
  --from-literal=DATABASE_URL="postgresql://user:pass@host:5432/smartcomrade?sslmode=require" \
  --from-literal=REDIS_URL="redis://:pass@host:6379/0" \
  --from-literal=ENCRYPTION_MASTER_KEY="$(openssl rand -hex 64)" \
  --from-literal=BOOTSTRAP_ADMIN_EMAILS="admin@smart-comrade.example.org" \
  --from-literal=PAYMENT_WEBHOOK_SECRET="$(openssl rand -hex 32)" \
  --dry-run=client -o yaml | kubectl apply -f -
kubectl -n smart-comrade create secret docker-registry gitlab-registry-secret \
  --docker-server=registry.gitlab.com \
  --docker-username="$CI_DEPLOY_USER" --docker-password="$CI_DEPLOY_TOKEN"

# 3. Schema (once per release, before the rollout)
kubectl -n smart-comrade delete job smart-comrade-migrate --ignore-not-found
kubectl apply -f k8s/10-migrate-job.yaml
kubectl -n smart-comrade wait --for=condition=complete job/smart-comrade-migrate --timeout=600s

# 4. Workloads
kubectl apply -f k8s/05-service.yaml
kubectl apply -f k8s/04-deployment.yaml
kubectl -n smart-comrade set image deployment/smart-comrade-api \
  api=registry.gitlab.com/nou254/smart_comrade/api:<git-sha>
kubectl -n smart-comrade rollout status deployment/smart-comrade-api --timeout=300s

# 5. Edge, scaling, resilience
kubectl apply -f k8s/06-ingress.yaml
kubectl apply -f k8s/07-hpa.yaml
kubectl apply -f k8s/08-pdb.yaml
kubectl apply -f k8s/09-networkpolicy.yaml
kubectl apply -f k8s/11-cronjob-maintenance.yaml
```

Before applying, replace `api.smart-comrade.example.org` in
`06-ingress.yaml` and the placeholder hostnames in `02-configmap.yaml`.

## Verify

```bash
kubectl -n smart-comrade get pods,svc,ingress,hpa,pdb -o wide
kubectl -n smart-comrade rollout status deployment/smart-comrade-api
kubectl -n smart-comrade logs -l app=smart-comrade-api --tail=50
kubectl -n smart-comrade run curl --rm -it --restart=Never \
  --image=curlimages/curl -- \
  curl -s http://smart-comrade-api-service.smart-comrade.svc.cluster.local/health
kubectl -n smart-comrade create job --from=cronjob/smart-comrade-maintenance maint-now
kubectl -n smart-comrade logs job/maint-now
```

## Operational notes

* **Replicas vs. rate limits.** `RATE_LIMIT_BACKEND=redis` is set in the
  ConfigMap so the 8 named rules are enforced across all pods. With the
  in-memory store each pod would grant its own budget.
* **`TRUST_PROXY_HEADERS=true`** is set because ingress-nginx terminates the
  connection; without it every IP-keyed rule would key on the ingress pod.
  Safe only in combination with `09-networkpolicy.yaml`, which stops anything
  other than the ingress controller from reaching port 8000.
* **Schema changes** always go through the migration Job, never through pod
  startup (`RUN_MIGRATIONS=false`), so N replicas cannot race on DDL.
* **Uploads** live in object storage (`STORAGE_BACKEND=s3`). The pod's
  `/app/uploads` is an `emptyDir` purely so the code can create a scratch path
  while the root filesystem stays read-only.
* **Secrets** are never stored in the repository. `03-secret.example.yaml`
  documents the key set only; the GitLab CI deploy jobs create or update the
  Secret from masked CI/CD variables.
* **Kill switches** (Module 014) let a Super Administrator disable the
  projects / mentorship / productivity / external modules without a rollout;
  the API returns `503` for gated routers while a switch is active.
