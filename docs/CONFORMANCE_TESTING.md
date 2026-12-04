# Testing Flutter, Backend and PWA Against the Documents

This is the practical test system for the question: **what did we implement, and does it actually work against the backend and the documents?**

It has four layers. The first two are automated; the last two are the evidence a reviewer must still gather.

| Layer | What it proves | Command |
| --- | --- | --- |
| Document-to-code conformance | Every documented module has its expected screens, named routes and backend routes, and Flutter/PWA calls resolve to real backend methods and paths | `python scripts/conformance_test.py` |
| Runtime service smoke | A real student session can reach the read-only student services the app depends on | `python scripts/conformance_test.py --runtime` |
| UI tests | Flutter widgets, PWA cache/session logic | `flutter test`, `npm test` |
| Manual screen walkthrough | The screen actually performs the user action, handles empty/error states and respects permissions | checklist below |

The generated report is `docs/CONFORMANCE_REPORT.md`; machine-readable results are in `docs/conformance/results.json`; the requirement catalog is `docs/conformance/requirements.json`.

---

## 1. Run the conformance test

From the project root:

```bash
cd backend
venv/Scripts/python.exe scripts/conformance_test.py
venv/Scripts/python.exe scripts/conformance_test.py --runtime
```

`--runtime` needs the backend database and the seeded student:

```bash
venv/Scripts/python.exe scripts/seed_student_fixture.py
```

The fixture is idempotent. It creates an active student, ensures the `student` role is assigned, and uses the password in `FIXTURE_STUDENT_PASSWORD` (default `FixturePass123!`). Do not use that password outside development or CI.

`--strict` exits non-zero when any of these are true:

- a Flutter or PWA API call has no matching backend method/path;
- a catalogued backend route is missing;
- an expected screen or named route is missing.

Run `--strict` only after accepting the baseline, otherwise known gaps make CI red.

## 2. What the test actually checks

### 2.1 Module evidence

`docs/conformance/requirements.json` maps all 22 student modules from `Full_Implementation.txt` to:

- expected Flutter screen classes;
- expected named routes in `core/routes.dart`;
- expected canonical backend routes (`METHOD /path`);
- manual checks that cannot be automated from source.

For each module the report shows:

- screens found / expected;
- named routes mapped to a `main.dart` generator case / expected;
- backend routes found / expected;
- backend routes called by Flutter;
- a result: `evidence-present`, `partial` or `missing`;
- the exact gaps.

**`evidence-present` is not "Implemented".** It means the documented UI evidence and at least one Flutter-to-backend link exist. The manual checks and runtime smoke still decide whether the module works.

`partial` means at least one documented screen, route or backend link is missing. `missing` means no meaningful Flutter implementation was found.

### 2.2 API contract

The static check parses:

- `ApiClient.instance.get/post/patch/delete('...')`;
- `_api.get/post/patch/delete('...')` in the auth provider;
- helper calls `_list`, `_safe`, `_map`, `_getMap`, `_getList`;
- PWA `api.get/post/put/patch/delete('...')`.

It normalises `$id`, `${...}` and `{id}` parameters, then matches method and path against the canonical `/api/v1` route table. Deprecated unversioned aliases are ignored on purpose.

A failure means the screen or service call cannot work against the current backend, regardless of how good the UI looks.

### 2.3 Runtime smoke

The runtime pass signs in the seeded student, then calls read-only services:

- `/health`, `/auth/me`, `/notifications`, `/announcements`, `/events`;
- `/opportunities`, `/projects`, `/groups`, `/academic/units`;
- `/academic/unit-memberships`, `/me/assessments`, `/productivity/week`;
- `/awards`, `/elections`, `/conversations`, `/unit-representatives`;
- `/portfolio/items`, `/showcase`, `/forums`;
- `/institutions/me/entitlement`, `/financial/subscriptions/me`,
  `/auth/notification-preferences`.

It logs out afterwards. It creates only a session record and does not write student data.

Result meanings:

- **PASS** — 2xx.
- **WARN** — 401, 403 or 404. Either the student role lacks a permission the screen needs, or the route is not meant for this account.
- **FAIL** — 5xx, a validation error, or a network failure.

A WARN is not automatically a backend bug, but it is a real user-facing gap until proven otherwise: the Flutter screen will show an empty state or an error.

### 2.4 PWA contract

The same method/path matcher runs over `frontend/pwa/src/**/*.js|jsx|mjs`. This checks that the PWA's service calls still exist in the backend. It does not test PWA rendering; that remains `npm test` and manual browser verification.

## 3. Current baseline

Generated on 23 November 2026 with the seeded student:

| Result | Count |
| --- | --- |
| Modules with expected UI evidence present | 18 |
| Partial modules | 2 |
| Missing modules | 2 |
| Flutter API calls checked | 57 |
| Flutter contract failures | 5 |
| PWA API calls checked | 115 |
| PWA contract failures | 0 |
| Runtime smoke | 18 pass / 3 warn / 1 fail |

### Flutter contract failures

| Call | Source | Diagnosis |
| --- | --- | --- |
| `GET /project-tasks` | `screens/projects.dart:447` | No list route; backend only exposes `PATCH /project-tasks/{task_id}` |
| `GET /project-milestones` | `screens/projects.dart:512` | No list route; backend only exposes milestone completion/review |
| `GET /search` | `screens/home.dart:702` | No backend search route |
| `PATCH /auth/me` | `screens/profile.dart:174` | `/auth/me` is GET only; profile edits do not persist |
| `POST /reports` | `screens/home.dart:954` | No general report route; moderation reports live under community/admin routes |

