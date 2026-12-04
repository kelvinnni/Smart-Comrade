"""Document -> Flutter -> backend conformance test.

Static mode (default) needs no database:

    backend/venv/Scripts/python.exe scripts/conformance_test.py

Runtime mode also signs in the seeded student and calls read-only endpoints:

    backend/venv/Scripts/python.exe scripts/conformance_test.py --runtime

Outputs:
    docs/CONFORMANCE_REPORT.md
    docs/conformance/results.json

Exit status is 0 unless --strict is passed and a hard contract check fails.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BACKEND = ROOT / "backend"
FLUTTER_LIB = ROOT / "frontend" / "flutter" / "lib"
PWA_SRC = ROOT / "frontend" / "pwa" / "src"
CATALOG_PATH = ROOT / "docs" / "conformance" / "requirements.json"
REPORT_PATH = ROOT / "docs" / "CONFORMANCE_REPORT.md"
RESULTS_PATH = ROOT / "docs" / "conformance" / "results.json"

sys.path.insert(0, str(BACKEND))

STUDENT_PREFIXES = (
    "/auth",
    "/academic",
    "/groups",
    "/group-",
    "/communities",
    "/conversations",
    "/events",
    "/elections",
    "/notifications",
    "/announcements",
    "/files",
    "/topics",
    "/unit-",
    "/clubs",
    "/mentorship",
    "/productivity",
    "/opportunities",
    "/projects",
    "/project-",
    "/portfolio",
    "/showcase",
    "/awards",
    "/institutions/me",
    "/financial/subscriptions/me",
)

HELPERS = {"_list": "GET", "_safe": "GET", "_map": "GET", "_getMap": "GET", "_getList": "GET"}


@dataclass
class ApiCall:
    method: str
    path: str
    source: str
    matched: str | None = None
    failure: str | None = None


@dataclass
class ModuleResult:
    module: int
    name: str
    area: str
    pwa_bound: bool
    doc: str
    screens_expected: list[str]
    screens_found: list[str]
    routes_expected: list[str]
    routes_found: list[str]
    routes_mapped: list[str]
    backend_expected: list[tuple[str, str]]
    backend_found: list[tuple[str, str]]
    backend_linked: list[tuple[str, str]]
    result: str = "partial"
    gaps: list[str] = field(default_factory=list)
    manual_checks: list[str] = field(default_factory=list)


def load_catalog() -> dict:
    return json.loads(CATALOG_PATH.read_text(encoding="utf-8"))


def dart_files() -> list[Path]:
    return sorted(FLUTTER_LIB.rglob("*.dart"))


def parse_screens(files: list[Path]) -> dict[str, str]:
    screens: dict[str, str] = {}
    pattern = re.compile(r"^class\s+_?([A-Za-z0-9_]+Screen)\b", re.MULTILINE)
    for file in files:
        text = file.read_text(encoding="utf-8")
        for match in pattern.finditer(text):
            name = match.group(1)
            source = file.relative_to(ROOT).as_posix()
            screens.setdefault(name, source)
    return screens


def parse_route_constants() -> dict[str, str]:
    text = (FLUTTER_LIB / "core" / "routes.dart").read_text(encoding="utf-8")
    pattern = re.compile(r"static const\s+([A-Za-z0-9_]+)\s*=\s*'([^']*)'")
    return {match.group(1): match.group(2) for match in pattern.finditer(text)}


def parse_route_cases() -> set[str]:
    text = (FLUTTER_LIB / "main.dart").read_text(encoding="utf-8")
    return set(re.findall(r"case Routes\.([A-Za-z0-9_]+):", text))


def read_dart_string(text: str, start: int) -> tuple[str, int]:
    """Read a Dart string beginning at text[start] (a quote).

    Handles escapes and ${...} interpolation, including nested quotes.
    """
    quote = text[start]
    i = start + 1
    out: list[str] = []
    while i < len(text):
        char = text[i]
        if char == "\\":
            out.append(text[i : i + 2])
            i += 2
            continue
        if char == quote:
            return "".join(out), i + 1
        if char == "$" and i + 1 < len(text) and text[i + 1] == "{":
            depth = 0
            j = i + 1
            while j < len(text):
                current = text[j]
                if current == "{":
                    depth += 1
                elif current == "}":
                    depth -= 1
                    if depth == 0:
                        break
                elif current in "'\"":
                    _, j = read_dart_string(text, j)
                    continue
                j += 1
            out.append("${...}")
            i = j + 1
            continue
        out.append(char)
        i += 1
    return "".join(out), i


def normalise_path(path: str) -> str:
    path = path.strip()
    path = re.sub(r"\$\{[^}]*\}", "{}", path)
    path = re.sub(r"\$[A-Za-z_][A-Za-z0-9_]*", "{}", path)
    path = re.sub(r"\{[^}]+\}", "{}", path)
    path = path.split("?", 1)[0]
    if not path.startswith("/"):
        path = "/" + path
    return path.rstrip("/") or "/"


def path_regex(path: str) -> re.Pattern[str]:
    escaped = re.escape(normalise_path(path))
    escaped = escaped.replace(re.escape("{}"), r"[^/]+")
    return re.compile("^" + escaped + "$")


def pwa_files() -> list[Path]:
    files: list[Path] = []
    for pattern in ("*.js", "*.jsx", "*.mjs"):
        files.extend(PWA_SRC.rglob(pattern))
    return sorted(
        file for file in files if ".test." not in file.name and "__tests__" not in file.parts
    )


def parse_pwa_calls(files: list[Path]) -> list[ApiCall]:
    calls: list[ApiCall] = []
    pattern = re.compile(r"\bapi\.(get|post|put|patch|delete)\(\s*")
    for file in files:
        text = file.read_text(encoding="utf-8")
        for match in pattern.finditer(text):
            i = match.end()
            while i < len(text) and text[i].isspace():
                i += 1
            if i >= len(text) or text[i] not in "'\"`":
                continue
            raw, _ = read_dart_string(text, i)
            if not raw.startswith("/"):
                continue
            line = text.count("\n", 0, match.start()) + 1
            calls.append(
                ApiCall(
                    method=match.group(1).upper(),
                    path=normalise_path(raw),
                    source=f"{file.relative_to(ROOT).as_posix()}:{line}",
                )
            )
    unique: dict[tuple[str, str], ApiCall] = {}
    for call in calls:
        unique.setdefault((call.method, call.path), call)
    return sorted(unique.values(), key=lambda c: (c.method, c.path))


def parse_api_calls(files: list[Path]) -> list[ApiCall]:
    calls: list[ApiCall] = []
    direct = re.compile(r"(?:ApiClient\.instance|_api)\.(get|post|patch|delete)\(")
    helper = re.compile(r"\b(" + "|".join(HELPERS) + r")\(")
    for file in files:
        text = file.read_text(encoding="utf-8")
        for pattern, source_type in ((direct, "direct"), (helper, "helper")):
            for match in pattern.finditer(text):
                i = match.end()
                while i < len(text) and text[i].isspace():
                    i += 1
                if i >= len(text) or text[i] not in "'\"":
                    continue
                raw, _ = read_dart_string(text, i)
                if not raw.startswith("/"):
                    continue
                method = (
                    match.group(1).upper()
                    if source_type == "direct"
                    else HELPERS[match.group(1)]
                )
                line = text.count("\n", 0, match.start()) + 1
                calls.append(
                    ApiCall(
                        method=method,
                        path=normalise_path(raw),
                        source=f"{file.relative_to(ROOT).as_posix()}:{line}",
                    )
                )
    unique: dict[tuple[str, str], ApiCall] = {}
    for call in calls:
        unique.setdefault((call.method, call.path), call)
    return sorted(unique.values(), key=lambda c: (c.method, c.path))


def backend_routes() -> dict[tuple[str, str], str]:
    from app.main import app
    from fastapi.routing import APIRoute

    routes: dict[tuple[str, str], str] = {}
    for route in app.routes:
        if not isinstance(route, APIRoute):
            continue
        if not route.path.startswith("/api/v1"):
            continue
        path = route.path[len("/api/v1") :] or "/"
        for method in route.methods:
            if method in {"HEAD", "OPTIONS"}:
                continue
            routes[(method, path)] = route.name
    return routes


def route_exists(routes: dict[tuple[str, str], str], method: str, path: str) -> bool:
    return (method.upper(), path) in routes


def link_api_calls(calls: list[ApiCall], routes: dict[tuple[str, str], str]) -> None:
    for call in calls:
        exact = route_exists(routes, call.method, call.path)
        if exact:
            call.matched = f"{call.method} {call.path}"
            continue
        regex = path_regex(call.path)
        same_method = sorted(
            ((m, p) for (m, p) in routes if m == call.method and regex.match(p)),
            key=lambda item: ("{" not in item[1], item[1]),
        )
        if same_method:
            call.matched = f"{same_method[0][0]} {same_method[0][1]}"
            continue
        same_path = [(m, p) for (m, p) in routes if p == call.path]
        if same_path:
            call.failure = (
                "method-mismatch: path exists for " + ", ".join(sorted({m for m, _ in same_path}))
            )
            continue
        first = "/" + call.path.strip("/").split("/", 1)[0]
        near = [
            (m, p)
            for (m, p) in routes
            if p == first and m == call.method
        ]
        if near:
            call.failure = "path-shape-mismatch: nearest is " + ", ".join(
                f"{m} {p}" for m, p in sorted(near)[:3]
            )
        else:
            call.failure = "route-absent"


def call_matches(routes: dict[tuple[str, str], str], method: str, path: str) -> bool:
    if route_exists(routes, method, path):
        return True
    regex = path_regex(path)
    return any(m == method and regex.match(p) for (m, p) in routes)


def build_modules(
    catalog: dict,
    screens: dict[str, str],
    route_constants: dict[str, str],
    route_cases: set[str],
    calls: list[ApiCall],
    routes: dict[tuple[str, str], str],
) -> list[ModuleResult]:
    results: list[ModuleResult] = []
    for raw in catalog["modules"]:
        expected_screens = raw.get("screens", [])
        expected_routes = raw.get("routes", [])
        expected_backend = [tuple(item) for item in raw.get("backend", [])]
        found_screens = [name for name in expected_screens if name in screens]
        found_routes = [name for name in expected_routes if name in route_constants]
        mapped_routes = [
            name for name in expected_routes if name in route_constants and name in route_cases
        ]
        found_backend = [
            (m, p) for (m, p) in expected_backend if route_exists(routes, m, p)
        ]
        linked_backend = [
            (m, p)
            for (m, p) in expected_backend
            if any(
                call.method == m and path_regex(p).match(call.path)
                for call in calls
            )
        ]

        gaps: list[str] = []
        missing_screens = [n for n in expected_screens if n not in screens]
        missing_routes = [n for n in expected_routes if n not in route_constants]
        unmapped_routes = [
            n for n in expected_routes if n in route_constants and n not in route_cases
        ]
        missing_backend = [f"{m} {p}" for (m, p) in expected_backend if (m, p) not in found_backend]
        if missing_screens:
            gaps.append("missing screens: " + ", ".join(missing_screens))
        if missing_routes:
            gaps.append("missing route constants: " + ", ".join(missing_routes))
        if unmapped_routes:
            gaps.append("route constants without a generator case: " + ", ".join(unmapped_routes))
        if missing_backend:
            gaps.append("missing backend routes: " + ", ".join(missing_backend))
        if expected_backend and not linked_backend:
            gaps.append("no Flutter API call links to the expected backend routes")
        elif linked_backend and len(linked_backend) < len(expected_backend):
            missing_links = [
                f"{m} {p}" for (m, p) in expected_backend if (m, p) not in linked_backend
            ]
            gaps.append("backend routes not called by Flutter: " + ", ".join(missing_links))

        if not expected_screens and not expected_routes:
            result = "missing"
        elif (
            len(found_screens) == len(expected_screens)
            and len(mapped_routes) == len(expected_routes)
            and len(found_backend) == len(expected_backend)
            and linked_backend
        ):
            result = "evidence-present"
        else:
            result = "partial"

        results.append(
            ModuleResult(
                module=raw["module"],
                name=raw["name"],
                area=raw.get("area", ""),
                pwa_bound=bool(raw.get("pwa_bound")),
                doc=raw.get("doc", ""),
                screens_expected=expected_screens,
                screens_found=found_screens,
                routes_expected=expected_routes,
                routes_found=found_routes,
                routes_mapped=mapped_routes,
                backend_expected=expected_backend,
                backend_found=found_backend,
                backend_linked=linked_backend,
                result=result,
                gaps=gaps,
                manual_checks=raw.get("manual_checks", []),
            )
        )
    return results


def runtime_smoke(catalog: dict) -> list[dict]:
    from fastapi.testclient import TestClient
    from app.main import app

    checks: list[dict] = []
    password = os.environ.get("FIXTURE_STUDENT_PASSWORD", "FixturePass123!")
    client = TestClient(app, base_url="http://testserver")
    login = client.post(
        "/api/v1/auth/login",
        json={"email": "student.fixture@smartcomrade.app", "password": password},
    )
    if login.status_code != 200:
        return [
            {
                "method": "POST",
                "path": "/auth/login",
                "status": login.status_code,
                "result": "FAIL",
                "detail": login.text[:180],
            }
        ]
    token = login.json().get("access_token")
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    for method, path in catalog.get("smoke", []):
        url = path if path == "/health" else f"/api/v1{path}"
        try:
            response = client.request(method, url, headers=headers)
            status = response.status_code
            result = "PASS" if 200 <= status < 300 else ("WARN" if status in (401, 403, 404) else "FAIL")
            detail = "" if result == "PASS" else response.text[:180]
        except Exception as error:  # runtime probe must not crash the report
            status = 0
            result = "FAIL"
            detail = f"{type(error).__name__}: {error}"[:180]
        checks.append(
            {"method": method, "path": path, "status": status, "result": result, "detail": detail}
        )
    client.post("/api/v1/auth/logout", headers=headers)
    return checks


def table(headers: list[str], rows: list[list[str]]) -> str:
    lines = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join("---" for _ in headers) + " |",
    ]
    for row in rows:
        lines.append("| " + " | ".join(str(cell).replace("\n", " ") for cell in row) + " |")
    return "\n".join(lines)


def render_report(
    catalog: dict,
    modules: list[ModuleResult],
    calls: list[ApiCall],
    pwa_calls: list[ApiCall],
    routes: dict[tuple[str, str], str],
    runtime: list[dict] | None,
) -> str:
    failures = [call for call in calls if call.failure]
    pwa_failures = [call for call in pwa_calls if call.failure]
    totals = {
        "modules": len(modules),
        "evidence_complete": sum(m.result == "evidence-present" for m in modules),
        "partial": sum(m.result == "partial" for m in modules),
        "missing": sum(m.result == "missing" for m in modules),
        "screens": sum(len(m.screens_found) for m in modules),
        "backend_expected": sum(len(m.backend_expected) for m in modules),
        "backend_found": sum(len(m.backend_found) for m in modules),
        "backend_linked": sum(len(m.backend_linked) for m in modules),
        "api_calls": len(calls),
        "contract_failures": len(failures),
        "pwa_calls": len(pwa_calls),
        "pwa_failures": len(pwa_failures),
        "runtime_pass": sum(row["result"] == "PASS" for row in (runtime or [])),
        "runtime_warn": sum(row["result"] == "WARN" for row in (runtime or [])),
        "runtime_fail": sum(row["result"] == "FAIL" for row in (runtime or [])),
        "routes": len(routes),
    }
    student_routes = [
        (m, p) for (m, p) in routes if any(p.startswith(prefix) for prefix in STUDENT_PREFIXES)
    ]

    lines: list[str] = []
    lines.append("# Flutter, Backend and Document Conformance Test")
    lines.append("")
    lines.append(f"Generated: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}")
    lines.append("")
    lines.append(
        "This is a repeatable evidence check, not a claim that every module is complete. "
        "`evidence-present` means the documented screens, named routes, backend routes and "
        "at least one Flutter-to-backend link are present. It still needs the manual checks "
        "in each module before a module can be called Implemented."
    )
    lines.append("")
    lines.append("## Summary")
    lines.append("")
    lines.append(
        table(
            ["Metric", "Value"],
            [
                ["Documented modules", totals["modules"]],
                ["Modules with all expected evidence present", totals["evidence_complete"]],
                ["Partial modules", totals["partial"]],
                ["Missing modules", totals["missing"]],
                ["Unique screen widgets referenced by the catalog", totals["screens"]],
                ["Expected backend routes found", f"{totals['backend_found']} / {totals['backend_expected']}"],
                ["Expected routes linked to a Flutter call", f"{totals['backend_linked']} / {totals['backend_expected']}"],
                ["Flutter API calls checked", totals["api_calls"]],
                ["Flutter contract failures", totals["contract_failures"]],
                ["PWA API calls checked", totals["pwa_calls"]],
                ["PWA contract failures", totals["pwa_failures"]],
                [
                    "Runtime smoke (student)",
                    f"{totals['runtime_pass']} pass / {totals['runtime_warn']} warn / {totals['runtime_fail']} fail"
                    if runtime is not None
                    else "not run",
                ],
                ["Canonical /api/v1 routes", totals["routes"]],
                ["Heuristic student-facing routes", len(student_routes)],
            ],
        )
    )
    lines.append("")
    lines.append("## Current findings")
    lines.append("")
    if failures:
        lines.append(f"- {len(failures)} Flutter API calls have no matching backend method/path.")
    if runtime is not None:
        bad = [row for row in runtime if row["result"] != "PASS"]
        if bad:
            lines.append(
                f"- Runtime smoke: {len(bad)} of {len(runtime)} student checks need attention "
                f"({sum(row['result'] == 'WARN' for row in runtime)} warn, "
                f"{sum(row['result'] == 'FAIL' for row in runtime)} fail)."
            )
    for m in modules:
        if m.result in {"partial", "missing"}:
            lines.append(f"- Module {m.module} {m.name}: **{m.result}**.")
    lines.append("")
    lines.append(
        "The static result is evidence of wiring, not proof of correct behaviour. The manual "
        "checks under each module and the runtime smoke results still decide whether a module "
        "is Implemented."
    )
    lines.append("")
    lines.append("## Hard contract failures")
    lines.append("")
    if failures:
        lines.append(
            table(
                ["Method", "Flutter path", "Source", "Diagnosis"],
                [[c.method, c.path, c.source, c.failure or ""] for c in failures],
            )
        )
        lines.append("")
        lines.append(
            "These are calls that cannot work against the current canonical backend surface. "
            "They are the first items a screen/service test should resolve."
        )
    else:
        lines.append("No Flutter API call failed the method/path contract check.")
    lines.append("")
    lines.append("## Module evidence")
    lines.append("")
    lines.append(
        table(
            ["#", "Module", "Screens", "Routes", "Backend", "Linked", "Result", "Gaps"],
            [
                [
                    m.module,
                    m.name,
                    f"{len(m.screens_found)}/{len(m.screens_expected)}",
                    f"{len(m.routes_mapped)}/{len(m.routes_expected)}",
                    f"{len(m.backend_found)}/{len(m.backend_expected)}",
                    len(m.backend_linked),
                    m.result,
                    "; ".join(m.gaps) if m.gaps else "—",
                ]
                for m in modules
            ],
        )
    )
    lines.append("")
    lines.append("## Per-module evidence and manual checks")
    lines.append("")
    for m in modules:
        lines.append(f"### {m.module}. {m.name} ({m.area})")
        lines.append("")
        lines.append(f"- Document: {m.doc}")
        lines.append(f"- Automated result: **{m.result}**")
        lines.append(
            "- Screens found: " + (", ".join(m.screens_found) if m.screens_found else "none")
        )
        lines.append(
            "- Named routes mapped: " + (", ".join(m.routes_mapped) if m.routes_mapped else "none")
        )
        lines.append(
            "- Backend routes found: "
            + (
                ", ".join(f"{method} {path}" for method, path in m.backend_found)
                if m.backend_found
                else "none"
            )
        )
        lines.append(
            "- Backend routes called by Flutter: "
            + (
                ", ".join(f"{method} {path}" for method, path in m.backend_linked)
                if m.backend_linked
                else "none"
            )
        )
        if m.gaps:
            lines.append("- Gaps: " + "; ".join(m.gaps))
        for check in m.manual_checks:
            lines.append(f"- [ ] {check}")
        lines.append("")
    lines.append("## Flutter API contract")
    lines.append("")
    lines.append(
        table(
            ["Method", "Path", "Source", "Matched backend route", "Status"],
            [
                [
                    c.method,
                    c.path,
                    c.source,
                    c.matched or "—",
                    "PASS" if c.matched else (c.failure or "FAIL"),
                ]
                for c in calls
            ],
        )
    )
    lines.append("")
    lines.append("## PWA API contract")
    lines.append("")
    if pwa_failures:
        lines.append(
            table(
                ["Method", "PWA path", "Source", "Diagnosis"],
                [[c.method, c.path, c.source, c.failure or ""] for c in pwa_failures],
            )
        )
        lines.append("")
        lines.append(
            "These PWA calls do not resolve to a canonical backend method/path. The PWA was "
            "built for a different or planned API surface in each case."
        )
    else:
        lines.append(
            f"All {len(pwa_calls)} literal PWA API calls resolve to a canonical backend method/path."
        )
    lines.append("")
    lines.append(
        table(
            ["Method", "Path", "Source", "Matched backend route", "Status"],
            [
                [
                    c.method,
                    c.path,
                    c.source,
                    c.matched or "—",
                    "PASS" if c.matched else (c.failure or "FAIL"),
                ]
                for c in pwa_calls
            ],
        )
    )
    lines.append("")
    lines.append("## App/PWA boundary (not scored against Flutter)")
    lines.append("")
    lines.append(
        table(
            ["Feature", "Document allocation"],
            [[item["feature"], item["doc"]] for item in catalog.get("pwa_boundary", [])],
        )
    )
    lines.append("")
    lines.append("## Unused student-facing backend routes")
    lines.append("")
    used = {call.matched for call in calls if call.matched}
    unused = sorted(
        f"{m} {p}" for (m, p) in student_routes if f"{m} {p}" not in used
    )
    lines.append(
        f"{len(unused)} of {len(student_routes)} heuristic student-facing routes are not "
        "called by a literal Flutter API call. This is not automatically a defect: some are "
        "admin, PWA, future or helper routes. It is the backlog for the full route appendix."
    )
    lines.append("")
    if unused:
        lines.append("<details><summary>Show first 40</summary>")
        lines.append("")
        lines.extend(f"- `{item}`" for item in unused[:40])
        lines.append("")
        lines.append("</details>")
        lines.append("")
    if runtime is not None:
        lines.append("## Runtime smoke")
        lines.append("")
        lines.append(
            table(
                ["Method", "Path", "HTTP", "Result", "Detail"],
                [
                    [row["method"], row["path"], row["status"], row["result"], row["detail"]]
                    for row in runtime
                ],
            )
        )
        lines.append("")
        lines.append(
            "Runtime smoke uses the seeded student fixture, then logs out. It is read-only "
            "apart from the session record."
        )
        lines.append("")
    else:
        lines.append("## Runtime smoke")
        lines.append("")
        lines.append(
            "Not run. Re-run with `--runtime` while the backend database is available."
        )
        lines.append("")
    lines.append("## How to run")
    lines.append("")
    lines.append("```bash")
    lines.append("cd backend")
    lines.append("venv/Scripts/python.exe scripts/conformance_test.py")
    lines.append("venv/Scripts/python.exe scripts/conformance_test.py --runtime")
    lines.append("```")
    lines.append("")
    lines.append(
        "The catalog is `docs/conformance/requirements.json`. Add a requirement there, then "
        "re-run. `--strict` exits non-zero on hard contract failures, catalog backend gaps "
        "or UI screen/route gaps."
    )
    lines.append("")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--runtime", action="store_true", help="run read-only student smoke checks")
    parser.add_argument("--strict", action="store_true", help="exit 1 on hard conformance gaps")
    parser.add_argument("--report", type=Path, default=REPORT_PATH)
    parser.add_argument("--json", type=Path, default=RESULTS_PATH)
    args = parser.parse_args()

    catalog = load_catalog()
    files = dart_files()
    screens = parse_screens(files)
    route_constants = parse_route_constants()
    route_cases = parse_route_cases()
    calls = parse_api_calls(files)
    pwa_calls = parse_pwa_calls(pwa_files())
    routes = backend_routes()

    link_api_calls(calls, routes)
    link_api_calls(pwa_calls, routes)
    modules = build_modules(catalog, screens, route_constants, route_cases, calls, routes)
    runtime = runtime_smoke(catalog) if args.runtime else None

    report = render_report(catalog, modules, calls, pwa_calls, routes, runtime)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(report, encoding="utf-8")
    args.json.parent.mkdir(parents=True, exist_ok=True)
    args.json.write_text(
        json.dumps(
            {
                "generated": datetime.now(timezone.utc).isoformat(),
                "modules": [
                    {
                        "module": m.module,
                        "name": m.name,
                        "result": m.result,
                        "screens_found": len(m.screens_found),
                        "screens_expected": len(m.screens_expected),
                        "backend_found": len(m.backend_found),
                        "backend_expected": len(m.backend_expected),
                        "backend_linked": len(m.backend_linked),
                        "gaps": m.gaps,
                    }
                    for m in modules
                ],
                "api_calls": [
                    {
                        "method": c.method,
                        "path": c.path,
                        "source": c.source,
                        "matched": c.matched,
                        "failure": c.failure,
                    }
                    for c in calls
                ],
                "pwa_api_calls": [
                    {
                        "method": c.method,
                        "path": c.path,
                        "source": c.source,
                        "matched": c.matched,
                        "failure": c.failure,
                    }
                    for c in pwa_calls
                ],
                "runtime": runtime,
            },
            indent=2,
        ),
        encoding="utf-8",
    )

    failures = [c for c in calls if c.failure]
    pwa_failures = [c for c in pwa_calls if c.failure]
    backend_gaps = sum(
        len(m.backend_expected) - len(m.backend_found) for m in modules
    )
    ui_gaps = sum(
        len(m.screens_expected) - len(m.screens_found)
        + len(m.routes_expected)
        - len(m.routes_mapped)
        for m in modules
    )
    print(f"Modules: {len(modules)} | evidence-present: {sum(m.result == 'evidence-present' for m in modules)} | partial: {sum(m.result == 'partial' for m in modules)} | missing: {sum(m.result == 'missing' for m in modules)}")
    print(f"Flutter API calls: {len(calls)} | contract failures: {len(failures)}")
    for call in failures:
        print(f"  FAIL {call.method} {call.path} ({call.source}): {call.failure}")
    print(f"PWA API calls: {len(pwa_calls)} | contract failures: {len(pwa_failures)}")
    for call in pwa_failures:
        print(f"  PWA FAIL {call.method} {call.path} ({call.source}): {call.failure}")
    if runtime is not None:
        print(
            "Runtime smoke: "
            f"{sum(row['result'] == 'PASS' for row in runtime)} pass | "
            f"{sum(row['result'] == 'WARN' for row in runtime)} warn | "
            f"{sum(row['result'] == 'FAIL' for row in runtime)} fail"
        )
        for row in runtime:
            if row["result"] != "PASS":
                print(f"  {row['result']} {row['method']} {row['path']}: HTTP {row['status']} {row['detail']}")
    print(f"Report: {args.report.relative_to(ROOT)}")
    if args.strict and (failures or pwa_failures or backend_gaps or ui_gaps):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
