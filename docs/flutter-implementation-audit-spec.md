# Flutter Implementation Audit — Specification

| Field | Value |
| --- | --- |
| Document | `docs/flutter-implementation-audit-spec.md` |
| Short name | flutter-implementation-audit |
| Status | Approved scope — ready for audit execution |
| Date | 23 November 2026 |
| Audience | Engineering team |
| Primary question | What has the Flutter student app actually implemented against the backend code and the project documents? |
| Deliverable | A module-level conformance audit with a full student-route appendix and a prioritized remediation roadmap |

---

## 1. Purpose

This specification commissions an **engineering-facing conformance audit** of the Smart Comrade Flutter student application. It answers three questions for every documented student module:

1. What do the project documents require?
2. What did the Flutter app implement?
3. Does the backend actually support the flow end-to-end, and where does it not?

The audit is a **current-state assessment**, not an implementation task. It must distinguish what exists, what is partial, what is absent, and what the documents assign to the PWA rather than to Flutter.

The report must be defensible enough that a developer can open the cited Flutter file, call the cited backend route, read the cited document section, and reproduce the same verdict.

---

## 2. Decisions already made

These decisions came from the scoping interview and are binding for the audit.

| Decision | Choice |
| --- | --- |
| Deliverable type | Conformance audit |
| Primary reader | Engineering team |
| Traceability depth | Module level, with targeted screen and endpoint evidence |
| Backend coverage | Both sides: Flutter behavior and backend gaps |
| Source authority | The documents define intent; backend and Flutter are judged against them |
| Status labels | Four labels: Implemented, Partial, Missing, Not applicable |
| Definition of implemented | End-to-end: screen, working backend call, and the module's primary user action |
| App/PWA split | PWA-bound features are shown in a separate boundary table and are not scored against Flutter |
| Required evidence | Flutter files, backend routes and document references |
| Non-functional scope | Session/caching, security/permissions, visual identity, accessibility/offline |
| Backend depth | Inventory all student-facing backend routes and mark whether Flutter consumes them |
| Registration | Dedicated deep-dive section |
| Taxonomy | The 22 student modules in `docs/specs/Full_Implementation.txt` |
| Route appendix | Full student-facing endpoint table |
| Length | Exhaustive, 40+ pages |
| Ending | Prioritized remediation roadmap |
| Output file | `docs/Flutter_Implementation_Audit.md` |
| Specification filename | `docs/flutter-implementation-audit-spec.md` |

---

## 3. Scope

### 3.1 In scope

- `frontend/flutter/lib/**` — application structure, screens, navigation, API client, auth state, local caching and theming.
- `frontend/flutter/pubspec.yaml` and platform configuration where it affects behavior.
- `backend/app/api/v1/**` — canonical versioned routes that are student-facing or student-relevant.
- `backend/app/services/**` and `backend/app/models/**` only where needed to confirm whether a route genuinely supports a flow, not as a general backend review.
- `docs/specs/frontend-flutter.txt` — Flutter information architecture, visual rules and module expectations.
- `docs/specs/Full_Implementation.txt` — 22-module Flutter scope and App/PWA boundary.
- Other `docs/` material (PDF/DOCX, ERD, administration, events, projects, productivity, mentor specs) only to resolve a requirement that the two primary text specs leave ambiguous.
- Registration, verification and account lifecycle because the request explicitly asks what was implemented against the documents.

### 3.2 Out of scope

- Auditing or changing the PWA implementation.
- Implementing missing Flutter features, backend endpoints or tests.
- Refactoring Flutter or backend code.
- Judging backend code quality beyond whether it supports or blocks a documented Flutter flow.
- Android SDK setup, APK signing or store readiness.
- Visual design critique unrelated to a documented rule.
- Performance benchmarking, penetration testing or dependency CVE work already covered by `docs/SECURITY_REVIEW.md`.
- Product decisions that require the owner; those become open decisions, not audit findings.

### 3.3 Boundary rule

The documents state that Flutter is exclusively for students and that formal assessment execution, external engagement and administration belong to the PWA. Features assigned to the PWA are recorded in a **boundary table** and marked **Not applicable** where Flutter correctly omits them. They must not depress Flutter coverage.

If Flutter contains partial UI for a PWA-bound feature, record it in the boundary table and state whether it is awareness-only, a duplicate workflow, or misleading.

---

## 4. Sources of truth and precedence

### 4.1 Source hierarchy

