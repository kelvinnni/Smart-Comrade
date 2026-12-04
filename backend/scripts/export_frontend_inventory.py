"""Export the real backend route inventory and frontend screen registry.

This script reads the live FastAPI route table and the two frontend route
registries, then writes the integration documents. It does not guess at
capabilities: a route appears only if it is registered in the application.

Run from the backend directory:
    venv/Scripts/python.exe scripts/export_frontend_inventory.py
"""
from __future__ import annotations

import re
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

from app.main import app

ROOT = Path(__file__).resolve().parents[2]
DOCS = ROOT / "docs" / "integration"
FLUTTER_ROUTER = ROOT / "frontend" / "flutter" / "lib" / "core" / "routing" / "app_router.dart"
PWA_ROUTES = ROOT / "frontend" / "pwa" / "src" / "App.jsx"
DART_CATALOG = ROOT / "frontend" / "flutter" / "lib" / "features" / "catalog" / "generated_resource_catalog.dart"
JS_CATALOG = ROOT / "frontend" / "pwa" / "src" / "catalog" / "generatedResources.js"

# Ownership rules from the screen-ownership mandate. Anything not listed is a
# platform/administrative concern and is PWA or backend-only.
FLUTTER_PREFIXES = {
    "academic", "announcements", "assessments", "attempts", "auth", "clubs",
    "communities", "conversations", "elections", "events", "files", "forums",
    "groups", "impeachments", "meetings", "mentors", "mentorships",
    "mentorship-goals", "mentorship-sessions", "messages", "notifications",
    "opportunities", "portfolio", "productivity", "projects", "question-banks",
    "replies", "reports", "results", "search", "showcase", "solo", "topics",
    "unit-offerings", "unit-representatives", "units", "uploads", "me",
}
PWA_ONLY_PREFIXES = {
    "admin", "analytics", "ai-logs", "break-glass", "cascade", "external",
    "external-abuse-signals", "external-moderation", "external-relationships",
    "financial", "hosting", "institutions", "lecturers", "schools", "webhooks",
    "verification", "agreements", "sponsorships", "challenges", "incubation",
}


def routes() -> list[tuple[str, str, str]]:
    rows: list[tuple[str, str, str]] = []
    for route in app.routes:
        methods = getattr(route, "methods", None)
        path = getattr(route, "path", "")
        if not methods or not path.startswith("/api/v1/"):
            continue
        method = ",".join(sorted(m for m in methods if m not in {"HEAD", "OPTIONS"}))
        rows.append((method, path, getattr(route, "endpoint", "").__name__))
    return sorted(rows, key=lambda row: (row[1], row[0]))


def module_of(path: str) -> str:
    parts = path.split("/")
    return parts[3] if len(parts) > 3 else "root"


def owner_of(prefix: str) -> str:
    if prefix in PWA_ONLY_PREFIXES:
        return "PWA"
    if prefix in FLUTTER_PREFIXES:
        return "Flutter + PWA"
    return "PWA / backend-only"


def write_backend_inventory(rows: list[tuple[str, str, str]]) -> None:
    grouped: dict[str, list[tuple[str, str, str]]] = defaultdict(list)
    for row in rows:
        grouped[module_of(row[1])].append(row)

    lines = [
        "# Backend API inventory",
        "",
        f"Generated from the live FastAPI route table on "
        f"{datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}.",
        "",
        f"Canonical `/api/v1` routes: **{len(rows)}** across **{len(grouped)}** "
        "top-level module prefixes.",
        "",
        "A registered route is not proof of a working business workflow. "
        "Permissions are enforced by the handler dependencies and are not "
        "restated here.",
        "",
        "## Routes by module",
        "",
        "| Module | Routes | Ownership |",
        "| --- | --- | --- |",
    ]
    for prefix in sorted(grouped):
        lines.append(f"| `{prefix}` | {len(grouped[prefix])} | {owner_of(prefix)} |")

    lines += ["", "## Endpoint detail", ""]
    for prefix in sorted(grouped):
        lines += [f"### `{prefix}`", "", "| Method | Path | Handler |", "| --- | --- | --- |"]
        for method, path, handler in grouped[prefix]:
            lines.append(f"| {method} | `{path}` | `{handler}` |")
        lines.append("")

    (DOCS / "backend-api-inventory.md").write_text("\n".join(lines), encoding="utf-8")


def _go_routes() -> list[tuple[str, str]]:
    text = FLUTTER_ROUTER.read_text(encoding="utf-8")
    pattern = re.compile(
        r"path:\s*Routes\.(\w+),\s*builder:\s*\(_,?\s*\w*\)\s*=>\s*(?:const\s+)?(\w+)",
        re.S,
    )
    return [(m.group(1), m.group(2)) for m in pattern.finditer(text)]


def _pwa_routes() -> list[tuple[str, str]]:
    text = PWA_ROUTES.read_text(encoding="utf-8")
    pattern = re.compile(r'<Route\s+path="([^"]*)"\s+element=\{<(\w+)')
    return [(m.group(1), m.group(2)) for m in pattern.finditer(text)]


def write_screen_inventory(go: list[tuple[str, str]], pwa: list[tuple[str, str]]) -> None:
    lines = [
        "# Screen inventory (registered routes)",
        "",
        f"Generated {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')} "
        "from `frontend/flutter/lib/core/routing/app_router.dart` and "
        "`frontend/pwa/src/App.jsx`.",
        "",
        "Registration proves the route exists. Verification status is tracked "
        "in `docs/testing/test-execution-report.md`; this table does not claim "
        "that a registered screen passed a workflow test.",
        "",
        "## Flutter student application",
        "",
        f"Registered route constants found: **{len(go)}**.",
        "",
        "| Route constant | Screen widget |",
        "| --- | --- |",
    ]
    for constant, widget in go:
        lines.append(f"| `Routes.{constant}` | `{widget}` |")

    lines += [
        "",
        "## React PWA",
        "",
        f"Registered routes found: **{len(pwa)}**.",
        "",
        "| Path | Element |",
        "| --- | --- |",
    ]
    for path, element in pwa:
        lines.append(f"| `/{path}` | `{element}` |")

    dart_slugs = re.findall(r"slug: '([^']+)'", DART_CATALOG.read_text(encoding="utf-8")) if DART_CATALOG.exists() else []
    js_slugs = re.findall(r"slug: '([^']+)'", JS_CATALOG.read_text(encoding="utf-8")) if JS_CATALOG.exists() else []
    lines += [
        "",
        "## Generated record screens",
        "",
        "One canonical record screen per backend collection contract, generated by",
        "`backend/scripts/generate_screen_catalog.py`. Each entry is reachable at",
        "`/app/records/<slug>` in the PWA (Flutter: `/app/records/<slug>`), and loads the",
        "real `GET` collection listed in `backend-api-inventory.md`. These are list/detail",
        "screens, not bespoke workflows.",
        "",
        f"| Application | Generated record screens |",
        "| --- | --- |",
        f"| Flutter | {len(dart_slugs)} |",
        f"| PWA | {len(js_slugs)} |",
        "",
    ]
    lines.append("")

    (DOCS / "screen-inventory.md").write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    DOCS.mkdir(parents=True, exist_ok=True)
    rows = routes()
    write_backend_inventory(rows)
    write_screen_inventory(_go_routes(), _pwa_routes())
    print(f"backend routes: {len(rows)}")
    print(f"flutter routes: {len(_go_routes())}")
    print(f"pwa routes: {len(_pwa_routes())}")
    print(f"written to {DOCS}")


if __name__ == "__main__":
    main()
