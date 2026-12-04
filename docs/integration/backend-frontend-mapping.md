# Backend-to-frontend capability mapping

Generated from the live FastAPI route table (957 `/api/v1` routes) and the two
frontend route registries. Per-endpoint detail is in
[`backend-api-inventory.md`](backend-api-inventory.md); registered screens are
in [`screen-inventory.md`](screen-inventory.md).

**Status legend:** `wired` = a real screen calls the contract and the call is
covered by the conformance harness; `screen` = a screen exists but the endpoint
is not yet linked; `pwa` = PWA entry point exists; `gap` = no frontend
implementation; `backend` = no screen required (internal operation).

## Ownership summary

| Area | Routes | Canonical frontend | Current state |
| --- | --- | --- | --- |
| Identity and accounts (`auth`, `me`, `verification`) | 41 | Flutter (student) + PWA (all roles) | Wired for student login/profile; PWA identity pages exist |
| Academic structure (`academic`, `institutions`, `lecturers`, `units`) | 68 | PWA administration; Flutter read-only | Flutter read screens wired; PWA academic admin wired |
| Assessment (`assessments`, `attempts`, `assessment-catalog`) | 32 | PWA only | PWA lifecycle pages exist; Flutter awareness screens are informational |
| Communication (`announcements`, `forums`, `conversations`, `messages`) | 46 | Flutter feed; PWA administration | Flutter wired; PWA announcement/discussion pages exist |
| Groups and clubs (`groups`, `clubs`, `communities`) | 104 | Flutter primary; PWA oversight | Flutter wired; PWA group oversight partial |
| Projects and innovation (`projects`, `challenges`, `incubation`) | 48 | Flutter participation; PWA administration | Flutter wired; PWA project administration exists; innovation administration gap |
| Productivity (`productivity`) | 14 | Flutter | Wired (Smart Study + sessions + catch-up) |
| Mentorship (`mentors`, `mentorships`, `mentorship-*`) | 53 | Flutter participation; PWA management | Flutter student screen wired; PWA mentorship page partial |
| Events (`events`) | 39 | Flutter participation; PWA administration | Flutter wired; PWA events page exists |
| Representation (`elections`, `impeachments`, `unit-representatives`, `meetings`) | 66 | Flutter jurisdictional workspaces; PWA oversight | New Flutter group/school/institution/county workspaces wired; PWA oversight gap |
| Finance (`financial`) | 37 | PWA only | PWA subscription pages exist |
| External engagement (`external*`) | 28 | PWA only | PWA pages partial |
| Platform and operations (`admin`, `analytics`, `audit`, `rollout`, `break-glass`) | 75+ | PWA only | PWA admin pages exist; not re-verified in this pass |
| Search and reports (`search`, `reports`) | 3 | Both | Wired in Flutter; PWA moderation exists |

Counts are route registrations, not unique business capabilities.

## Flutter — student application

The Flutter app is students-only. External accounts are denied a session and
handed to the PWA at login (`is_external` + `pwa_url`).

| Capability | Screens | Contract | Status |
| --- | --- | --- | --- |
| Student home, feed, search | `HomeFeedScreen`, `SearchScreen` | `/search`, `/announcements` | wired |
| Academic information | `AcademicsScreen`, unit/timetable/resource screens | `/academic/*` | wired |
| Groups | `GroupsScreen` … `GroupManagementScreen` | `/groups/*` | wired |
| Communities feed | `GroupDiscussionsScreen`, community home | `/communities/*` | wired |
| Productivity / Smart Study | `SmartStudyScreen`, `CreateStudyPlanScreen`, `StudySessionScreen`, `MissedClassesScreen` | `/productivity/*` | wired |
| Mentorship (student) | `MentorshipScreen` | `/mentorship/access`, `/mentorships`, `/mentorship-goals`, `/mentorship-sessions`, `/mentors` | wired |
| Projects and innovation | `ProjectsScreen` + detail/workspace/innovation actions | `/projects/*`, `/challenges/*` | wired |
| Events | `EventsScreen`, `EventDetailScreen` | `/events/*` | wired |
| Elections and voting | `ElectionsScreen`, `VotingScreen` | `/elections/*` | wired |
| Representation administration — group | `GroupRepresentationScreen`, `GroupRepresentationWorkspace` | `/groups/{id}/meetings`, `/groups/{id}/announcements`, `/groups/{id}/members` | wired (new) |
| Representation administration — school | `SchoolRepresentationScreen` | `/elections?level=school`, `/groups` | wired (new) |
| Representation administration — institution | `InstitutionRepresentationScreen` | `/elections?level=institution`, `/impeachments` | wired (new) |
| Representation administration — county | `CountyRepresentationScreen` | `/elections?level=county`, `/impeachments/{id}/verdict/vote` | wired (new) |
| Representation reports | `RepresentationReportsScreen` | `/reports`, `/reports/mine` | wired (new) |
| Notifications, files, profile, settings | Notification/file/profile screens | `/notifications/*`, `/files/*`, `/auth/me` | wired |
| Formal assessment execution | — | — | intentionally absent (PWA only) |
| Regional and super administration | — | — | intentionally absent (PWA only) |

## PWA — administrative and professional environment

| Capability | Canonical pages | Status |
| --- | --- | --- |
| Identity | `pages/auth/*`, `pages/app/ProfilePage` | exists |
| Academic administration | `pages/admin/AcademicStructure`, `SchoolsCoursesUnits`, `Institutions`, `EnrollmentsMemberships` | exists |
| Assessment lifecycle | `pages/app/AssessmentsPage`, `AssessmentBuilderPage`, `GradingPage`, `ResultsPage` | exists |
| Communication moderation | `pages/admin/Moderation`, `pages/app/NotificationsPage` | exists |
| Groups and projects | `pages/app/ProjectsPage`, `pages/app/TeachingClassesPage` | partial |
| Mentorship administration | `pages/app/MentorshipPage` | partial (student-facing) |
| Finance and subscriptions | `pages/admin/Pricing`, `InstitutionSubscriptions` | exists |
| Platform operations | `pages/admin/*` (Roles, Audit, Rollout, KillSwitches, BreakGlass, …) | exists |
| Regional oversight | `pages/admin/RegionalDashboard`, `RegionalApprovals` | exists |
| External engagement | admin moderation pages | partial |
| Role dashboards | `components/layout/AppLayout` shared shell | **gap** — no `roles/` dashboards |
| Module directories | `pages/app`, `pages/admin` | **gap** — no `modules/` split |

## Boundaries enforced by this mapping

- County, institution, school and group administration in Flutter is student
  representation only; it does not create academic structures.
- Regional and super administration exist only in the PWA.
- External users never receive a Flutter session.
- A screen may serve several roles; access is decided by backend permission,
  not by the folder it lives in.