| Rank | Source | Use |
| --- | --- | --- |
| 1 | `docs/specs/frontend-flutter.txt` | Flutter navigation, screen architecture, visual identity, interaction expectations |
| 2 | `docs/specs/Full_Implementation.txt` | 22-module student scope, App/PWA division, module inventory |
| 3 | `docs/specs/*.txt` domain specs and `docs/*.pdf` / `docs/*.docx` | Detailed requirements for a specific module where the first two are silent |
| 4 | `backend/app/api/v1/**` | What the platform can actually do today |
| 5 | `frontend/flutter/lib/**` | What the student app actually does today |

The documents define **intent**; the backend and Flutter define **reality**. A disagreement is a finding, not a reason to silently pick a winner.

### 4.2 Conflict handling

When sources disagree, the audit must:

1. Quote or cite each position (document section, endpoint, Flutter symbol).
2. State which source is more specific for that feature.
3. Record the disagreement in the module row and in the gap register.
4. Avoid presenting a “best guess” as fact.

Examples of expected conflicts:

- The Flutter UI names a section that the 22-module table does not list.
- The documents require a workflow the backend exposes only partially.
- The backend has a route the Flutter app never calls.
- A Flutter screen reads a field the backend never returns and silently falls back to a placeholder.
- The docs describe a feature as “proposed” while the audit treats it as mandatory.

### 4.3 Documents are not uniform requirements

Some text is explicitly a recommendation or proposed architecture. The audit must label requirements as:

- **Required** — stated as a must, or part of the module table.
- **Expected** — described in the screen architecture without “must”.
- **Proposed** — explicitly a recommendation or next step.
- **PWA-bound** — allocated to the web environment.

Only Required and Expected items count toward Flutter coverage. Proposed items are listed separately.

---

## 5. Audit model

### 5.1 Primary taxonomy: 22 student modules

The scored index uses the Flutter module table in `docs/specs/Full_Implementation.txt` §2.

| No. | Module | Required functionality (document summary) |
| --- | --- | --- |
| 1 | User accounts | Registration, login, verification, profiles, account management |
| 2 | Academic structure | Institution, school, course, year, semester and unit information |
| 3 | Student management | Student identity, academic affiliation and registration relationships |
| 4 | Group management | Group creation, membership, officials and leadership |
| 5 | Unit coordination | Unit Representatives and cross-group coordination |
| 6 | Communication | Private, group, unit and authorised academic communication |
| 7 | Announcements | Academic and administrative announcements |
| 8 | Notifications | Messages, reminders, events and academic updates |
| 9 | Learning resources | Notes, documents, links and learning materials |
| 10 | Smart Study | Academic assistance, study support and intelligent recommendations |
| 11 | Timetable and scheduling | Academic schedules, study sessions and reminders |
| 12 | Academic activities | Seminars, conferences, meetings and learning activities |
| 13 | Student communities | Clubs, communities and student initiatives |
| 14 | Peer assistance | Student-to-student academic support |
| 15 | Mentorship | Mentor access and development activities |
| 16 | Competency development | Practical skills, contributions and development evidence |
| 17 | Project management | Creation, teams, responsibilities, milestones and submissions |
| 18 | Innovation | Problem identification, ideas, prototypes and solutions |
| 19 | Student portfolios | Records of projects, achievements and practical capabilities |
| 20 | External engagement access | Approved connections to PWA-based academic and professional services |
| 21 | Elections and governance | Student leadership and election-related processes |
| 22 | Reporting and activity records | Participation, project and academic activity records |

### 5.2 Secondary grouping

For navigation and readability, the 22 modules are grouped under the five app areas. The matrix remains the scored index; the grouping is only an organising device.

| App area | Modules |
| --- | --- |
| Home | 7, 8, 12, 13, 20, 22; communication entry points from 6 |
| Groups | 4, 5, 6, 13, 14 |
| Academics | 2, 3, 9, 10, 11, 12, 15, 16; assessment awareness is a cross-cutting supplement |
| Projects | 16, 17, 18, 19, 20, 22 |
| Profile | 1, 3, 19, 22; settings, roles and account lifecycle |

### 5.3 Cross-cutting supplement

The Flutter information architecture includes **Assessments**, but formal assessment execution is PWA-bound. The audit must add a non-scored supplement covering:

- Assessment awareness: availability, deadlines, status, submission confirmation, results notifications and history.
- Whether any Flutter screen crosses the boundary into assessment execution.
- Whether the backend routes used for awareness are student-safe and read-only.

