# Test execution report

Executed on 2026-11-24 against the working tree (no commit was created).

| Suite | Command | Result |
| --- | --- | --- |
| Flutter static analysis | `flutter analyze` (repo root `frontend/flutter`) | 116 findings, **0 errors, 0 warnings**, all info-level lints |
| Flutter unit/widget tests | `flutter test` | **19 passed, 0 failed** |
| Flutter release web build | `flutter build web --release` | **built** `build/web`; wasm dry-run warning only |
| PWA unit tests | `npm test` | **5 passed, 0 failed** (cache scoping, expiry, account-switch isolation) |
| PWA production build | `npm run build` | **built**; single chunk 1.29 MB minified / 335 kB gzip (warning) |
| Backend conformance + runtime | `venv/Scripts/python.exe scripts/conformance_test.py --runtime` | 22 modules: 0 missing, 22 partial; Flutter contracts 72 checked / **0 failures**; PWA contracts 115 checked / **0 failures**; runtime 22 pass / 0 warn / 0 fail |
| Backend route inventory | `venv/Scripts/python.exe scripts/export_frontend_inventory.py` | 957 `/api/v1` routes; 96 Flutter route constants; 61 PWA route entries |
| Generated screen register | `venv/Scripts/python.exe scripts/generate_screen_catalog.py` | **402 screens** (175 Flutter, 227 PWA); register rows verified at 402; generator exits non-zero if the total differs |

## Interpretation

- `flutter analyze` exit status is 0; no error or warning severity findings.
- The conformance harness reports every module as `partial` because its
  route-linking heuristic looks for a switch-based router and does not count
  calls made through helper functions. That is a limitation of the harness, not
  evidence of a broken contract; the contract check itself ran with zero
  failures.
- Widget tests cover branding, feature catalogue, pagination, foundation pages
  and the welcome screen. They do **not** cover the representation, mentorship,
  Smart Study or generated record screens. Those were verified by analysis and
  release compilation only.
- Generated screens are list/detail views over real `GET` collections. They
  have no create/edit workflow, and the PWA production build is 1.29 MB
  (335 kB gzip) because the catalogue ships with the application.
- No browser end-to-end suite and no Android build were run. The Android SDK is
  intentionally out of scope per the standing instruction.
- `backend/tests/conftest.py` is broken (`app.database` import, unprovisioned
  test database), so pytest was not executed.

## Reproduce

```bash
# Flutter
cd frontend/flutter
flutter analyze
flutter test
flutter build web --release

# PWA
cd frontend/pwa
npm test
npm run build

# Backend
cd backend
venv/Scripts/python.exe scripts/conformance_test.py --runtime
venv/Scripts/python.exe scripts/export_frontend_inventory.py
```

On Windows with this machine's Flutter install, invoke the tools through
`/c/Users/njoro/flutter-sdk/bin/cache/dart-sdk/bin/dart.exe` and
`/c/Users/njoro/flutter-sdk/bin/cache/flutter_tools.snapshot` (see
`docs/RUN_AND_DEVICE_TESTING.md`).
