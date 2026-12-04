# Smart Comrade Student App

Native Flutter frontend for the student-facing Smart Comrade experience. The
PWA, administration, lecturer and assessor workspaces are separate products.

## Run locally

```powershell
cd frontend/flutter
flutter pub get
flutter run --dart-define=API_BASE_URL=http://10.0.2.2:8000/api/v1
```

Use your backend's reachable `/api/v1` URL for the target device. Android
emulators can use `10.0.2.2` to reach the host machine; a physical phone needs
the host's LAN address. The URL can also be set in the build environment.

Quality commands:

```powershell
dart format lib test
flutter analyze
flutter test
```

## Architecture

- `lib/app.dart` composes the app and Riverpod scope.
- `lib/core/` owns app configuration, theme tokens, GoRouter configuration,
  Dio, secure token storage, local SQLite snapshots, branding and shared UI.
- `lib/features/<module>/` owns the module's screen register and feature
  destinations. Shared destination metadata and the feature repository
  interface live in `features/shared/`.
- `lib/screens/` contains the previously implemented, backend-connected
  screens. These are retained as live routes while modules are migrated into
  their feature folders.
- `lib/state/` contains authentication state and Riverpod providers. Existing
  Provider consumers share the Riverpod-owned auth instance through a small
  compatibility bridge; new shared and feature state uses Riverpod.
- `assets/images/README.md` records the approved artwork that still needs to be
  supplied.

The app uses Dio, GoRouter, Riverpod, `flutter_secure_storage`, and SQLite via
sqflite for mobile offline snapshots. Offline snapshots must contain only data
approved for local caching; never store credentials or treat cached data as
authoritative permissions, verification, elections, subscriptions or payment
status.

## Navigation and feature states

The authenticated shell has five destinations: Home, Academic, Groups,
Community and More. GoRouter protects `/app` routes using authentication and
backend account status. Institutional verification is kept distinct from
authentication; individual backend operations still enforce eligibility.

Existing screens keep their current API behavior. Additional registered
destinations show an explicit foundation state with their required data
contract. They do not show fabricated student records. See
[`../../docs/SCREEN_REGISTER.md`](../../docs/SCREEN_REGISTER.md) and
[`../../docs/MOBILE_APP_BACKEND_CONTRACTS.md`](../../docs/MOBILE_APP_BACKEND_CONTRACTS.md).

Formal examination workspaces, exam execution and formal submissions remain in
the PWA. Native assessment screens are for awareness, instructions, status and
released results only.

## Branding and assets

The login header selects an institution logo only from an account's
backend-supplied approved institution profile. It matches the entered account
email to the last refreshed profile on the device; a missing profile, missing
logo or logo load failure uses the N.O.U. Digital Systems identity. Verification
pending is displayed separately. No official logo artwork was present in the
repository, so the UI uses a clearly nonofficial text mark until approved assets
are supplied.

## Development conventions

- Keep feature rules and access decisions on the backend.
- Add a feature destination to its owning module definition and catalog.
- Use the shared Dio repository abstraction for new backend-connected modules;
  document endpoint contracts before wiring unsupported operations.
- Use theme tokens from `core/theme.dart` and shared components from
  `widgets/ui.dart`.
- Keep mock repositories isolated from production repositories and label mock
  content in the UI.