This supplement does not change the 22-module denominator.

### 5.4 Status labels

Every module receives exactly one primary status. **Implemented requires end-to-end evidence.**

| Status | Definition | Decision rule |
| --- | --- | --- |
| **Implemented** | The documented module scope is supported end-to-end. | All applicable Required/Expected subfeatures have a real Flutter screen, the main action calls an existing backend route, and the result is handled correctly. No material subfeature is missing. |
| **Partial** | Meaningful Flutter implementation exists but the module is incomplete. | At least one real screen and one working backend call exist, but a core action, subfeature or contract is missing, read-only, stubbed, or unverified. |
| **Missing** | No meaningful Flutter implementation exists. | No screen, or only a placeholder/link, for a documented module that is in Flutter scope. A backend-only module is Missing from Flutter. |
| **Not applicable** | The documents assign the feature to the PWA or to administration, not Flutter. | The feature appears in the boundary table with a citation. It is excluded from coverage. |

**Forbidden labels:** “Done”, “Mostly done”, “WIP”, “Unknown”. Nuance belongs in the notes and gap register.

### 5.5 Edge-case rules

- **Screen exists, endpoint absent:** Partial at best; the module cannot be Implemented.
- **Endpoint exists, no Flutter screen:** Missing in Flutter; record the backend route as unused.
- **Screen exists but only displays seeded or hard-coded data:** Partial, with “not wired” stated explicitly.
- **Screen exists and calls a route, but the response shape is guessed or field names do not match:** Partial; flag the contract mismatch.
- **Screen works only for one happy path and has no error/empty/loading state:** Partial; note the missing states.
- **Screen exists but its primary action returns 403/404 in practice:** Partial; the backend gap is a blocker.
- **Two modules share one screen:** Score each module against the part of the screen that serves it; do not double-count the whole screen.
- **A feature is PWA-bound but Flutter shows a read-only summary:** Not applicable for the scored module; record the summary as a deliberate boundary behaviour.
- **A feature is not mentioned anywhere:** Do not invent a requirement. List it under “unmapped implementation”.

### 5.6 Coverage calculation

For each applicable module:

- Enumerate its Required/Expected subfeatures as a checklist.
- Mark each subfeature Implemented / Partial / Missing.
- Report counts (`implemented / applicable`) and a percentage.
- The module status is derived from the checklist, not from the percentage alone:
  - All applicable subfeatures Implemented → Implemented.
  - At least one but not all → Partial.
  - None → Missing.
- A single P0 blocker (security, data loss, broken primary action) caps the module at Partial even if the rest works.
- Round percentages to whole numbers; never show 100% for a module with any Partial subfeature.

Overall dashboard must show:

- Modules by status (count).
- Applicable modules only (exclude Not applicable).
- Subfeature completion count.
- P0/P1 gap count.
- Number of Flutter-called routes that are missing or mismatched.

### 5.7 Backend gap classification

| Class | Meaning |
| --- | --- |
| Route absent | Flutter calls a path that no backend route serves. |
| Method mismatch | Path exists but not for the HTTP method used. |
| Auth mismatch | Route exists but rejects the student role, or accepts roles it should not. |
| Shape mismatch | Route returns a different envelope or field names than the Flutter screen expects. |
| Partial capability | Route exists but cannot perform the documented action (for example, read-only where create is required). |
| Unused student route | Backend supports student functionality that Flutter never calls. |
| Boundary violation | Backend or Flutter exposes PWA/admin functionality to students. |

---

## 6. Deliverable structure

The finished audit is a single Markdown document at `docs/Flutter_Implementation_Audit.md`, at least 40 pages when rendered. It must contain the following sections in this order.

### 6.1 Cover and document control

- Title, date, commit/worktree state, auditor, scope statement.
- Table of the documents and code revisions inspected.
- Explicit statement of what was and was not verified at runtime.

### 6.2 Executive summary

- One paragraph answering the primary question.
- Status dashboard for the 22 modules.
- Top five gaps by user impact.
- Top five contract mismatches.
- A clear statement of what is safe to claim publicly and what is not.

### 6.3 Method and evidence standard

- How requirements were extracted.
- How Flutter screens and API calls were inventoried.
- How backend routes were classified.
- How statuses were assigned.
- What “end-to-end” meant in practice.
- Reproduction commands and limitations.

### 6.4 System snapshot

Current verified starting inventory (23 November 2026):

