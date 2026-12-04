# Flutter working areas

The Flutter application is the students-only operational app. Root:
`frontend/flutter/lib/` (the repository's authoritative Flutter project; the
mandate's `frontend/mobile/` path does not exist here, and renaming the project
root would break the Android/iOS build configuration).

## Navigation

Five primary destinations: Home, Academic, Groups, Community, More. The
representation hub and Smart Study/Mentorship are reached from More services and
from the academic/governance entry rows, not by adding a sixth tab.

## Canonical locations

| Working area | Location | State |
| --- | --- | --- |
| Home and feed | `screens/home.dart` | implemented |
| Academic information | `screens/academics.dart` | implemented |
| Groups and communities | `screens/groups.dart` | implemented |
| Community home | `features/community/presentation/screens/community_home_screen.dart` | implemented |
| Productivity / Smart Study | `screens/study.dart` | implemented (module 10) |
| Mentorship | `screens/mentorship.dart` | implemented (module 15) |
| Projects and innovation | `screens/projects.dart` | implemented |
| Elections and voting | `screens/governance.dart` | implemented |
| Representation — group | `features/representation/presentation/screens/group/` | implemented |
| Representation — school | `features/representation/presentation/screens/school/` | implemented |
| Representation — institution | `features/representation/presentation/screens/institution/` | implemented |
| Representation — county | `features/representation/presentation/screens/county/` | implemented |
| Representation — shared | `features/representation/presentation/screens/shared/` | implemented |
| Messaging | `screens/messages.dart` | implemented |
| Profile, settings, account | `screens/profile.dart` | implemented |
| Feature catalogue | `features/feature_catalog.dart` | declaration only — not screens |

## Student representation boundaries

- Group: meetings, announcements, members, group elections, reports.
- School: school-level elections, group directory, reports, leadership.
- Institution: institution elections, impeachment records/dialogue, school
  reports, leadership.
- County: county elections, county impeachment voting and records,
  participating institutions, county reports, leadership.

These screens never create academic structures, never perform formal assessment
work and never administer the platform. The backend authorizes every call.

## Access model

`RouteAccessPolicy` protects everything under `/app`, redirects unauthenticated
users to login and blocked users to account readiness. Representation actions
are additionally authorized server-side; the UI hides controls that would fail
for the current jurisdiction but does not treat hiding as security.

## External accounts

`AuthProvider.login` detects `is_external`, clears any session and returns the
response without a user. The login screen opens `pwa_url` in the external
browser, falling back to `http://localhost:5173/login` when the backend does not
supply one. No external user can enter the student shell.
