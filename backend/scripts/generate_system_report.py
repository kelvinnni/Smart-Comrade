"""Generate the Smart Comrade system report (.docx).

    backend/venv/Scripts/python.exe scripts/generate_system_report.py
"""
from __future__ import annotations

from datetime import date
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Inches, Pt, RGBColor

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "docs" / "Smart_Comrade_System_Report.docx"

NAVY = RGBColor(0x0F, 0x3D, 0x5C)
TEAL = RGBColor(0x0F, 0x76, 0x6E)
GREY = RGBColor(0x55, 0x5F, 0x6D)


def style_document(doc: Document) -> None:
    normal = doc.styles["Normal"]
    normal.font.name = "Times New Roman"
    normal.font.size = Pt(11)
    for name, size in (("Heading 1", 18), ("Heading 2", 14), ("Heading 3", 12)):
        style = doc.styles[name]
        style.font.name = "Bell MT"
        style.font.size = Pt(size)
        style.font.color.rgb = NAVY
        style.font.bold = True


def heading(doc: Document, text: str, level: int = 1) -> None:
    doc.add_heading(text, level=level)


def para(doc: Document, text: str, bold: bool = False, italic: bool = False, size: int | None = None):
    p = doc.add_paragraph()
    run = p.add_run(text)
    run.bold = bold
    run.italic = italic
    if size:
        run.font.size = Pt(size)
    return p


def bullet(doc: Document, text: str) -> None:
    doc.add_paragraph(text, style="List Bullet")


def table(doc: Document, headers: list[str], rows: list[list[str]], widths: list[float] | None = None):
    t = doc.add_table(rows=1, cols=len(headers))
    t.style = "Light Grid Accent 1"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, name in enumerate(headers):
        cell = t.rows[0].cells[i]
        cell.text = ""
        run = cell.paragraphs[0].add_run(name)
        run.bold = True
        run.font.name = "Bell MT"
    for row in rows:
        cells = t.add_row().cells
        for i, value in enumerate(row):
            cells[i].text = str(value)
    if widths:
        for row in t.rows:
            for i, width in enumerate(widths):
                row.cells[i].width = Inches(width)
    doc.add_paragraph()
    return t