| Item | Count |
| --- | --- |
| Dart files under `frontend/flutter/lib` | 15 |
| Screen widgets (unique names) | 74 |
| Screen class declarations including private/derived classes | 134 |
| Bottom-navigation destinations | 5 |
| Literal API path strings in Flutter | 50 |
| Canonical `/api/v1` route entries | 953 |

Include a file table:

| File | Role |
| --- | --- |
| `core/api.dart` | Dio client, secure token storage, 30-minute idle expiry, 5-minute GET cache, response helpers |
| `core/routes.dart` | Named route table (~90 routes) |
| `core/theme.dart` | Light/dark palettes and typography |
| `state/auth.dart` | Session bootstrap, login/logout, theme persistence, 2FA notices |
| `screens/auth.dart` | Splash, welcome, login, three-step registration, verification, password reset |
| `screens/shell.dart` | Five-destination bottom navigation, no sidebar/footer |
| `screens/home.dart` | Feed, article, publisher, discussion, event, opportunity, search, notifications, report |
| `screens/groups.dart` | Groups, members, discussions, resources, activities, announcements, management, create post |
| `screens/academics.dart` | Profile, institution, school, programme, units, timetable, resources, calendar, updates, assessments |
| `screens/projects.dart` | Projects, detail, team, workspace, tasks, milestones, showcase, portfolio, create |
| `screens/profile.dart` | Profile, settings, roles, achievements, activity, account, privacy, notifications, appearance, language, accessibility, storage, help, about |
| `screens/governance.dart` | Events, elections, candidate, voting, leadership, membership requests, announcements, unit admin |
| `screens/messages.dart` | Inbox and conversation |
| `widgets/ui.dart` | Shared list/feed/section components |
| `main.dart` | App bootstrap, providers, route generation, session-expired handling |

The snapshot is **not** a conformance result. It must be re-verified at audit time and updated if code has changed.

### 6.5 Conformance matrix — 22 rows

This is the centrepiece. One row per module, no omissions.

| Column | Content |
| --- | --- |
| No. | 1–22 |
| Module | Document name |
| Document requirement | Short summary plus cited section |
| Flutter evidence | Screen/symbol and file names |
| Backend evidence | Method + canonical `/api/v1` path(s) |
| Status | Implemented / Partial / Missing / Not applicable |
| Coverage | Implemented / applicable subfeatures and percentage |
| Primary gap | One sentence; “None” only when Implemented |
| Gap ID | Link to the gap register |

Requirements:

- Every row cites at least one document section and one Flutter file, except Missing modules, which cite the document and state “no implementation found”.
- Every Partial or Implemented row cites the exact backend route(s).
- Every Not applicable row cites the document passage that assigns the feature to the PWA.
- The matrix must fit on a landscape page or be split into two linked tables without losing columns.

### 6.6 Detailed module findings

One subsection per module, in numeric order. Each contains:

1. **Documented scope** — what the documents require, with citations; separate Required, Expected, Proposed.
2. **Flutter implementation** — screens, routes, actions, state, empty/error/loading behavior.
3. **Backend support** — routes, auth dependencies, response envelope, field mapping, student permissions.
4. **End-to-end trace** — user action → Flutter handler → HTTP method/path → backend handler → response → UI result.
5. **Verdict** — status, coverage, and what would move it to the next level.
6. **Gaps** — gap IDs with severity and dependency.
7. **Boundary notes** — any PWA/admin overlap.

For Missing modules, keep the subsection short but still state the document requirement, the absence of code, and whether the backend already supports it.

### 6.7 Registration and institutional verification deep-dive

This is a dedicated section, not a paragraph inside module 1. It must cover:

- The three-step registration flow: personal details → institution/academic details → review/submit.
- Compulsory registration number and how the Flutter form enforces it.
- Unit selection during registration and whether it maps to real unit/offering routes.
- Email/OTP verification, resend behaviour and expiry handling.
- Institution selection, domain/institutional email checks and approval state.
- The documented six-month institutional verification rule and what happens to unverified accounts.
- Account deactivation and reactivation paths.
- Password reset and change-password paths.
- 2FA behaviour: Flutter currently surfaces a notice for `requires_2fa` and `requires_admin_2fa_setup`; the audit must state whether a student can complete 2FA in Flutter or is redirected to the PWA.
- Session creation after registration and whether the student lands in the shell or must sign in again.
- Exact backend routes used at each step and their status codes.

Required output: a step table with `Step | Flutter screen/file | Backend route | Success path | Failure path | Status`.

