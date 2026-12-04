# Running Smart Comrade locally and connecting a phone or emulator

This is the practical runbook for the backend, the React PWA and the Flutter
student app, plus the manual test script used to check a device connection.

No Android SDK was installed and no APK was built in this pass (standing
constraint). Everything below assumes the SDK/emulator already exist on the
machine.

## 0. Ports and addresses

| Piece | Address |
| --- | --- |
| FastAPI | `http://127.0.0.1:8000` (also `/api/v1`) |
| PWA dev server | `http://localhost:5173` |
| Android emulator → host | `10.0.2.2` |
| Physical phone → host | the machine's LAN IP, or `localhost` through `adb reverse` |

## 1. Backend

```bash
cd backend
source venv/Scripts/activate            # Git Bash on Windows
alembic upgrade head
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Check it is alive:

```bash
curl -s http://127.0.0.1:8000/api/v1/health
```

Seed data (only if the database is empty):

```bash
python -m app.scripts.seed
python scripts/seed_student_fixture.py
```

The fixture student is `student.fixture@smartcomrade.app` with password
`FixturePass123!`. Do not use fixture credentials outside local development.

`--host 0.0.0.0` matters: binding to `127.0.0.1` makes the API unreachable from
an emulator or phone.

## 2. PWA

```bash
cd frontend/pwa
npm install
npm run dev -- --host
```

Open `http://localhost:5173`. Vite proxies `/api/v1` to
`http://127.0.0.1:8000` and strips the prefix; the backend also exposes the
unversioned mount, so both work in development.

For a phone on the same network, open `http://<LAN-IP>:5173` and make sure
`VITE_PROXY_TARGET` still points at the backend host reachable from this
machine.

Production build check:

```bash
npm run build && npm run preview
```

## 3. Flutter student app

The API base URL is compiled in:

```dart
// lib/core/config/app_config.dart
String.fromEnvironment('API_BASE_URL', defaultValue: 'http://10.0.2.2:8000/api/v1')
```

That default is correct for the Android emulator. For web/desktop or a physical
phone, override it:

```bash
flutter run --dart-define=API_BASE_URL=http://localhost:8000/api/v1
```

On this machine the `flutter` shim is not on `PATH`; use:

```bash
"/c/Users/njoro/flutter-sdk/bin/cache/dart-sdk/bin/dart.exe" \
  "/c/Users/njoro/flutter-sdk/bin/cache/flutter_tools.snapshot" run \
  --dart-define=API_BASE_URL=http://10.0.2.2:8000/api/v1
```

### 3.1 Android emulator

```bash
flutter emulators                 # list AVDs
flutter emulators --launch <id>   # start one
flutter devices                   # confirm it is attached
flutter run -d emulator-5554 --dart-define=API_BASE_URL=http://10.0.2.2:8000/api/v1
```

`10.0.2.2` is the emulator's alias for the host loopback. `localhost` inside the
emulator is the emulator itself and will not reach FastAPI.

If the screen loads but every request fails, confirm the backend was started
with `--host 0.0.0.0` and that Windows Firewall allows port 8000.

### 3.2 Physical Android phone, USB

```bash
adb devices
adb reverse tcp:8000 tcp:8000      # phone localhost:8000 -> host:8000
flutter run -d <device-id> --dart-define=API_BASE_URL=http://localhost:8000/api/v1
```

`adb reverse` also works for the PWA if you reverse 5173.

### 3.3 Physical Android phone, wireless debugging

```bash
adb pair <phone-ip>:<pair-port>     # code shown on the phone
adb connect <phone-ip>:<port>
adb devices
flutter run -d <device-id> --dart-define=API_BASE_URL=http://<LAN-IP>:8000/api/v1
```

Phone and computer must be on the same network. If the connection times out,
check that the network is not "client isolation" (common on guest Wi-Fi).

### 3.4 iOS simulator / desktop (if available)

```bash
flutter run -d macos --dart-define=API_BASE_URL=http://localhost:8000/api/v1
flutter run -d chrome --dart-define=API_BASE_URL=http://localhost:8000/api/v1
```

