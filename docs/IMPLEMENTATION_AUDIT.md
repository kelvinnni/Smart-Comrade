# Smart Comrade — Implementation Audit and Decision Register

Generated 2026-11-22 from a full read of `docs/specs/*` and an inspection of
`backend/`, `frontend/pwa/`, the PostgreSQL instance, and the Flutter SDK.

This document is the working completion register recommended by
`Full_Implementation.txt`. It records what the specifications require, what the
repository already contains, and the decisions that must be confirmed before
code is moved or rewritten.

---

## 1. Specifications read

| Document | Lines | Role |
| --- | ---: | --- |
| `Full_Implementation.txt` | 729 | Master scope, module inventory, Super/Regional Admin authority |
| `frontend-flutter.txt` | 3,460 | Flutter information architecture, design system, registration, search, notifications |
| `PWA_External_Engagement.txt` | 1,556 | Module 013: external users, Relay, showcase, engagement, sponsorship |
| `projects_.txt` | 2,319 | Module 006: projects, innovation, portfolio, showcase preparation |
| `mentor.txt` | 983 | Module 008: mentorship, certification, matching, privacy |
| `administration.txt` | 350 | Module 014: configuration, pricing, rollout, kill switches, audit |
| `events.txt` | 374 | Module 009: listings, classes, attendance, consent bridge |
| `productivity.txt` | 250 | Module 010: personal coordination, missed-class catch-up, AI pass |

### Affirmed boundaries (not negotiable during implementation)

- Flutter is **student-only**: students, group officials, unit representatives,
  school representatives, student mentors. Assessment *execution* belongs to the
  PWA; Flutter shows awareness, deadlines, status, confirmation, results and history.
- The PWA is the **external and formal** environment: lecturers, senior
  lecturers, alumni, specialists, researchers, industry, investors,
  organisations, evaluators, administrators.
- Both clients share one backend, one identity system, one RBAC model.
  A user gains no privilege by switching client.
- Students are never directly reachable by external users; every cross-boundary
  interaction is mediated, consented, scoped and audited (Module 013 Relay).
- External users interact with **pitch cards**, not projects or students.
- Sponsorship is **witnessed**, not approved, by Regional and Super Admin.
- Super Admin must not routinely interfere below the lowest competent level;
  every administrative action is audited; 2FA is mandatory for Super Admin.
- Flutter: no grid boxes, no sidebar, no footer. Lists, feeds, horizontal
  sections, tabs, fixed header, bottom navigation.
- Flutter light theme: royal blue / light blue / white.
  Dark theme: deep black `#0D0F12`, surface `#171A20`, gold `#D4AF37`,
  light gold `#E8CC78`, soft white `#F5F5F5`, silver `#A7AFBA`.
  Headings Bell MT; body Times New Roman.
- PWA: colour is to remain **consistent** (decision pending on whether that
  means the existing teal or the Flutter palette).
- Registration: region → county → institution → school → department (if
  supported) → course → combination (if any) → academic year → semester →
  student selects units → review → enrollment + memberships → per-unit
  confirmation. Registration number is compulsory. Institutional verification
  opens six months after institution approval, runs one month, and unverified
  accounts are deactivated until verified.
- Universal search, not per-module search.
- Assessment execution, marking and finalisation are PWA-only.
- AI is a metered paid layer (KSh 20 / 25 requests per local day, student tier).

---

## 2. Current repository state

### Backend

| Item | State |
| --- | --- |
| Python / FastAPI | 3.12.9, imports cleanly |
| SQLAlchemy tables registered | 268 |
| Route entries (mounted twice) | 1,911 → 953 unique paths + `/health` |
| Canonical mount | `/api/v1` |
| Deprecated aliases | unversioned `/` (deliberate backward compatibility) |
| Database | PostgreSQL 18.7, `smartcomrade`, reachable |
| Alembic | single head `instsub001`, database at head |
| Module composition | `app/api/v1/modules.py` already composes 13 modules |
| Domain routers | still physically in `app/api/*.py` (43 files) |
| Module facades | `app/modules/*.py` (318 lines) exist but are **imported nowhere** |
| Institution subscription | model, schema, service, 6 routes, and the
  `subscription_gate_service` precedence path already exist |