### 6.8 App/PWA boundary table

Columns: Feature | Document allocation | Flutter presence | Backend exposure | Verdict | Note.

Must include at least:

- Formal assessment execution.
- Lecturer and senior academic engagement.
- Alumni, mentor, specialist, researcher and industry participation.
- Project and innovation showcases.
- External project review and expert evaluation.
- Mentor evaluation and certification.
- Approved external opportunities.
- Administration, approvals, moderation and content management.
- Institution subscription administration.
- Payments and financial operations.

### 6.9 Non-functional audits

Four independent sections, each with a checklist, evidence and a verdict. These do not change module statuses but can create P0/P1 gaps.

#### 6.9.1 Session and caching

- Token storage: `flutter_secure_storage` primary, `SharedPreferences` fallback; state whether the fallback is acceptable and when it triggers.
- 30-minute idle expiry in `ApiClient` versus the backend's 60-minute token/session lifetime; explain the interaction and any mismatch.
- 401 handling: session clear, callback, redirect to login, and whether in-flight screens fail safely.
- GET cache TTL (5 minutes), 120-entry cap, persistence, and invalidation on POST/PATCH/DELETE.
- Cache isolation on account switch and logout, including persisted `sc_cache_*` keys.
- Offline fallback: cached data is returned on connection failure; state which screens benefit and which silently show stale data.
- Whether sensitive data (grades, private messages, tokens) is cached in plaintext preferences.
- Whether a cached response can outlive the user's permission or account status change.

#### 6.9.2 Security and permissions

- Role-gated UI: leadership controls only for officials; member vs leader vs unit representative.
- What the client hides versus what the backend enforces.
- Handling of 403 responses: does the UI explain denial, hide the action, or fail silently?
- Student access to admin, external, finance or institution-management routes.
- Deep-link exposure: can a named route be pushed without the required role?
- Secrets in the Flutter bundle and repository.
- Token leakage through logs, error messages or cached responses.
- Whether the app trusts client-side identity fields instead of `/auth/me`.

#### 6.9.3 Visual identity

- Exactly five bottom-navigation destinations: Home, Groups, Academics, Projects, Profile.
- No sidebar, footer or grid-box layout.
- Light palette: royal blue / light blue / white.
- Dark palette: black / gold.
- Bell MT headings and Times New Roman body; state the fallback fonts when assets are unavailable.
- Consistent use of list rows, feed cards, horizontal scrollers and tabs.
- Any screen that violates the documented layout rules.

#### 6.9.4 Accessibility and offline

- Text scaling and overflow at large font sizes.
- Contrast in both themes.
- Semantic labels for icons and actions.
- Touch-target sizes.
- Keyboard and screen-reader traversal on web/desktop targets.
- Offline behaviour per module: read-only cache, explicit offline banner, or silent failure.
- Error, empty and loading states on every screen family.

### 6.10 Backend student-route appendix

A full table of every student-facing canonical `/api/v1` route. Required columns:

| Method | Path | Handler | Auth dependency | Student relevance | Flutter consumer | Coverage status |
| --- | --- | --- | --- | --- | --- | --- |

Rules:

- Use canonical `/api/v1` paths only; do not duplicate deprecated unversioned aliases.
- Include method, not just path; a path with GET and POST is two rows.
- “Student relevance” is Yes / Conditional / No, with a one-line reason.
- “Flutter consumer” names the screen/symbol or says “None”.
- “Coverage status” is Consumed / Unused / Blocked / Boundary.
- Group by domain (academic, identity, groups, events, communication, projects, representation, assessment, mentorship, productivity, external).
- Report totals: student-relevant routes, consumed, unused, blocked, boundary.
- The appendix may be long; completeness matters more than brevity.

### 6.11 Gap register

One row per gap, linked from the module sections.

| Field | Content |
| --- | --- |
| ID | `GAP-001` sequential |
| Module | 1–22 or Non-functional |
| Gap | Specific missing behaviour or contract mismatch |
| Evidence | File/symbol + route + document reference |
| Impact | Student-visible consequence |
| Severity | P0 / P1 / P2 / P3 |
| Dependency | Other gap IDs or backend work |
| Effort | S / M / L, with the sizing assumption stated |
| Proposed resolution | One or two sentences, not an implementation plan |

Do not combine unrelated gaps into one row. Do not list a gap without evidence.

### 6.12 Prioritized remediation roadmap

Order all Partial and Missing modules plus P0/P1 non-functional gaps. Use:

- **P0 — Correctness/security blockers:** broken primary flows, unauthorized access, data exposure, screens that call non-existent routes.
- **P1 — Core documented student flows:** registration, groups, academics, projects, resources, assessments awareness.
- **P2 — Collaboration and governance:** messaging, announcements, notifications, events, elections, unit coordination.
- **P3 — Depth and polish:** mentorship, competency, Smart Study, peer assistance, portfolios, accessibility, offline refinement.

For each item: outcome, modules/gaps covered, dependencies, effort (S/M/L) and a suggested sequence. Do not invent calendar estimates; if delivery dates are needed, state the assumption used.

### 6.13 Reproduction and limitations

- Commands used to inventory Flutter routes and API paths.
- Commands used to extract backend routes.
- Whether the app was run against a live backend, with which account, and which flows were exercised.
- The seeded student fixture (`backend/scripts/seed_student_fixture.py`) and whether it was used.
- What could not be verified (for example, device-only behavior, SMS/email delivery, 2FA, payment providers).
- Known environment limits, including no Android SDK and no local APK.
- Any code changed during the audit — expected: none.

### 6.14 Open decisions

A short list of requirements that cannot be resolved by evidence and need the owner. Examples:

- Whether a proposed screen becomes mandatory.
- Whether a PWA-bound feature should remain read-only in Flutter.
- Whether unused student backend routes are future scope or dead scope.
- Whether “Implemented” requires runtime verification for every module or only code-trace verification.
- Whether coverage percentages or raw counts are the official reporting metric.

---

## 7. Audit procedure

### Step 1 — Extract requirements

1. Read `frontend-flutter.txt` in full; extract navigation, screen, visual and interaction requirements.
2. Read the 22-module table and App/PWA boundary in `Full_Implementation.txt`.
3. Read the domain specs only for modules with detailed requirements.
4. Assign each requirement an ID, source citation and classification (Required / Expected / Proposed / PWA-bound).
5. Build a requirement checklist per module before looking at the implementation, to avoid grading the code against itself.

### Step 2 — Inventory Flutter

1. Enumerate every route in `core/routes.dart`.
2. Enumerate every screen class and map it to a route and module.
3. Enumerate every API call, including strings built dynamically; resolve the final path and method.
4. Record the state source for each screen: live API, cache, local constant, or mixed.
5. Record primary actions and whether they are wired to POST/PATCH/DELETE.
6. Record role checks and hidden controls.
7. Record empty, loading and error states.

### Step 3 — Inventory backend

1. Import the FastAPI app and enumerate canonical `/api/v1` routes.
2. Capture method, path, handler, auth dependency and response model where declared.
3. Classify routes as student-relevant, conditional, admin/external, or boundary.
4. Group by domain and count.
5. Do not trust path names alone; confirm handler behavior and auth.

### Step 4 — Map contracts

For every Flutter call:

1. Match method and path against the backend table.
2. If no exact match, check for a renamed path, prefix mismatch or alias.
3. Confirm the response envelope (`items`, `results`, `data`, direct list) against `ApiClient.asList`/`asMap`.
4. Confirm field names used by `pick()` against the backend schema.
5. Confirm the route accepts the student role.
6. Record the result as Consumed, Blocked, Mismatched or Boundary.

### Step 5 — Verify end-to-end

Where the environment permits:

1. Start the backend.
2. Use the seeded student fixture to obtain a student session.
3. Exercise the primary action for each Implemented candidate.
4. Record request path, status code and visible result.
5. If runtime verification is impossible, label the row Partial and state “code-trace only”. Never mark it Implemented on code presence alone.

### Step 6 — Assign statuses

Apply the definitions in §5.4. Use the checklist, not impression. Resolve disputes by returning to evidence.

### Step 7 — Non-functional passes

Run the four checklists independently. A passing module can still have a P0 non-functional gap.

### Step 8 — Build the gap register and roadmap

Convert every Partial/Missing verdict and every non-functional failure into a specific gap. Rank by severity and dependency. Ensure every roadmap item links back to a gap ID.

### Step 9 — Quality gate

Before delivery, confirm:

- All 22 modules have a verdict.
- Every Implemented row has Flutter + backend + document evidence and was end-to-end verified.
- Every Partial row states exactly what is missing.
- Every Missing row states what the backend already supports, if anything.
- Every Not applicable row cites the PWA allocation.
- The route appendix covers all student-relevant canonical routes.
- No finding relies on a guessed endpoint or field.
- Counts in the executive summary match the tables.
- The report states what was not verified.