Chrome needs CORS to allow `http://localhost:5173` (already configured in the
backend CORS list; confirm the origin if you change ports).

## 4. Manual test script

Run in this order; each step is a real workflow, not a button check.

### 4.1 Authentication

1. Open the Flutter app, tap **Create a student account**, complete the steps.
2. Verify the email if the environment requires it.
3. Sign in with the fixture student.
4. Confirm the shell opens on Home and the five tabs are present.
5. Sign out and sign back in; the session must survive an app restart.

### 4.2 External account handoff

1. Create or use an external account.
2. Sign in from the **Flutter app**.
3. Expected: no student shell. The device browser opens the PWA login URL
   (`PWA_BASE_URL`, default `http://localhost:5173/login`).
4. If no browser handler exists, a message tells the user to open the PWA.
5. Confirm the Flutter app did not store a session (sign in again: it must ask
   for credentials).

### 4.3 Smart Study (module 10)

1. More services → **Smart Study**.
2. Insights and week sections load; empty states are readable.
3. **Create a study plan** with two topics → plan is accepted.
4. **Start a study session**, wait, end it with a rating → session appears in the
   list and the timer stops.
5. **Missed classes** → record one → **Catch up** creates a task.

### 4.4 Mentorship (module 15)

1. More services → **Mentorship**.
2. Access section shows eligibility values, not field names.
3. **Request a mentor** with a scope of at least five characters.
4. **Add a goal** from a relationship's menu.
5. **Propose a session** with a date/time; the proposal appears in Sessions.

### 4.5 Representation

1. More services → **Representation**.
2. Counts for group/school/institution/county load from elections,
   impeachments, groups and appointments.
3. **Group representation** → open a group → schedule a meeting → publish an
   announcement. Both appear in their sections.
4. **School representation** → school elections list.
5. **Institution representation** → institution elections and cases.
6. **County representation** → county elections; the vote menu is visible, and
   the backend rejects it for an ineligible account (expected error, shown as a
   readable message).
7. **My representation reports** → submit a report → it appears with status
   "Pending". Confirm no raw field names are displayed.

### 4.6 PWA (web)

1. Sign in at `http://localhost:5173/login` as lecturer/admin.
2. Open Assessments: builder → publish → take → grade → release results, in the
   order the backend allows.
3. Open Admin → Academic structure: institution → school → course → unit.
4. Verify payment status comes from the backend, never from the click alone.

### 4.7 Failure checks

1. Stop the backend. Every Flutter list shows its error/empty state, not a
   crash.
2. Turn on airplane mode mid-session; the app must not show stale data as fresh.
3. Sign in with a suspended account: route policy redirects to account
   readiness.
4. Deep-link `/app/representation/county` while signed out: redirected to login
   with a `from` parameter.

## 5. Troubleshooting

| Symptom | Cause | Fix |
| --- | --- | --- |
| `Connection refused` from emulator | backend bound to loopback only | start with `--host 0.0.0.0` |
| Login fails only on phone | wrong `API_BASE_URL` | use LAN IP or `adb reverse` + localhost |
| `CLEARTEXT communication not permitted` | Android blocks plain HTTP | use the debug manifest/network security config, or HTTPS in production |
| PWA requests 404 | proxy target/prefix mismatch | confirm `VITE_PROXY_TARGET` and that the backend exposes the mount |
| Flutter command not found | SDK shim not on PATH | use the `dart.exe` + `flutter_tools.snapshot` invocation above |
| External login opens nothing | `PWA_BASE_URL` unset/unreachable | set it to the PWA origin reachable from the phone |
| Emulator cannot see host after VPN | VPN routing | disconnect VPN or use `adb reverse` |

## 6. What was actually verified here

- `flutter analyze`: 0 errors, 0 warnings (117 info lints).
- `flutter test`: 16 passed.
- `flutter build web --release`: built.
- `npm test`: 5 passed. `npm run build`: built.
- Backend conformance: 957 routes, 0 contract failures, runtime 22/22 pass.
- No emulator, phone or browser session was driven in this pass, so the manual
  script above is the next step, not completed evidence.