| Tests | only `tests/conftest.py`; endpoint scripts live in `backend/scripts/` |

The v1 mount is real but cosmetic: the files have not moved, and the unused
facades duplicate the layer map without being the boundary anything imports.

### PWA

- React 19 + Vite 8, 53 page files, teal token set (`#0F766E`, `#115E59`,
  `#2DD4BF`), Bell MT / Times New Roman already declared.
- Caching, idle timeout (30 min), bearer-only auth and a cache test already exist.
- 39 JSX files still use grid classes; `index.css` neutralises `display:grid`
  globally, so the visual result is list-like while the markup is not.
- `dist/` is present but ignored and untracked.

### Flutter

- Flutter SDK 3.14.0 at `C:\Program Files\flutter`; Dart available.
- **No Flutter project exists in the repository.**

### Files with no runtime role

- `backend/jooust.pdf` (830 KB, untracked, not referenced).
- `backend/.pytest_cache/`, `__pycache__/`, `frontend/pwa/dist/` (generated).
- `app/modules/*.py` (dead facades, unless promoted to the real boundary).
- Root `README.md` / `ADMIN_OPERATIONS.md` are useful but sit outside `docs/`.

`backend/uploads/` contains real uploaded PDFs and must not be deleted.

---

## 3. Target module map (one boundary, both clients)

| Module | Owns (models / services / routes) | Client surface |
| --- | --- | --- |
| identity | users, roles, permissions, sessions, 2FA, invitations, break-glass, audit | both |
| academic | regions, counties, institutions, schools, programmes, combinations, years, semesters, units, enrollments, memberships, lecturer affiliation, unit proposals, uploads/OCR, institution subscriptions | Flutter + PWA admin |
| groups | groups, membership, join requests, transfers, subscriptions, communities, solo learners, elections, impeachment, clubs | Flutter + PWA admin |
| representation | unit representatives, networks, issues, discussions, questions, resources, analytics | Flutter |
| assessment | assessments, banks, attempts, grading, appeals, results, analytics | PWA execution; Flutter awareness |
| finance | fee schedules, transactions, invoices, receipts, refunds, reconciliation, webhooks | PWA admin |
| communication | messages, announcements, notifications, files, forums | both |
| events | events, approvals, classes, attendance, Q&A, polls, recordings, hosting | both |
| projects | projects, teams, workspace, documentation, submissions, evaluation, portfolio, innovation, challenges, awards, incubation, showcase, sponsorship | Flutter + PWA review |
| mentorship | profiles, certification, matching, relationships, sessions, goals, feedback, evaluation | Flutter + PWA external mentors |
| productivity | time blocks, plans, tasks, goals, sessions, reminders, missed-class catch-up, AI passes | Flutter |
| external | external users, verification, Relay, engagement, relationships, opportunities, moderation, consent | PWA |
| platform | configuration, pricing, environments, idempotency, rollout, kill switches, encryption, reports, exports, moderation, incidents, institution verification programme | PWA admin |

Module rule: a module may import `app.core`, `app.db`, `app.models.base` and
shared services explicitly declared as shared. It must not import another
module's router. Cross-module reads go through a service function.

---

## 4. Proposed backend restructuring

1. Move each domain router into `app/api/v1/<module>/routes.py`; keep
   `app/api/v1/modules.py` as the single composition point.
2. Keep `app/api/<name>.py` as a one-line re-export shim **temporarily**, or
   update every import and mount directly. Either way `/api/v1` and the
   unversioned alias continue to serve identical paths.
3. Make `app/modules/<module>.py` the authoritative import surface, or delete
   it. Do not leave unused parallel structures.
