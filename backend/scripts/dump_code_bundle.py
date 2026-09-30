"""
Temporary: regenerate the complete source-code bundle at the project root.

Usage (from backend/):
    python scripts/_bundle.py
"""
from __future__ import annotations

import os
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]      # smart-comrade/
BACKEND = ROOT / "backend"
OUT = ROOT / "events_code.txt"

SEP = "=" * 78

SKIP_DIRS = {"venv", "__pycache__", ".git", ".pytest_cache", ".mypy_cache",
             "node_modules", ".idea", ".vscode", "htmlcov", ".ruff_cache"}
SKIP_FILES = {".env", ".env.local", ".DS_Store"}
SKIP_SUFFIXES = {".pyc", ".pyo", ".pyd", ".so", ".dll", ".exe", ".pdf",
                 ".png", ".jpg", ".jpeg", ".gif", ".zip", ".db", ".log"}

# (section title, list of directories relative to ROOT, list of exact files)
SECTIONS: list[tuple[str, list[str], list[str]]] = [
    ("CORE + DATABASE", ["backend/app/core", "backend/app/db"], []),
    ("MODELS", ["backend/app/models"], []),
    ("SCHEMAS", ["backend/app/schemas"], []),
    ("SERVICES", ["backend/app/services"], []),
    ("API ROUTERS", ["backend/app/api"], []),
    ("UTILITIES + SEED SCRIPTS", ["backend/app/scripts", "backend/app/utils"], []),
    ("APP ENTRYPOINT", [], ["backend/app/__init__.py", "backend/app/main.py"]),
    ("TEST SCRIPTS", ["backend/scripts"],
     ["backend/dump_files.py"]),
    ("ALEMBIC MIGRATIONS", ["backend/alembic"], []),
    ("PROJECT CONFIG", [],
     ["README.md", "backend/.env.example", "backend/alembic.ini",
      "backend/requirements.txt"]),
]


def _relative(path: Path) -> str:
    return path.relative_to(ROOT).as_posix()


def _wanted(path: Path) -> bool:
    if any(part in SKIP_DIRS for part in path.parts):
        return False
    if path.name in SKIP_FILES:
        return False
    if path.suffix.lower() in SKIP_SUFFIXES:
        return False
    return True


def _collect(dirs: list[str], files: list[str]) -> list[Path]:
    found: set[Path] = set()
    for rel in dirs:
        base = ROOT / rel
        if not base.exists():
            continue
        for dirpath, dirnames, filenames in os.walk(base):
            dirnames[:] = [d for d in sorted(dirnames) if d not in SKIP_DIRS]
            here = Path(dirpath)
            for name in sorted(filenames):
                candidate = here / name
                if _wanted(candidate):
                    found.add(candidate)
    for rel in files:
        candidate = ROOT / rel
        if candidate.exists():
            found.add(candidate)
    return sorted(found, key=_relative)


def _read(path: Path) -> str:
    for encoding in ("utf-8", "latin-1"):
        try:
            text = path.read_text(encoding=encoding)
        except (UnicodeDecodeError, LookupError):
            continue
        if len(text) > 2_000_000:
            return text[:2_000_000] + "\n\n<<< TRUNCATED AT 2MB >>>\n"
        return text
    return "<<< READ ERROR >>>\n"


def _line_count(path: Path) -> int:
    return max(_read(path).count("\n"), 1)


def main() -> None:
    sections: list[tuple[str, list[Path]]] = []
    seen: set[Path] = set()
    counts: dict[Path, int] = {}

    for title, dirs, files in SECTIONS:
        paths = [p for p in _collect(dirs, files) if p not in seen]
        seen.update(paths)
        for p in paths:
            counts[p] = _line_count(p)
        sections.append((title, paths))

    total_files = sum(len(p) for _, p in sections)
    total_lines = sum(counts.values())

    out: list[str] = []
    out.append("SMART COMRADE — COMPLETE SOURCE CODE LISTING")
    out.append(f"Generated: {datetime.now().isoformat(timespec='seconds')}")
    out.append(f"Files: {total_files}    Lines: {total_lines}")
    out.append("Scope: every Python module in the backend — models, schemas,")
    out.append("services, API routers, core, migrations, scripts — plus project config.")
    out.append("Excluded: virtualenv, caches, binaries, and backend/.env (secrets).")
    out.append(SEP)
    out.append("")
    out.append("TABLE OF CONTENTS")
    out.append("-" * 78)
    out.append("")
    for title, paths in sections:
        out.append(f"[{title}]")
        for p in paths:
            out.append(f"  {_relative(p)}  ({counts[p]} lines)")
        out.append("")

    for title, paths in sections:
        for p in paths:
            out.append(SEP)
            out.append(f"FILE: {_relative(p)}")
            out.append(f"ROLE: {title}")
            out.append(f"LINES: {counts[p]}")
            out.append(SEP)
            out.append("")
            out.append(_read(p).replace("\r\n", "\n").rstrip("\n"))
            out.append("")
            out.append("")

    OUT.write_text("\n".join(out) + "\n", encoding="utf-8")
    print(f"Wrote {total_files} files / {total_lines} lines to {OUT}")


if __name__ == "__main__":
    main()
