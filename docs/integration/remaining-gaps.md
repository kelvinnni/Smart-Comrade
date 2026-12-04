# Remaining gaps

This list is deliberately conservative. Anything not verified in this pass is a
gap, even where files exist.

## Blocking the "entire system implemented" claim

1. **PWA role and module architecture is not in place.**
   The mandate requires `src/roles/{student,lecturer,school-admin,institution-admin,county-admin,regional-admin,super-admin,mentor,external}/`
   with dashboards, route files, navigation and workspace entry points, plus
   `src/modules/*` for canonical business screens. Today the PWA still uses
   `src/pages/app` and `src/pages/admin` with a shared layout. No files were
   moved, because moving 59 registered routes without per-route tests would
   break working screens.
2. **PWA role dashboards do not exist.** There is one application shell, not
   nine role-specific dashboards. Dashboard content is not differentiated by
   role in the PWA.
3. **PWA themes are not the mandated pair.** The PWA remains teal/white. The
   Black & Gold default, Teal & White alternative, persisted selection and
   coverage across every surface are not implemented.
4. **The full bespoke screen catalogue is not implemented.** The mandate lists
   roughly 500 screens across both applications. Delivered: a 402-screen
   generated register over real collections (175 Flutter, 227 PWA), on top of
   96 Flutter route constants and 61 PWA route entries. That covers breadth, not
   the bespoke workflows (assessment execution, marking, dashboards, multi-step
   forms) the catalogue describes. No placeholder screen was added to inflate
   the number.
5. **Flutter directory architecture is only partially migrated.**
   New representation workspaces use
   `features/representation/presentation/screens/{group,school,institution,county,shared}/`.
   Existing student screens still live in `lib/screens/*.dart` and the
   `lib/features/*` files are declaration-only feature catalogues, not screens.
   The canonical-location rule is therefore not yet true across the app.
6. **No end-to-end browser or device workflow test was executed.** Verification
   in this pass was static analysis, unit/widget tests, release builds and the
   backend conformance/runtime harness.
7. **Generated screens are read-only.** They list and open real collections but
   have no create, edit or delete actions. Writing stays in the dedicated module
   screens; generic forms were deliberately not derived from response shapes.

## Functional gaps inside implemented areas

- Representation: school/institution/county screens read real contracts, but
  school "issues", institution "dialogue minutes" and county "analytics" reuse
  the shared reports screen rather than dedicated canonical screens.
- Representation: group membership rows show member status and join date only;
  the members endpoint returns user ids without profile names, so no name is
  invented. A profile-enriched contract would improve this screen.
- Representation: county verdict voting is exposed through a menu; eligibility
  is enforced only by the backend, and no in-app confirmation step explains the
  consequence before the request is sent.
- Mentorship: the student screen lists mentorships, goals and sessions and can
  request a mentor or propose a goal/session. Accepting/declining requests,
  confirming sessions and progress updates are not exposed.
- Mentorship: `/mentors` returns profiles; the picker label falls back to
  "Mentor profile" when a profile has no headline/expertise/department.
- Smart Study: insights are rendered generically from the response map; no
  typed schema validation.
- Search/report/profile/subscription additions from the previous pass are wired
  but the conformance harness still reports every module as `partial` because
  its route-linking heuristic expects a switch-based router.

## Verification gaps

- 116 `flutter analyze` findings are info-level lints; none are errors or
  warnings. Pre-existing style lints remain (curly braces, deprecated Radio
  APIs, `unnecessary_underscores`).
- `flutter build web --release` emits a WebAssembly dry-run warning from
  `flutter_secure_storage_web` (legacy `dart:html`/`dart:js`). The JavaScript
  build succeeds.
- PWA production build emits a single-chunk size warning (1.26 MB minified).
- Backend `backend/tests/conftest.py` remains broken (`app.database` import and
  an unprovisioned `smartcomrade_test` database), so the pytest suite was not
  used as evidence.
- `pip-audit` is unavailable locally; no dependency vulnerability scan was run.

## Security risks carried forward

- `backend/.env` contains a plaintext AI provider key and a database password.
  Values are not repeated here. Rotate both and load them from a secret store.
- No penetration test was performed. The security report records only checks
  that were actually run.