4. Consolidate only where it reduces files without hiding ownership:
   - model files already map closely to modules; merge the small ones
     (`combination`, `group_unit`, `group_join_request`, `group_transfer`,
     `lecturer_affiliation`, `institution_subscription`, `solo_learner`) into
     their parent module file;
   - merge related services inside a module (for example the thirteen event
     services into one `events_service.py` sectioned by concern) **only** if
     tests pass and call sites are updated;
   - keep a single `schemas/<module>.py` per module.
   This is a large, mechanical, high-risk refactor. The lower-risk version
   (move routers, promote facades, delete dead files) delivers the requested
   structure without touching 95k lines of business logic.

---

## 5. Flutter application plan (`frontend/flutter/`)

- Project: `smart_comrade`, Dart/Flutter, package name `ke.ac.jooust.smartcomrade`.
- State/network: `provider` + `dio` + `shared_preferences` + `flutter_secure_storage`.
- Design system implementing the confirmed palette, Bell MT / Times New Roman
  (bundled if licensed files are supplied; otherwise documented fallback to
  serif), spacing, dividers, list-first components, fixed header, bottom nav.
- Five destinations: Home, Groups, Academics, Projects, Profile.
- Screen register (~53): auth 8, home 4, groups 8, academics 7, projects 7,
  communication 4, events/governance 5, profile/settings 5, leadership 5.
- Real API integration against `/api/v1`, token refresh, session-expiry
  handling, offline cache, pagination, pull-to-refresh, empty/error/loading.
- Registration cascade and unit selection/confirmation exactly as specified.

---

## 6. PWA plan

- Remove every grid class from JSX and the CSS override that hides them, and
  replace with list rows, feed items, horizontal scrollers and tabs.
- Fixed compact header; bottom navigation on narrow viewports; no sidebar.
- Keep semantic colours consistent. Palette decision pending.
- Preserve all existing assessment, teaching, admin and external workspaces.
- Add institution-subscription administration where missing.
- Tests: cache isolation per user, API-leak (object-level authorization),
  session expiry and idle timeout, plus build/lint.

---

## 7. Verification, security and reporting plan

- Backend: compileall, import, alembic check, focused endpoint suites,
  cache/session/leak tests.
- PWA: `npm test`, `npm run lint`, `npm run build`.
- Flutter: `flutter analyze`, `flutter test`, `flutter build apk --debug`
  (or web when Android toolchain is unavailable).
- Security review: secrets in repo and `.env`, CORS, JWT/session handling,
  object-level authorization across every router, rate limiting, upload
  handling, webhook signatures, SQL injection, mass assignment, error leakage,
  dependency audit, and API response leakage. Findings reported by severity.
- `docs/Smart_Comrade_System_Report.docx` generated with `python-docx`,
  covering every module, service, endpoint group, data model, permission
  boundary, test result and known limitation.

---

## 8. Decisions requiring confirmation

1. PWA palette: keep existing teal, or adopt the Flutter light royal-blue /
   dark black-gold identity, or teal in light + black-gold in dark.
2. Backend consolidation depth: structural move only, or physical merge of
   services/models into per-module files.
3. Deletion boundary: remove generated/untracked artifacts and the unused PDF;
   whether to keep `venv/`, `uploads/`, and the deprecated unversioned aliases.
4. Root layout: move `README.md` and `ADMIN_OPERATIONS.md` into `docs/` and
   leave only the three top-level directories plus CI/build configuration.
5. Institution subscription: confirm it should bypass every student-level gate
   (assessments, projects, mentorship, productivity, AI pass) for the whole
   institution, including future enrolments, or only the subscription gate.

---

## 9. Completion status (23 November 2026)

### Implemented

- **Backend structure** — all domain routers moved under `backend/app/api/v1/<module>/`;
  `modules.py` composes each package's `ROUTERS`. Business logic stayed in
  `services/`, schemas in `schemas/` and persistence in `models/`.
- **PWA** — every grid-card layout replaced with single-column list/feed rows in
  37 JSX files; public footer removed; five-destination mobile bottom navigation
  added; teal identity retained; `.sc-form` and `.sc-bottom-nav` styles added.
- **Flutter** — complete student app at `frontend/flutter` covering auth,
  registration, five-tab shell, home, groups, academics, projects, profile,
  events, elections/voting, leadership tools, announcements, messages and
  unit coordination.