These are the first screen/service bugs to resolve. They are not styling issues.

### Runtime warnings and failure

| Call | Result | Meaning |
| --- | --- | --- |
| `GET /academic/units` | 403 `unit.view` | Ordinary student role does not hold the permission the units catalogue requires |
| `GET /elections` | 403 `election.view` | Student role can vote but cannot list elections |
| `GET /academic/unit-memberships` | 403 `institution.view` | The student's own unit list is gated behind an institution permission |
| `GET /financial/subscriptions/me` | 422 | Backend requires a `subscriber_type` query parameter that Flutter does not send |

The 403s should be checked against a production-provisioned student account before being called defects; the fixture now has the ordinary `student` role, so they are not caused by a missing role.

### Module gaps visible from the static check

- **Module 10 Smart Study — missing:** no Flutter screen despite backend productivity/insights/study-plan routes.
- **Module 15 Mentorship — missing:** no Flutter screen despite backend mentorship routes.
- **Module 13 Student communities — partial:** groups screens exist, but no Flutter call links to the clubs/communities routes.
- **Module 18 Innovation — partial:** project screens exist, but no AI idea/plan/incubation calls are wired.

Modules 1–9, 11, 12, 14, 16, 17, 19–22 have expected UI evidence; several still have catalogued backend capabilities that Flutter never calls. Those are listed under each module in the report and are not automatically defects.

## 4. Manual screen walkthrough

The automated test cannot know whether a list row opens the right detail, whether a vote is idempotent, or whether a leadership control is hidden from a normal member. Use the seeded student and, where needed, a second account with an official role.

For each module in the report:

1. Sign in as the fixture student.
2. Open the module from its documented navigation path.
3. Confirm the screen loads real data, not a placeholder.
4. Perform the primary action.
5. Confirm the backend receives the expected method/path (backend log or browser network panel).
6. Confirm the UI updates and the action survives a refresh.
7. Repeat with an unauthorised account where the module has restricted controls.
8. Record the result against the module's manual checklist in `CONFORMANCE_REPORT.md`.

Minimum manual flows:

| Flow | What to prove |
| --- | --- |
| Registration | Three steps, compulsory registration number, OTP, institution review, no lost data on back navigation |
| Login/logout | Session stored securely, logout clears cache and returns to sign-in |
| Profile edit | Changes persist (currently blocked by the `PATCH /auth/me` mismatch) |
| Groups | Create/join/request membership; leader controls hidden from ordinary members |
| Academics | Units, timetable and resources show the student's real data |
| Assessments | Awareness only; no formal assessment execution in Flutter |
| Projects | Create, add member, task completion, milestone completion |
| Elections | Eligibility, candidate list, one vote, confirmation, results visibility |
| Messages | Send and receive, unread state, no cross-account cache bleed |
| Notifications | Read/dismiss updates the count and survives refresh |
| Offline | Cached GET is shown with a clear stale/offline indication |

## 5. Flutter and PWA test suites

```bash
cd frontend/flutter
flutter analyze
flutter test
flutter build web --release
```

```bash
cd frontend/pwa
npm test
npm run build
```

The Flutter suite currently covers response-envelope helpers and the welcome screen. The PWA suite covers cache expiry, account isolation and cache revocation. These are unit/UI checks, not substitutes for the conformance report.

## 6. Backend pytest status

`backend/tests/conftest.py` currently imports `app.database` (the project exposes `app.db.session`) and targets a hard-coded `smartcomrade_test` database that is not provisioned on this machine. As a result, the legacy pytest suite is not a reliable gate yet. The conformance harness is standalone and does not depend on it.

Before relying on pytest:

1. Point the test database at a provisioned PostgreSQL instance.
2. Change the import to `app.db.session.get_db`.
3. Keep the transaction rollback fixture.
4. Add contract tests for the five failures above.

## 7. Adding a requirement

Edit `docs/conformance/requirements.json`:

```json
{
  "module": 23,
  "name": "Example",
  "area": "Academics",
  "pwa_bound": false,
  "doc": "Full_Implementation.txt section ...",
  "screens": ["ExampleScreen"],
  "routes": ["example"],
  "backend": [["GET", "/example"]],
  "manual_checks": ["The example flow works end to end"]
}
```

Then re-run. Keep paths canonical and without the `/api/v1` prefix. Use `{}` for parameters in expected backend routes; the matcher also accepts `{name}`, `$id` and `${...}` in Flutter.

## 8. CI

`.github/workflows/verify.yml` runs:

- backend compile;
- migrations;
- student fixture;
- `conformance_test.py --runtime`;
- security probe;
- PWA tests/build;
- Flutter analyze/test/web build.

The conformance report is uploaded as an artifact. The step is deliberately non-strict for now because the five Flutter contract failures are known; switch to `--strict` once they are fixed.

## 9. What this test does not prove

- That every documented subfeature is implemented. The catalog is a minimum evidence set, not an exhaustive requirements list.
- That a screen is visually correct or accessible. Use the visual/accessibility review.
- That a write action is idempotent, authorised correctly or safe under concurrency. Use targeted backend tests and manual flows.
- That email, SMS, payments, AI or file scanning work. Those need provider-level tests.
- That the PWA matches the Flutter app. They are tested separately.

Use the report as the map, not as the final verdict.