---

## 8. Known starting hypotheses to verify

These are **not findings**. They are the specific places where the current code and documents appear most likely to diverge; the audit must confirm or reject each one with evidence.

| Area | Hypothesis to check |
| --- | --- |
| Smart Study | No dedicated Smart Study screen exists, although the 22-module table requires academic assistance, study support and intelligent recommendations. Check whether AI routes exist and whether Home/Academics expose them. |
| Mentorship | Mentorship is mentioned in Home opportunities and the 22-module table, but there may be no mentor access or development screen. Check PWA allocation before scoring. |
| Competency development | No obvious competency evidence screen. Check whether portfolios, projects or profile achievements substitute, or whether the module is genuinely missing. |
| Peer assistance | No obvious peer-support workflow. Check group discussions and messaging for an implicit implementation. |
| Innovation | Projects may cover project work but not problem identification, ideas or prototypes as separate capabilities. Verify. |
| Student portfolios | `PortfolioScreen` and `ShowcaseScreen` exist; confirm they call real project/portfolio routes and can add or publish work. |
| External engagement access | Home has opportunities and articles; confirm whether student access is read-only and whether PWA-bound participation is correctly separated. |
| Elections and governance | Events, elections, candidate, voting, leadership, membership requests, announcements and unit admin screens exist; verify candidate data, vote submission, eligibility and result handling against backend election routes. |
| Impeachment | The documents mention impeachment participation; check whether Flutter exposes it and whether the backend has a student route. |
| Unit coordination | `UnitAdminScreen` and unit detail exist; verify unit-representative permissions, cross-group coordination and whether ordinary students see admin controls. |
| Groups | Creation, discover/join and leave may be incomplete; the screens largely read existing groups. Verify create/join/request membership end-to-end. |
| Communication | Inbox and conversation exist; verify send, group/unit messaging, attachments and unread state. |
| Announcements | Read screens exist in groups and leadership; verify create/edit/delete for authorised officials. |
| Notifications | Notification centre and read/dismiss calls exist; verify pagination, unread counts and category filters. |
| Learning resources | Resources and viewer exist; verify upload/download, file types and access control. |
| Timetable | Timetable screen exists; verify it reads real timetable data rather than a catalogue or empty state. |
| Academic activities | Events and group activities exist; verify they map to the academic activity requirement, not only social events. |
| Assessments | `AssessmentsScreen` and `AssessmentSummaryScreen` exist; confirm awareness-only boundary and no assessment execution. |
| Subscriptions and payments | The Flutter docs put these under Account; check whether Flutter exposes student subscription state or defers to the PWA. |
| Registration | Three-step screens and OTP exist; verify compulsory registration number, unit selection, institution verification, six-month rule and deactivation against backend. |
| Reporting | `ReportContentScreen` exists; distinguish content reporting from the “reporting and activity records” module, which may mean participation records. |
| Backend-only scope | Several student-relevant routes may have no Flutter consumer; inventory them and decide whether they are future scope or dead scope. |
| Contract drift | `ApiClient` uses tolerant `pick()`/`asList()` helpers that can mask renamed fields; verify field names rather than trusting that a screen renders. |

---

## 9. Evidence standard

Every factual claim in the audit must carry:

1. **Flutter evidence** — file path and symbol/screen name.
2. **Backend evidence** — HTTP method and canonical `/api/v1` path, plus handler module where useful.
3. **Document evidence** — file and section/heading, or line reference where available.
4. **Observation** — what happens, including status code or UI state.

Rules:

- No line-number citations are required, but symbols and paths are mandatory.
- A screenshot is optional supporting evidence, never the only evidence.
- “Looks implemented” is not evidence.
- A route existing is not proof the screen works; the response shape must match.
- A screen existing is not proof the feature works; the action must reach the backend.
- If runtime verification was not possible, say so in the row and in the executive summary.
- Cached or seeded data must be labelled; it cannot support an Implemented verdict.
- Do not expose secrets, tokens or personal data in the report. Use redacted examples.

---

## 10. Severity, effort and priority definitions

### Severity

| Level | Meaning |
| --- | --- |
| P0 | Security/privacy breach, broken core flow, data loss, or a screen that cannot function against the backend. |
| P1 | A documented core student module is Partial/Missing or a primary action is unavailable. |
| P2 | A secondary collaboration/governance capability is missing or degraded. |
| P3 | Polish, accessibility, consistency or a Proposed item. |