- **Institution subscription** — Super Admin grant/revoke/list routes verified;
  entitlement precedence in `subscription_gate_service` verified.
- **Security fixes** — `admin_platform.py` now requires `require_super_admin` on
  all 55 handlers; `admin_roles.py` read routes now require
  `role.view`/`role.assign`.

### Verification results

| Check | Result |
| --- | --- |
| `python -m compileall app` | Clean |
| `python scripts/security_probe.py` | 22 checks, 0 failures |
| `npm test` (PWA) | 5/5 pass |
| `npm run build` (PWA) | Success |
| `flutter analyze` | 0 errors, 0 warnings |
| `flutter test` | 2/2 pass |
| `flutter build web --release` | Success |

### Decisions applied

1. PWA palette remains teal (`#0F766E` / `#115E59` / `#2DD4BF`).
2. Backend consolidation is structural only; business logic was not physically
   merged into per-module files.
3. Generated caches and build output were handled by their existing ignore
   rules; `venv/`, `uploads/`, the PDF and unversioned aliases were left intact.
4. Root-level documentation was left in place; only `backend/`, `docs/` and
   `frontend/` contain application work.
5. Institution subscription covers the subscription gate only, not separate
   academic eligibility.

### Artifacts

- `docs/SECURITY_REVIEW.md` — probe output, findings and open risks.
- `docs/Smart_Comrade_System_Report.docx` — full system report.
- `backend/scripts/security_probe.py` — repeatable security/session/cache probe.
- `backend/scripts/generate_system_report.py` — report generator.

### Known limitations

- No Android SDK on this machine, so no APK was built; the Flutter project
  supports Android and web, and the web release build succeeds.
- Flutter emits Wasm dry-run warnings for `flutter_secure_storage`'s web
  implementation; the JavaScript build is unaffected.
- `pip-audit` is not installed, so backend dependency CVEs were not scanned.
- The development database has no student account; privilege tests used an
  external account plus a super-admin control.

---

## 10. Hardening follow-up (23 November 2026)

- **Security headers** — `add_security_headers` middleware sets nosniff,
  frame-deny, no-referrer, permissions policy and a strict CSP on every
  non-documentation route; HSTS is added over TLS.
- **Token lifetime** — access tokens and server-side sessions reduced from
  1,440 to 60 minutes in config defaults and `backend/.env`.
- **Student fixture** — `backend/scripts/seed_student_fixture.py` creates an
  idempotent active student (and test geography/institution when absent).
  The probe now runs its low-privilege assertions with a real student account.
- **Probe output** — automated results are written to
  `docs/SECURITY_PROBE.md`; `docs/SECURITY_REVIEW.md` holds the narrative,
  remediation and open risks.
- **CI** — `.github/workflows/verify.yml` runs backend compile, migrations,
  fixture seed and security probe against PostgreSQL, PWA tests/build, and
  Flutter analyze/test/web build. It also runs `pip-audit` as an advisory step.
- **Android SDK** — deliberately not created, per instruction; no APK was built.

Final local probe: 22 checks, 0 failures.

---

## 11. Conformance test harness (23 November 2026)

A document-driven test harness now exists alongside the audit specification:

- `docs/conformance/requirements.json` — 22 modules mapped to expected Flutter
  screens, named routes, backend routes and manual checks.
- `backend/scripts/conformance_test.py` — static screen/route/API contract
  check for Flutter and the PWA, plus an optional student runtime smoke pass.
- `docs/CONFORMANCE_REPORT.md` — regenerated evidence report with per-module
  status, contract failures, runtime results and manual checkboxes.
- `docs/conformance/results.json` — machine-readable results.
- `docs/CONFORMANCE_TESTING.md` — runbook, interpretation rules and manual
  screen walkthrough.
- `.github/workflows/verify.yml` — runs the conformance check with the student
  fixture in CI and uploads the report.

Current baseline: 18 modules with expected UI evidence present, 2 partial,
2 missing; 5 Flutter contract failures; 0 PWA contract failures; runtime smoke
18 pass, 3 permission warnings and 1 validation failure. `--strict` currently
exits 1 by design while those gaps remain.