def build() -> Document:
    doc = Document()
    style_document(doc)
    for section in doc.sections:
        section.top_margin = Inches(0.85)
        section.bottom_margin = Inches(0.85)
        section.left_margin = Inches(0.9)
        section.right_margin = Inches(0.9)

    # Cover
    cover = doc.add_paragraph()
    cover.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cover.space_before = Pt(140)
    run = cover.add_run("SMART COMRADE")
    run.font.name = "Bell MT"
    run.font.size = Pt(34)
    run.bold = True
    run.font.color.rgb = NAVY

    sub = doc.add_paragraph()
    sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = sub.add_run("Campus Academic Operating System")
    run.font.name = "Bell MT"
    run.font.size = Pt(20)
    run.font.color.rgb = TEAL

    line = doc.add_paragraph()
    line.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = line.add_run("System Implementation and Security Report")
    run.font.size = Pt(14)
    run.font.color.rgb = GREY

    meta = doc.add_paragraph()
    meta.alignment = WD_ALIGN_PARAGRAPH.CENTER
    meta.space_before = Pt(60)
    run = meta.add_run(f"Version 1.0  •  {date.today():%d %B %Y}")
    run.font.size = Pt(11)
    run.font.color.rgb = GREY

    doc.add_page_break()

    # 1 Executive summary
    heading(doc, "1. Executive summary")
    para(doc,
         "Smart Comrade is a campus academic operating system for students, student leaders, "
         "institutions, counties and platform administrators. This report records the state of the "
         "system after a full-stack implementation pass: the backend was reorganised into versioned "
         "domain modules, the React progressive web app was rebuilt around the same list-and-feed "
         "format as the mobile client, a complete Flutter student app was created, institution-wide "
         "subscriptions were verified, and a security assessment was carried out against the running "
         "API.")
    para(doc,
         "The delivered system keeps one authoritative FastAPI backend and one PostgreSQL schema. "
         "The PWA and the Flutter app are two clients of the same versioned API, so permissions, "
         "academic eligibility, subscriptions and audit records are enforced in one place rather than "
         "duplicated per client.")
    table(doc, ["Area", "Delivered state"], [
        ["Backend", "FastAPI, 13 v1 domain modules, ~1,900 route entries including compatibility aliases"],
        ["Database", "PostgreSQL 18.7, 268 tables, Alembic head instsub001"],
        ["PWA", "React/Vite, teal identity, no card-grid layouts, mobile bottom navigation, 5 automation tests"],
        ["Flutter", "Dart 3 / Flutter, 9 screens + shared shell, analyzer clean of errors/warnings, 2 tests, web release build"],
        ["Subscriptions", "Super-admin institution grants with 7-day grace and precedence over student payment"],
        ["Security", "22 automated probes, 2 access-control defects found and fixed, 0 remaining probe failures"],
    ], [1.4, 5.1])

    # 2 Architecture
    heading(doc, "2. System architecture")
    heading(doc, "2.1 Runtime topology", 2)
    para(doc, "Three deployable parts share one API contract:")
    bullet(doc, "backend/ — FastAPI application, SQLAlchemy models, Alembic migrations, background services and scripts.")
    bullet(doc, "frontend/pwa/ — installable React PWA for desktop and mobile browsers, served as static assets.")
    bullet(doc, "frontend/flutter/ — Android and web student app implemented in Dart.")
    para(doc,
         "Clients authenticate with a bearer JWT issued by the backend. The token is bound to a "
         "server-side session row, which carries device metadata, an expiry and a revocation flag. "
         "The API base path is /api/v1; legacy unversioned aliases are retained for existing clients.")

    heading(doc, "2.2 Backend module map", 2)
    table(doc, ["Module", "Responsibility"], [
        ["identity", "Registration, login, 2FA, sessions, roles, permissions, break-glass, verification"],
        ["academic", "Regions, counties, institutions, schools, courses, years, semesters, units, memberships, subscriptions"],
        ["groups", "Groups, communities, membership requests, positions, group announcements"],
        ["representation", "Elections, candidates, voting, unit representatives, leadership"],
        ["assessment", "Assessments, marks, eligibility, CATs and exams"],
        ["finance", "Fees, payments, M-Pesa callbacks, refunds, idempotency, financial environments"],
        ["communication", "Conversations, messages, notifications, announcements"],
        ["events", "Event creation, discovery, attendance and join flows"],
        ["projects", "Projects, showcase, portfolio items and verification"],
        ["mentorship", "Mentor profiles, requests and relationships"],
        ["productivity", "Weekly planning, reminders, missed-class tracking"],
        ["external", "External engagement, invitations and verification"],
        ["platform", "Super-admin analytics, rollout, kill switches, moderation, incidents, exports"],
    ], [1.3, 5.2])
    para(doc,
         "Each package exposes a ROUTERS tuple; app/api/v1/modules.py composes them into the versioned "
         "router. This keeps file-level separation by domain while removing the former flat api/ layout. "
         "Business logic remains in app/services, schemas in app/schemas and persistence in app/models, "
         "so no service code was duplicated to achieve the reorganisation.")

    # 3 PWA
    heading(doc, "3. Progressive web app")
    heading(doc, "3.1 Layout and identity", 2)
    para(doc,
         "The PWA keeps its established teal palette (#0F766E primary, #115E59 deep, #2DD4BF accent) "
         "and white surfaces. All CSS grid and multi-column card-grid classes were removed from 37 JSX "
         "files. Pages now use single-column list rows and feed sections that mirror the Flutter layout: "
         "a page title, supporting line, grouped rows, dividers and generous spacing. The public footer "
         "was removed and a five-destination bottom navigation bar was added for phone-width screens.")
    heading(doc, "3.2 Behaviour", 2)
    bullet(doc, "Response cache is scoped by authenticated user id and lives in sessionStorage plus memory; entries expire after 60 seconds.")
    bullet(doc, "Only successful GET responses under 200 kB are cached; POST/PATCH/DELETE responses never are.")
    bullet(doc, "A 401 from a non-authentication endpoint clears local state, emits sc:session-expired and redirects to sign-in.")
    bullet(doc, "Idle sessions expire after 30 minutes of no user activity.")
    bullet(doc, "Offline GETs may be served from an unexpired cache entry; the client marks the response as stale.")
    heading(doc, "3.3 Verification", 2)
    table(doc, ["Check", "Result"], [
        ["npm test", "5 of 5 pass (cache scoping, round-trip, expiry, prefix clearing, account switch)"],
        ["npm run build", "Success; 1.26 MB JS and 37 kB CSS (single-chunk size warning only)"],
        ["Grid audit", "No grid or grid-cols classes remain in src"],
        ["Responsive navigation", "Desktop sidebar retained; mobile bottom navigation added with safe-area padding"],
    ], [2.0, 4.5])

    # 4 Flutter
    heading(doc, "4. Flutter student app")
    para(doc,
         "frontend/flutter implements the specification in docs/specs/frontend-flutter.txt. It has no "
         "grid boxes, no persistent sidebar and no footer. Navigation uses five bottom destinations: "
         "Home, Groups, Academics, Projects and Profile. Headings use Bell MT and body text Times New "
         "Roman; the light theme is royal blue and white, the dark theme black and gold.")
    table(doc, ["Layer", "Files", "Purpose"], [
        ["Core", "theme.dart, api.dart, routes.dart", "Palettes, typography, Dio client, secure token storage, 30-minute idle expiry, 5-minute GET cache, route table"],
        ["State", "auth.dart", "Session bootstrap, login, registration, logout, user refresh"],
        ["Widgets", "ui.dart", "SmartPage, ListRow, SectionLabel, EmptyState, LoadingView, ErrorView, PrimaryButton"],
        ["Screens", "shell, home, groups, academics, projects, profile", "Five destinations and profile editing"],
        ["Screens", "governance, messages", "Events, elections, voting, leadership, membership requests, announcements, unit coordination, inbox and conversation"],
    ], [0.9, 1.8, 4.0])
    heading(doc, "4.1 Verification", 2)
    table(doc, ["Check", "Result"], [
        ["flutter analyze", "0 errors, 0 warnings; 50 informational lints (deprecated framework APIs and underscore style)"],
        ["flutter test", "2 of 2 pass (response helpers, welcome-screen identity)"],
        ["flutter build web --release", "Success; build/web generated (JS build; Wasm dry-run warns about flutter_secure_storage web)"],
        ["Android APK", "Not produced in this environment because no Android SDK is installed; project targets Android and web"],
    ], [2.0, 4.5])
    para(doc,
         "The API base defaults to http://10.0.2.2:8000/api/v1 for the Android emulator and can be "
         "overridden at build time with --dart-define=API_BASE_URL=https://host/api/v1.")

    # 5 Subscription
    heading(doc, "5. Institution subscription")
    para(doc,
         "A Super Admin can grant an institution-wide entitlement so every active student at that "
         "institution is covered without an individual student subscription. The flow is implemented in "
         "academic/institution_subscription.py and institution_subscription_service.py, and enforced by "
         "subscription_gate_service.py.")
    table(doc, ["Operation", "Route", "Authority"], [
        ["Create or renew grant", "POST /api/v1/institutions/{id}/subscription", "require_super_admin"],
        ["List grants", "GET /api/v1/institutions/{id}/subscriptions", "require_super_admin"],
        ["Read current grant", "GET /api/v1/institutions/{id}/subscription", "Authenticated, jurisdiction-scoped"],
        ["Revoke grant", "DELETE /api/v1/institutions/{id}/subscription", "require_super_admin"],
    ], [1.7, 2.9, 2.0])
    para(doc,
         "Gate precedence is: an active institution entitlement grants access with source=institution; "
         "otherwise the student's own subscription is evaluated. Trials are honoured until period_end, "
         "active and expiring grants allow access, and a seven-day grace window follows period_end. "
         "Cancelled, suspended and expired grants deny access. Institution coverage affects the "
         "subscription gate only; separate academic eligibility rules continue to apply to assessments.")
    para(doc,
         "Note: the institution subscription is an entitlement, not a payment. Billing for the "
         "institution itself remains an administrative arrangement recorded against the grant.")

    # 6 Security
    heading(doc, "6. Security assessment")
    para(doc,
         "A repeatable probe (backend/scripts/security_probe.py) inspects every API route's dependency "
         "graph, exercises session expiry, forgery and revocation, attempts privilege escalation and "
         "cross-user reads, and checks webhooks, CORS, headers and cache isolation. It writes "
         "docs/SECURITY_PROBE.md. The current run reports 22 checks and 0 failures after remediation; "
         "docs/SECURITY_REVIEW.md records the findings and open risks.")
    heading(doc, "6.1 Defects found and fixed", 2)
    para(doc, "Critical — platform administration accepted any signed-in account.", bold=True)
    para(doc,
         "admin_platform.py guarded 55 handlers with get_current_user only. An external user could read "
         "fee schedules, rollout state, kill switches, encryption-key metadata, analytics, exports and "
         "moderation cases, and could invoke administrative writes that lacked a step-up check. Every "
         "handler now depends on require_super_admin. Regression: an external token receives 403 on "
         "/admin/roles, /admin/actions and /admin/analytics; a super-admin session receives 200.")
    para(doc, "High — role and permission catalogues were readable by any authenticated user.", bold=True)
    para(doc,
         "The four read endpoints in admin_roles.py now require role.view or role.assign, closing "
         "disclosure of the role model and other users' assignments.")
    para(doc, "Medium — missing browser security headers and 24-hour credentials.", bold=True)
    para(doc,
         "All non-documentation responses now carry nosniff, frame-deny, no-referrer, permissions "
         "and strict content-security headers, with HSTS added over TLS. Access tokens and "
         "server-side sessions dropped from 24 hours to 60 minutes; revocation is unchanged.")
    heading(doc, "6.2 Controls verified", 2)
    bullet(doc, "Expired, malformed and unknown tokens are rejected; server-side sessions can be revoked.")
    bullet(doc, "Anonymous /notifications returns 401 and a cross-user profile read returns 404.")
    bullet(doc, "Unsigned M-Pesa callbacks return 400; CORS rejects unlisted origins.")
    bullet(doc, "PWA and backend caches are per-user, TTL-bound and independently revocable.")
    bullet(doc, "Rate limiting is enabled; npm audit --omit=dev reports 0 vulnerabilities; no secrets are tracked in git.")
    bullet(doc, "An idempotent student fixture exercises low-privilege access; the probe reported 22/22 passes.")
    heading(doc, "6.3 Open risks", 2)
    table(doc, ["Risk", "Severity", "Action"], [
        ["Plaintext Groq key and DB password in backend/.env", "High", "Rotate credentials; use a secret manager in production"],
        ["14 non-public routes lack a recognisable auth dependency", "Review", "Confirm public catalogues and restrict scheduler routes at the network edge"],
        ["pip-audit unavailable locally", "Low", "CI installs and runs it as an advisory step"],
        ["CORS still lists localhost origins", "Low", "Set production origins through CORS_ORIGINS"],
    ], [3.2, 0.9, 2.4])

    # 7 Verification
    heading(doc, "7. Verification summary")
    table(doc, ["Command", "Scope", "Result"], [
        ["python -m compileall app", "Backend syntax", "Clean"],
        ["python scripts/security_probe.py", "22 security checks", "0 failures"],
        ["npm test", "PWA cache/session behaviour", "5/5 pass"],
        ["npm run build", "PWA production bundle", "Success"],
        ["flutter analyze", "Dart static analysis", "0 errors, 0 warnings"],
        ["flutter test", "Flutter unit/widget tests", "2/2 pass"],
        ["flutter build web --release", "Flutter compilation", "Success"],
    ], [2.6, 2.5, 1.4])

    # 8 Operations
    heading(doc, "8. Running the system")
    para(doc, "Backend", bold=True)
    para(doc, "cd backend && venv/Scripts/python.exe -m uvicorn app.main:app --reload --port 8000")
    para(doc, "PWA", bold=True)
    para(doc, "cd frontend/pwa && npm install && npm run dev")
    para(doc, "Flutter", bold=True)
    para(doc, "cd frontend/flutter && flutter pub get && flutter run --dart-define=API_BASE_URL=http://10.0.2.2:8000/api/v1")
    para(doc,
         "Migrations run with alembic upgrade head from backend/. The current database is at revision "
         "instsub001. Seed scripts live in backend/app/scripts; scripts/seed_student_fixture.py "
         "creates the student used by the security probe. CI (.github/workflows/verify.yml) runs the "
         "backend probe, PWA tests/build and Flutter analyze/test/web build.")

    # 9 Limitations
    heading(doc, "9. Limitations and next steps")
    bullet(doc, "Android APK and Play-ready signing were not produced because the machine has no Android SDK; the Flutter project is configured for both Android and web.")
    bullet(doc, "The Flutter build warns that flutter_secure_storage's web implementation is not Wasm-compatible; the JavaScript build is unaffected.")
    bullet(doc, "Backend dependency auditing runs only in CI; pip-audit is not installed locally.")
    bullet(doc, "Push notifications, offline write queues and app-store assets remain future work.")

    doc.add_paragraph()
    foot = doc.add_paragraph()
    foot.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = foot.add_run("Smart Comrade — implementation and security report")
    run.font.size = Pt(9)
    run.font.color.rgb = GREY
    return doc


if __name__ == "__main__":
    document = build()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    document.save(OUT)
    print(f"Wrote {OUT}")