### Effort

| Size | Meaning |
| --- | --- |
| S | One screen or one endpoint; no schema or cross-module change. |
| M | Several screens or one service/workflow; moderate contract work. |
| L | Cross-module workflow, new backend capability, or unclear requirements. |

State the sizing assumption. Do not convert S/M/L into days without an engineering estimate.

### Roadmap rules

- P0 items come first, regardless of module order.
- A Partial module with one small missing action may rank above a Missing module with a large dependency.
- Group items that share a backend dependency.
- Every roadmap item names the outcome, not the file to edit.
- Proposed/documentation gaps are separate from implementation gaps.

---

## 11. Acceptance criteria for the audit

The audit is complete only when all of the following are true:

1. All 22 modules appear in the matrix with one of the four statuses.
2. Every Implemented module has Flutter evidence, backend evidence, document evidence and an end-to-end verification note.
3. Every Partial module names the missing subfeatures and the blocker.
4. Every Missing module states whether backend support already exists.
5. Every Not applicable module appears in the boundary table with a citation.
6. Registration has its own deep-dive with a step table covering all documented checkpoints.
7. All four non-functional sections are present and evidence-based.
8. The route appendix lists every student-relevant canonical `/api/v1` route with method and consumption status.
9. The gap register contains every gap referenced in the report, with no orphan IDs.
10. The roadmap covers every Partial/Missing module and every P0/P1 non-functional gap.
11. Counts reconcile across the executive summary, matrix and appendix.
12. The reproduction section states exactly what was run and what was not.
13. No code was modified during the audit.
14. The report is at least 40 rendered pages and remains readable as a Markdown source.

---

## 12. Report style

- Engineering tone; direct verdicts; no marketing language.
- Define terms before using them.
- Prefer tables for status, coverage, routes and gaps.
- Use short prose for reasoning and evidence.
- Distinguish clearly between “document requires”, “backend supports”, “Flutter implements” and “verified at runtime”.
- Put the most important gap first in each module subsection.
- Do not bury a P0 in a footnote.
- Use consistent module numbers and gap IDs throughout.
- Every acronym is expanded on first use.
- No invented endpoints, screens or document sections.

---

## 13. Risks and constraints

| Risk | Effect | Mitigation |
| --- | --- | --- |
| Documents mix requirements with proposals | Over-scoring or unfair gaps | Classify every requirement; score only Required/Expected. |
| Backend has 953 v1 routes, many irrelevant | Appendix becomes noisy | Define student relevance explicitly; group by domain; report totals. |
| Deprecated unversioned aliases duplicate v1 | Inflated route counts | Canonical `/api/v1` only. |
| `pick()`/`asList()` hide field mismatches | False Implemented verdicts | Verify response schemas, not just rendered fallbacks. |
| Flutter can run on web but not Android here | Device behaviour unverified | State web/desktop verification only; do not claim mobile parity. |
| No seeded student in some environments | Cannot exercise flows | Use `backend/scripts/seed_student_fixture.py`; document credentials handling. |
| 2FA cannot be completed in Flutter | Registration/login flow may dead-end | Audit the handoff to PWA and record it as a gap or boundary. |
| PWA-bound features appear in Flutter | Double counting | Boundary table; exclude from module coverage. |
| Audit drifts into redesign | Scope creep | Findings describe gaps; the roadmap names outcomes, not a redesign. |

---

## 14. Out-of-scope work that must not sneak in

- Adding screens or endpoints while auditing.
- “Fixing” a mismatch instead of documenting it.
- Rewriting the theme or navigation.
- Running a full penetration test.
- Grading backend code style.
- Auditing PWA screens beyond confirming the boundary.
- Producing APK/store assets.
- Making product decisions on the owner's behalf.

If the audit uncovers a security defect, document it with a P0 gap and a minimal reproduction; do not exploit it or change production data.

---

## 15. Definition of done

A developer can read the audit and answer, without opening the code:

- Which of the 22 modules are Implemented, Partial, Missing or Not applicable.
- For each Partial module, exactly what is missing.
- Which Flutter screens and backend routes support each module.
- Which documented student routes have no Flutter consumer.
- Which Flutter calls have no backend route or the wrong response shape.
- Whether registration and six-month institutional verification are genuinely implemented.
- Whether the app respects the App/PWA boundary.
- Which gaps are P0 and what order to address them in.

The audit is current-state evidence. It does not declare the system complete, and it does not hide unverified behaviour behind a green status.
