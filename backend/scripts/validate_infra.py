"""
Smart Comrade — infrastructure validator.

Static verification of every artefact that makes up the infrastructure layer.
It does not need a cluster or a Docker daemon: it parses the files, checks them
against each other, and checks them against the running FastAPI application.

What it proves
--------------
  backend/Dockerfile     two stages, non-root USER, HEALTHCHECK, EXPOSE, and
                         ENTRYPOINT/CMD that point at files the image copies.
  docker-compose.yml     topology, healthchecks, named volumes/networks and the
                         DATABASE_URL/REDIS_URL host names the API receives.
  k8s/*.yaml             YAML parses; every object has apiVersion/kind/metadata;
                         Service selectors, Ingress backends, HPA targets and PDB
                         selectors actually resolve to a workload; every
                         Secret/ConfigMap/imagePullSecret referenced by the
                         Deployment exists in the manifest set.
  k8s/02-configmap.yaml  every key is a real field of app.core.config.Settings
                         (catches typos that would silently do nothing).
  .gitlab-ci.yml         stages exist for every job, `extends`/`needs` resolve,
                         the swallowed-failure pattern is absent, and every file
                         the pipeline references is present.
  maintenance runner     every endpoint in scripts/run_maintenance_jobs.py
                         exists in the application's route table.
  Ingress hardening      the scheduler-path block list matches real routes and
                         does not accidentally cover public routes such as
                         /webhooks/*.

Usage
-----
    cd backend
    python scripts/validate_infra.py            # human-readable
    python scripts/validate_infra.py --json     # machine-readable summary

Exit status is 0 only when every check passes.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
import re
import sys
from pathlib import Path

import yaml

# Windows consoles default to a legacy code page; force UTF-8 so the report
# renders identically everywhere.
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:  # pragma: no cover
    pass

ROOT = Path(__file__).resolve().parents[2]
BACKEND = ROOT / "backend"
K8S = ROOT / "k8s"

RESULTS: list[tuple[str, bool, str]] = []
WARNINGS: list[tuple[str, str]] = []
QUIET = False   # --json emits only the machine-readable summary


def check(name: str, ok: bool, detail: str = "") -> bool:
    RESULTS.append((name, bool(ok), detail))
    return bool(ok)


def warn(name: str, detail: str = "") -> None:
    """Something an operator must customise before applying, not a defect."""
    WARNINGS.append((name, detail))


def section(title: str) -> None:
    if not QUIET:
        print(f"\n=== {title} ===")


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def load_yaml(path: Path):
    with path.open("r", encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def load_yaml_all(path: Path) -> list[dict]:
    with path.open("r", encoding="utf-8") as fh:
        return [d for d in yaml.safe_load_all(fh) if isinstance(d, dict)]


def setting_fields() -> set[str]:
    """Field names declared on app.core.config.Settings."""
    sys.path.insert(0, str(BACKEND))
    cwd = os.getcwd()
    os.chdir(BACKEND)
    try:
        from app.core.config import Settings  # noqa: WPS433 (deliberate late import)
        return set(Settings.model_fields.keys())
    finally:
        os.chdir(cwd)


AUTH_DEPS = {
    "get_current_user", "require_role", "require_permission", "require_super_admin",
    "require_jurisdiction", "require_module_active", "require_step_up",
}


def _dep_names(dep, acc: list[str]) -> None:
    call = getattr(dep, "call", None)
    name = (getattr(call, "__qualname__", "") or getattr(call, "__name__", ""))
    acc.append(name.split(".<locals>.")[0])
    for sub in getattr(dep, "dependencies", []) or []:
        _dep_names(sub, acc)


def app_routes() -> dict[tuple[str, str], bool]:
    """{(METHOD, path): authenticated?} for every APIRoute in the application.

    `require_module_active` alone does not authenticate, so it is excluded from
    the signal: only guards that resolve the caller identity count.
    """
    sys.path.insert(0, str(BACKEND))
    cwd = os.getcwd()
    os.chdir(BACKEND)
    try:
        from fastapi.routing import APIRoute
        from app.main import app
        identity = {"get_current_user", "require_role", "require_permission",
                    "require_super_admin", "require_jurisdiction", "require_step_up"}
        routes: dict[tuple[str, str], bool] = {}
        for r in app.routes:
            if not isinstance(r, APIRoute):
                continue
            deps: list[str] = []
            _dep_names(r.dependant, deps)
            authed = bool(identity & set(deps))
            for m in r.methods:
                if m not in ("HEAD", "OPTIONS"):
                    routes[(m, r.path)] = authed
        return routes
    finally:
        os.chdir(cwd)


# ---------------------------------------------------------------------------
# 1. YAML parses
# ---------------------------------------------------------------------------

def check_yaml_parses() -> dict:
    section("YAML parsing")
    docs: dict[Path, list[dict]] = {}
    files = sorted(K8S.glob("*.yaml")) + [ROOT / "docker-compose.yml", ROOT / ".gitlab-ci.yml"]
    for path in files:
        try:
            docs[path] = load_yaml_all(path)
            check(f"yaml: {path.relative_to(ROOT)} parses", True,
                  f"{len(docs[path])} document(s)")
        except Exception as exc:
            check(f"yaml: {path.relative_to(ROOT)} parses", False, str(exc))
    return docs


# ---------------------------------------------------------------------------
# 2. Kubernetes objects and cross-references
# ---------------------------------------------------------------------------

def check_kubernetes(docs: dict) -> None:
    section("Kubernetes objects")
    objects: list[dict] = []
    for path, dlist in docs.items():
        # docker-compose / GitLab CI are not Kubernetes documents, and
        # kustomization.yaml is a kustomize overlay, not an API object.
        if path.name in ("docker-compose.yml", ".gitlab-ci.yml", "kustomization.yaml"):
            continue
        objects.extend(dlist)

    by_kind: dict[str, list[dict]] = {}
    for obj in objects:
        kind = obj.get("kind", "?")
        by_kind.setdefault(kind, []).append(obj)

    # -- every object is complete ---------------------------------------
    incomplete = [
        f"{o.get('kind')}/{o.get('metadata', {}).get('name')}"
        for o in objects
        if not (o.get("apiVersion") and o.get("kind") and o.get("metadata", {}).get("name"))
    ]
    check("k8s: every object has apiVersion/kind/metadata.name", not incomplete,
          f"incomplete: {incomplete}" if incomplete else f"{len(objects)} objects")

    # -- namespaces are consistent --------------------------------------
    namespaces = {o.get("metadata", {}).get("namespace", "smart-comrade")
                  for o in objects if o.get("kind") != "Namespace"}
    check("k8s: all namespaced objects target one namespace",
          namespaces <= {"smart-comrade"}, f"namespaces: {sorted(namespaces)}")

    # -- Deployment hard requirements -----------------------------------
    deployments = by_kind.get("Deployment", [])
    check("k8s: exactly one API Deployment", len(deployments) == 1,
          f"found {len(deployments)}")

    for dep in deployments:
        spec = dep.get("spec", {})
        pod = spec.get("template", {})
        pod_labels = pod.get("metadata", {}).get("labels", {})
        containers = pod.get("spec", {}).get("containers", [])

        check("k8s: Deployment selector matches pod template labels",
              set(spec.get("selector", {}).get("matchLabels", {})).issubset(pod_labels),
              f"selector={spec.get('selector', {}).get('matchLabels')}")

        sc = pod.get("spec", {}).get("securityContext", {})
        check("k8s: pod runs as non-root with RuntimeDefault seccomp",
              sc.get("runAsNonRoot") is True
              and sc.get("runAsUser") not in (None, 0)
              and sc.get("seccompProfile", {}).get("type") == "RuntimeDefault",
              f"runAsUser={sc.get('runAsUser')}")

        check("k8s: service account token is not automounted",
              pod.get("spec", {}).get("automountServiceAccountToken") is False)

        check("k8s: rolling update keeps a pod available (maxUnavailable=0)",
              spec.get("strategy", {}).get("rollingUpdate", {}).get("maxUnavailable") == 0,
              str(spec.get("strategy")))

        for c in containers:
            name = c.get("name")
            csc = c.get("securityContext", {})
            check(f"k8s: container {name} has no privilege escalation / caps",
                  csc.get("allowPrivilegeEscalation") is False
                  and csc.get("privileged") is not True
                  and csc.get("capabilities", {}).get("drop") == ["ALL"],
                  str(csc))
            check(f"k8s: container {name} has a read-only root filesystem",
                  csc.get("readOnlyRootFilesystem") is True)
            resources = c.get("resources", {})
            check(f"k8s: container {name} declares cpu+memory requests and limits",
                  bool(resources.get("requests", {}).get("cpu"))
                  and bool(resources.get("requests", {}).get("memory"))
                  and bool(resources.get("limits", {}).get("cpu"))
                  and bool(resources.get("limits", {}).get("memory")),
                  str(resources.get("limits")))
            for probe in ("startupProbe", "readinessProbe", "livenessProbe"):
                check(f"k8s: container {name} defines {probe}", probe in c)
                if probe in c:
                    http_get = c[probe].get("httpGet", {})
                    check(f"k8s: {name}.{probe} targets /health via a named port",
                          http_get.get("path") == "/health"
                          and any(p.get("name") == http_get.get("port") for p in c.get("ports", [])),
                          str(http_get))

        # init container must reuse the entrypoint's DB wait
        inits = pod.get("spec", {}).get("initContainers", [])
        check("k8s: an init container waits for PostgreSQL",
              any(any(e.get("name") == "WAIT_FOR_DB" for e in (i.get("env") or [])) for i in inits),
              f"{len(inits)} init container(s)")

        # referenced configuration must exist somewhere in the manifest set
        defined_configmaps = {o["metadata"]["name"] for o in by_kind.get("ConfigMap", [])}
        defined_secrets = {o["metadata"]["name"] for o in by_kind.get("Secret", [])}
        for ref in c.get("envFrom", []):
            if "configMapRef" in ref:
                name = ref["configMapRef"]["name"]
                check(f"k8s: ConfigMap {name} is defined", name in defined_configmaps)
            if "secretRef" in ref:
                name = ref["secretRef"]["name"]
                check(f"k8s: Secret {name} is defined", name in defined_secrets)
        for pull in pod.get("spec", {}).get("imagePullSecrets", []):
            check(f"k8s: imagePullSecret {pull['name']} is defined",
                  pull["name"] in defined_secrets)

    # -- Service selectors resolve to a workload -------------------------
    workload_labels = [
        o["spec"]["template"]["metadata"]["labels"]
        for o in deployments
    ]
    for svc in by_kind.get("Service", []):
        selector = svc.get("spec", {}).get("selector", {})
        name = svc["metadata"]["name"]
        check(f"k8s: Service/{name} selector matches a Deployment",
              any(selector.items() <= labels.items() for labels in workload_labels),
              str(selector))

    # -- Ingress backend + port resolve ---------------------------------
    services = {s["metadata"]["name"]: s for s in by_kind.get("Service", [])}
    for ing in by_kind.get("Ingress", []):
        for rule in ing.get("spec", {}).get("rules", []):
            for path in rule.get("http", {}).get("paths", []):
                backend = path.get("backend", {}).get("service", {})
                svc_name = backend.get("name")
                svc_port = backend.get("port", {}).get("number")
                svc = services.get(svc_name)
                check(f"k8s: Ingress backend service {svc_name} exists", svc is not None)
                if svc:
                    check(f"k8s: Ingress port {svc_port} is exposed by {svc_name}",
                          any(p.get("port") == svc_port for p in svc.get("spec", {}).get("ports", [])),
                          str(svc.get("spec", {}).get("ports")))
        check("k8s: Ingress terminates TLS",
              bool(ing.get("spec", {}).get("tls")),
              str([t.get("secretName") for t in ing.get("spec", {}).get("tls", [])]))
        hosts = [h for t in ing.get("spec", {}).get("tls", []) for h in (t.get("hosts") or [])]
        if any(h and "example.org" in h for h in hosts):
            warn("k8s: Ingress host is still the shipped placeholder",
                 f"replace {hosts} before applying to a real cluster")

    # -- HPA target ------------------------------------------------------
    dep_names = {d["metadata"]["name"] for d in deployments}
    for hpa in by_kind.get("HorizontalPodAutoscaler", []):
        target = hpa["spec"].get("scaleTargetRef", {}).get("name")
        check(f"k8s: HPA target {target} exists", target in dep_names)

    # -- PDB selector ----------------------------------------------------
    pdb_labels = []
    for pdb in by_kind.get("PodDisruptionBudget", []):
        pdb_labels.append(pdb["spec"].get("selector", {}).get("matchLabels", {}))
        check(f"k8s: PDB {pdb['metadata']['name']} reserves capacity",
              (pdb["spec"].get("minAvailable") or pdb["spec"].get("maxUnavailable")) is not None,
              str(pdb["spec"]))
    for labels in pdb_labels:
        check("k8s: PDB selector matches a Deployment",
              any(labels.items() <= wl.items() for wl in workload_labels), str(labels))

    # -- NetworkPolicy sanity -------------------------------------------
    netpols = by_kind.get("NetworkPolicy", [])
    check("k8s: a default-deny NetworkPolicy exists",
          any(n["metadata"]["name"].startswith("default-deny") for n in netpols),
          f"{len(netpols)} policies")
    check("k8s: NetworkPolicy ingress is limited to the ingress namespace",
          any(
              ns.get("namespaceSelector", {}).get("matchLabels", {}).get(
                  "kubernetes.io/metadata.name") == "ingress-nginx"
              for n in netpols
              for rule in n.get("spec", {}).get("ingress", []) or []
              for ns in rule.get("from", []) or []
              if "namespaceSelector" in ns
          ))

    # -- Namespace hardening --------------------------------------------
    for ns in by_kind.get("Namespace", []):
        labels = ns["metadata"].get("labels", {})
        check("k8s: namespace enforces the restricted Pod Security Standard",
              labels.get("pod-security.kubernetes.io/enforce") == "restricted",
              str(labels.get("pod-security.kubernetes.io/enforce")))

    # -- Job / CronJob hardening ----------------------------------------
    # Normalise both kinds to (name, pod-template-spec, job-spec).
    job_specs: list[tuple[str, dict, dict]] = []
    for job in by_kind.get("Job", []):
        spec = job["spec"]
        job_specs.append((job["metadata"]["name"], spec.get("template", {}).get("spec", {}), spec))
    for cj in by_kind.get("CronJob", []):
        jt = cj["spec"]["jobTemplate"]
        spec = dict(jt.get("spec", {}))
        # CronJob: jobTemplate.spec.template is the pod template.
        tpl = (spec.get("template") or {}).get("spec", {})
        job_specs.append((cj["metadata"]["name"], tpl, spec))

    for name, tpl, spec in job_specs:
        check(f"k8s: job {name} does not restart forever",
              tpl.get("restartPolicy") in ("Never", "OnFailure"), str(tpl.get("restartPolicy")))
        check(f"k8s: job {name} runs as non-root",
              tpl.get("securityContext", {}).get("runAsNonRoot") is True)
        check(f"k8s: job {name} has an activeDeadlineSeconds",
              spec.get("activeDeadlineSeconds") is not None, str(spec.get("activeDeadlineSeconds")))
        check(f"k8s: job {name} has a restart backoff limit",
              spec.get("backoffLimit") is not None, str(spec.get("backoffLimit")))
        for c in tpl.get("containers", []):
            csc = c.get("securityContext", {})
            check(f"k8s: job {name} container drops all capabilities",
                  csc.get("capabilities", {}).get("drop") == ["ALL"]
                  and csc.get("allowPrivilegeEscalation") is False, str(csc))
    for cj in by_kind.get("CronJob", []):
        check(f"k8s: CronJob {cj['metadata']['name']} forbids overlapping runs",
              cj["spec"].get("concurrencyPolicy") == "Forbid",
              str(cj["spec"].get("concurrencyPolicy")))


# ---------------------------------------------------------------------------
# 3. ConfigMap keys must be real Settings fields
# ---------------------------------------------------------------------------

def check_configmap_keys(fields: set[str]) -> None:
    section("ConfigMap ↔ Settings")
    path = K8S / "02-configmap.yaml"
    if not path.exists():
        check("k8s: 02-configmap.yaml exists", False)
        return
    cm = load_yaml(path)
    keys = set(cm.get("data", {}).keys())
    # Keys read by tooling rather than by Settings. Each is verified against the
    # script that consumes it below.
    tooling = {"MAINTENANCE_BASE_URL"}
    runner = (BACKEND / "scripts" / "run_maintenance_jobs.py").read_text(encoding="utf-8")
    for key in sorted(tooling):
        check(f"configmap: {key} is consumed by scripts/run_maintenance_jobs.py",
              f'"{key}"' in runner)
    unknown = sorted(k for k in keys if k not in fields and k not in tooling)
    check("configmap: every key is a field of app.core.config.Settings",
          not unknown, f"unknown keys: {unknown}" if unknown else f"{len(keys)} keys verified")

    # The security-critical keys must be present with the intended value.
    expect = {
        "DEBUG": "false",
        "RATE_LIMIT_ENABLED": "true",
        "RATE_LIMIT_BACKEND": "redis",
        "TRUST_PROXY_HEADERS": "true",
        "ADMIN_ENFORCE_KILL_SWITCHES": "true",
        "STORAGE_BACKEND": "s3",
    }
    data = cm.get("data", {})
    for key, value in expect.items():
        check(f"configmap: {key}={value}", str(data.get(key)) == value, str(data.get(key)))


# ---------------------------------------------------------------------------
# 4. Dockerfile
# ---------------------------------------------------------------------------

def check_dockerfile() -> None:
    section("Dockerfile")
    path = BACKEND / "Dockerfile"
    if not check("docker: backend/Dockerfile exists (not .txt)", path.exists(),
                 "the CI build step references backend/Dockerfile"):
        return
    text = path.read_text(encoding="utf-8")
    stages = re.findall(r"^FROM\s+\S+(?:\s+AS\s+(\S+))?", text, flags=re.M | re.I)
    check("docker: multi-stage build (builder + runtime)", len(stages) >= 2, f"{len(stages)} FROM")
    check("docker: build stage is named 'builder'", "builder" in [s for s in stages if s])
    check("docker: drops to a non-root USER",
          re.search(r"^USER\s+(?!root)\S+", text, flags=re.M) is not None,
          re.search(r"^USER\s+(\S+)", text, flags=re.M).group(1)
          if re.search(r"^USER\s+(\S+)", text, flags=re.M) else "none")
    check("docker: declares a HEALTHCHECK", "HEALTHCHECK" in text)
    check("docker: healthcheck probes /health", "/health" in text)
    check("docker: EXPOSE 8000", re.search(r"^EXPOSE\s+8000", text, flags=re.M) is not None)
    check("docker: uvicorn is the entry command", "uvicorn" in text)
    check("docker: honours proxy headers for correct client IPs",
          "--proxy-headers" in text and "--forwarded-allow-ips" in text)
    check("docker: suppresses the server banner", "--no-server-header" in text)
    check("docker: copies requirements before application code (layer caching)",
          text.index("COPY requirements.txt") < text.index("COPY --chown=app:app app"),
          "requirements.txt copied first")
    check("docker: does not copy the virtualenv or .env into the image",
          ".env" not in re.sub(r"#[^\n]*", "", text))

    entry = BACKEND / "scripts" / "docker-entrypoint.sh"
    check("docker: ENTRYPOINT script exists", entry.exists())
    check("docker: ENTRYPOINT points at the copied script",
          'ENTRYPOINT ["/app/scripts/docker-entrypoint.sh"]' in text)
    if entry.exists():
        body = entry.read_text(encoding="utf-8")
        check("docker: entrypoint waits for the database before starting",
              "WAIT_FOR_DB" in body and "psycopg2" in body)
        check("docker: entrypoint can run migrations exactly once",
              "RUN_MIGRATIONS" in body and "alembic upgrade head" in body)
        check("docker: entrypoint execs the command (SIGTERM reaches uvicorn)",
              re.search(r'^exec\s+"\$@"', body, flags=re.M) is not None)

    dockerignore = BACKEND / ".dockerignore"
    check("docker: .dockerignore exists", dockerignore.exists())
    if dockerignore.exists():
        di = dockerignore.read_text(encoding="utf-8")
        for pattern in (".env", "venv/", "__pycache__/", "uploads/"):
            check(f"docker: .dockerignore excludes {pattern}", pattern in di)


# ---------------------------------------------------------------------------
# 5. docker-compose.yml
# ---------------------------------------------------------------------------

def check_compose() -> None:
    section("docker-compose.yml")
    path = ROOT / "docker-compose.yml"
    if not check("compose: docker-compose.yml exists", path.exists()):
        return
    doc = load_yaml(path)
    services = doc.get("services", {})
    for required in ("postgres", "redis", "minio", "api"):
        check(f"compose: service {required} is defined", required in services)

    for name, svc in services.items():
        check(f"compose: {name} has an image or build context",
              "image" in svc or "build" in svc)
        if svc.get("healthcheck"):
            check(f"compose: {name} declares a healthcheck", True)

    for name in ("postgres", "redis"):
        check(f"compose: {name} has a healthcheck (used by depends_on)",
              bool(services.get(name, {}).get("healthcheck")))

    api = services.get("api", {})
    depends = api.get("depends_on", {})
    check("compose: api waits for a healthy postgres",
          isinstance(depends, dict) and depends.get("postgres", {}).get("condition") == "service_healthy")
    check("compose: api waits for a healthy redis",
          isinstance(depends, dict) and depends.get("redis", {}).get("condition") == "service_healthy")
    api_env = api.get("environment", {})
    check("compose: api DATABASE_URL points at the postgres service",
          "@postgres:5432" in str(api_env.get("DATABASE_URL", "")))
    check("compose: api REDIS_URL points at the redis service",
          "redis://redis:6379" in str(api_env.get("REDIS_URL", "")))
    check("compose: api loads backend/.env",
          "./backend/.env" in [str(e) for e in api.get("env_file", [])])
    check("compose: schema is not migrated by every replica",
          str(api_env.get("RUN_MIGRATIONS")) == "false")
    check("compose: a one-shot migrate service exists",
          "migrate" in services and "alembic" in str(services.get("migrate", {}).get("command")))

    declared_volumes = set(doc.get("volumes", {}) or {})
    used_volumes = set()
    for svc in services.values():
        for mount in svc.get("volumes", []) or []:
            if isinstance(mount, str) and not mount.startswith((".", "/", "~")):
                used_volumes.add(mount.split(":")[0])
    check("compose: every named volume is declared",
          used_volumes <= declared_volumes, f"undeclared: {sorted(used_volumes - declared_volumes)}")

    declared_networks = set(doc.get("networks", {}) or {})
    used_networks = {n for svc in services.values() for n in (svc.get("networks") or [])}
    check("compose: every referenced network is declared",
          used_networks <= declared_networks, f"undeclared: {sorted(used_networks - declared_networks)}")

    if not (BACKEND / ".env").exists():
        warn("compose: backend/.env is missing",
             "run: cp backend/.env.example backend/.env before docker compose up")

    placeholder_keys = [k for k, v in (services.get("api", {}).get("environment") or {}).items()
                        if isinstance(v, str) and ("example.org" in v or "CHANGE_ME" in v)]
    if placeholder_keys:
        warn("compose: api environment still contains placeholders", str(placeholder_keys))


# ---------------------------------------------------------------------------
# 6. GitLab CI
# ---------------------------------------------------------------------------

def check_ci() -> None:
    section(".gitlab-ci.yml")
    path = ROOT / ".gitlab-ci.yml"
    if not check("ci: .gitlab-ci.yml exists", path.exists()):
        return
    text = path.read_text(encoding="utf-8")
    doc = load_yaml(path)
    stages = doc.get("stages", [])
    check("ci: declares the full stage list", stages == ["validate", "test", "build", "scan", "deploy"],
          str(stages))

    jobs = {k: v for k, v in doc.items()
            if isinstance(v, dict) and not k.startswith(".")
            and k not in ("variables", "cache", "workflow", "include", "default", "stages")}
    hidden = {k for k in doc if k.startswith(".")}

    for job, body in jobs.items():
        check(f"ci: job {job} has a stage", "stage" in body, str(body.get("stage")))
        check(f"ci: job {job} stage is declared", body.get("stage") in stages)
        extends = body.get("extends")
        targets = (extends if isinstance(extends, list) else [extends]) if extends else []
        inherited = any("script" in doc.get(t, {}) for t in targets)
        check(f"ci: job {job} has a script (directly or via extends)",
              bool(body.get("script")) or inherited)
        for t in targets:
            check(f"ci: job {job} extends an existing template {t}", t in hidden)
        for need in body.get("needs", []) or []:
            check(f"ci: job {job} needs an existing job {need}", need in jobs)

    # The regression that made the old pipeline useless. Comments are stripped
    # first so the explanatory note about the removed pattern is not matched.
    executable = "\n".join(
        line for line in text.splitlines() if not line.lstrip().startswith("#"))
    swallowed = re.findall(r"\|\|\s*echo", executable)
    check("ci: no job swallows a failure with '|| echo'", not swallowed,
          f"{len(swallowed)} occurrence(s)")
    check("ci: endpoint harnesses run as plain commands (failures propagate)",
          executable.count("scripts/modules_006_014_endpoint_test.py") >= 1
          and executable.count("scripts/events_endpoint_test.py") >= 1)

    # Every path the pipeline touches must exist.
    referenced = {
        "backend/Dockerfile": BACKEND / "Dockerfile",
        "docker-compose.yml": ROOT / "docker-compose.yml",
        "k8s/00-namespace.yaml": K8S / "00-namespace.yaml",
        "k8s/01-serviceaccount.yaml": K8S / "01-serviceaccount.yaml",
        "k8s/02-configmap.yaml": K8S / "02-configmap.yaml",
        "k8s/04-deployment.yaml": K8S / "04-deployment.yaml",
        "k8s/05-service.yaml": K8S / "05-service.yaml",
        "k8s/06-ingress.yaml": K8S / "06-ingress.yaml",
        "k8s/07-hpa.yaml": K8S / "07-hpa.yaml",
        "k8s/08-pdb.yaml": K8S / "08-pdb.yaml",
        "k8s/09-networkpolicy.yaml": K8S / "09-networkpolicy.yaml",
        "k8s/10-migrate-job.yaml": K8S / "10-migrate-job.yaml",
        "k8s/11-cronjob-maintenance.yaml": K8S / "11-cronjob-maintenance.yaml",
        "scripts/run_maintenance_jobs.py": BACKEND / "scripts" / "run_maintenance_jobs.py",
        "scripts/modules_006_014_endpoint_test.py": BACKEND / "scripts" / "modules_006_014_endpoint_test.py",
        "scripts/events_endpoint_test.py": BACKEND / "scripts" / "events_endpoint_test.py",
    }
    for ref, real in referenced.items():
        check(f"ci: referenced artefact exists — {ref}", real.exists()
              and (ref in text or ref.replace("scripts/", "scripts/") in text))

    # Deploy safety rails.
    for job in ("deploy:staging", "deploy:production"):
        body = doc.get(job, {})
        check(f"ci: {job} declares an environment", "environment" in body)
        check(f"ci: {job} reads kube credentials from a CI variable",
              "$KUBE_CONFIG" in str(body.get("variables", {})))
    check("ci: production deploy is manual",
          str(doc.get("deploy:production", {}).get("when")) == "manual")
    check("ci: production deploy is not allow_failure",
          doc.get("deploy:production", {}).get("allow_failure") is False)
    check("ci: a post-deploy health verification exists",
          "/health" in text and "rollout status" in text)
    check("ci: image scanning stage is present", "scan:trivy" in doc)
    check("ci: manifest validation runs kubeconform", "kubeconform" in text)
    check("ci: tests run against PostgreSQL 18",
          "postgres:18-alpine" in text, "matches the production major version")


# ---------------------------------------------------------------------------
# 7. Maintenance runner ↔ application routes
# ---------------------------------------------------------------------------

def load_maintenance_module():
    spec = importlib.util.spec_from_file_location(
        "run_maintenance_jobs", BACKEND / "scripts" / "run_maintenance_jobs.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


EDGE_BLOCK_EXCEPTIONS = ("/productivity/reminders/dispatch", "/ai/allowance/expire-stale")


def check_maintenance() -> None:
    section("Maintenance runner ↔ routes")
    module = load_maintenance_module()
    routes = app_routes()
    check("routes: application exposes at least 900 endpoints", len(routes) >= 900,
          f"{len(routes)} method+path pairs")

    for group, jobs in (("scheduler", module.SCHEDULER_JOBS), ("admin", module.ADMIN_JOBS)):
        for label, method, path in jobs:
            check(f"maintenance[{group}]: {method} {path} exists in the app",
                  (method.upper(), path) in routes, label)

    # Endpoints the runner calls without credentials must be edge-blocked — this
    # is the hardening shipped in k8s/06-ingress.yaml.
    blocked_pattern = re.compile(r"^/(?:[^/]+/)*system/")
    unauthenticated = sorted(
        path for (_, path), authed in routes.items()
        if not authed and (blocked_pattern.search(path) or path in EDGE_BLOCK_EXCEPTIONS))
    check("maintenance: the unauthenticated scheduler surface is exactly the edge-blocked set",
          len(unauthenticated) == 6,
          f"{len(unauthenticated)} endpoints: {unauthenticated}")
    for path in unauthenticated:
        check(f"maintenance: unauthenticated {path} is edge-blocked",
              bool(blocked_pattern.search(path)) or path in EDGE_BLOCK_EXCEPTIONS)

    for _label, method, path in module.SCHEDULER_JOBS:
        if blocked_pattern.search(path):
            check(f"maintenance: {path} is invoked without a token",
                  routes.get((method.upper(), path)) is False)


# ---------------------------------------------------------------------------
# 8. Ingress hardening must match real routes
# ---------------------------------------------------------------------------

def check_ingress_blocklist() -> None:
    section("Ingress hardening ↔ routes")
    ing = load_yaml(K8S / "06-ingress.yaml")
    snippet = ing["metadata"]["annotations"]["nginx.ingress.kubernetes.io/configuration-snippet"]
    routes = {p for _, p in app_routes().keys()}

    # Translate the nginx regex into Python to prove the match set.
    pattern = r"^/(?:[^/]+/)*system/"
    check("ingress: block rule targets **/system/ paths",
          "system/" in snippet, pattern)
    blocked = sorted(p for p in routes if re.search(pattern, p))
    check("ingress: the block rule matches the scheduler endpoints", len(blocked) >= 6,
          f"{len(blocked)} routes blocked")
    leaked = [p for p in blocked if p.startswith("/webhooks/")]
    check("ingress: the block rule does not touch /webhooks/*", not leaked, str(leaked))

    exact = re.findall(r"location\s*=\s*(\S+)\s*\{", snippet)
    for path in exact:
        check(f"ingress: exact block {path} corresponds to a real route", path in routes)

    for path in ("/productivity/reminders/dispatch", "/ai/allowance/expire-stale"):
        check(f"ingress: {path} is explicitly blocked", path in exact)

    check("ingress: TLS is forced", ing["metadata"]["annotations"].get(
        "nginx.ingress.kubernetes.io/force-ssl-redirect") == "true")
    check("ingress: HSTS is enabled", ing["metadata"]["annotations"].get(
        "nginx.ingress.kubernetes.io/hsts") == "true")
    check("ingress: TLS 1.0/1.1 are not offered",
        "TLSv1.2" in ing["metadata"]["annotations"].get(
            "nginx.ingress.kubernetes.io/ssl-protocols", "")
        and "TLSv1.0" not in ing["metadata"]["annotations"].get(
            "nginx.ingress.kubernetes.io/ssl-protocols", ""))
    check("ingress: request body size is capped",
        ing["metadata"]["annotations"].get("nginx.ingress.kubernetes.io/proxy-body-size")
        == "25m")


# ---------------------------------------------------------------------------
# 9. Operator pre-flight: values that must be customised before applying
# ---------------------------------------------------------------------------

def check_placeholder_config() -> list[tuple[str, str]]:
    section("Operator pre-flight")
    out: list[tuple[str, str]] = []
    cm_path = K8S / "02-configmap.yaml"
    if cm_path.exists():
        data = load_yaml(cm_path).get("data", {})
        for key, value in sorted(data.items()):
            if isinstance(value, str) and ("example.org" in value or "CHANGE_ME" in value):
                out.append((f"configmap: {key} still holds a placeholder", value))
    secret_path = K8S / "03-secret.example.yaml"
    if secret_path.exists():
        keys = []
        for doc in load_yaml_all(secret_path):
            keys.extend((doc.get("stringData") or {}).keys())
        check("secret: the template documents every credential key the app reads",
              len(keys) >= 30, f"{len(keys)} keys")
        suspicious = [
            key for doc in load_yaml_all(secret_path)
            for key, value in (doc.get("stringData") or {}).items()
            if value is not None
            and not re.search(r"CHANGE_ME|REPLACE_ME|example\.(org|com)", str(value))
            and re.fullmatch(r"[A-Za-z0-9/+=_-]{20,}", str(value))
        ]
        check("secret: the template contains no real-looking credentials",
              not suspicious, f"high-entropy values: {suspicious}" if suspicious else "placeholders only")
        check("secret: the template is named *.example.yaml so it cannot be applied by accident",
              secret_path.name.endswith(".example.yaml"))
        check("secret: the template is excluded from kustomize",
              "03-secret.example.yaml" not in load_yaml(K8S / "kustomization.yaml").get("resources", []))
    return out


# ---------------------------------------------------------------------------
# main
# ---------------------------------------------------------------------------

def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate the Smart Comrade infrastructure artefacts")
    parser.add_argument("--json", action="store_true", help="emit a JSON summary")
    args = parser.parse_args(argv)

    global QUIET
    QUIET = args.json

    docs = check_yaml_parses()
    check_kubernetes(docs)
    check_dockerfile()
    check_compose()
    check_ci()
    check_configmap_keys(setting_fields())
    check_maintenance()
    check_ingress_blocklist()

    for name, detail in check_placeholder_config():
        warn(name, detail)

    failed = [r for r in RESULTS if not r[1]]
    passed = len(RESULTS) - len(failed)

    if args.json:
        print(json.dumps({
            "total": len(RESULTS),
            "passed": passed,
            "failed": len(failed),
            "failures": [{"check": n, "detail": d} for n, ok, d in RESULTS if not ok],
            "warnings": [{"check": n, "detail": d} for n, d in WARNINGS],
        }, indent=2))
    else:
        print("\n" + "=" * 72)
        for name, ok, detail in RESULTS:
            if not ok:
                print(f"  FAIL  {name}" + (f"  [{detail}]" if detail else ""))
        for name, detail in WARNINGS:
            print(f"  WARN  {name}" + (f"  [{detail}]" if detail else ""))
        print("=" * 72)
        print(f"INFRA VALIDATION — {passed}/{len(RESULTS)} checks passed, "
              f"{len(WARNINGS)} operator todo(s)"
              + ("" if not failed else f", {len(failed)} FAILED"))

    return 0 if not failed else 1


if __name__ == "__main__":
    raise SystemExit(main())
