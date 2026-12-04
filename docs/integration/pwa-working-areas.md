# PWA working areas

Root: `frontend/pwa/src/`. The PWA is the administrative and professional web
application for every authorized role, including students, lecturers,
administrators, regional and super administrators, mentors and supported
external partners.

## Current organization

| Folder | Contents |
| --- | --- |
| `pages/auth/` | Login, registration, verification, password recovery |
| `pages/app/` | Student/lecturer workflows — assessments, grading, results, events, projects, mentorship, productivity, catalog, notifications |
| `pages/admin/` | Academic structure, institutions, enrolments, roles, audit, rollout, kill switches, break glass, regional oversight, pricing/subscriptions, moderation |
| `components/layout/` | `MainLayout`, `AppLayout`, `AdminLayout` |
| `components/auth/` | `RequireAuth` route guard |
| `services/` | `api.js`, `adminService.js`, `appService.js`, `cache.js` |
| `context/` | `AuthContext`, `StepUpContext` |

## Target organization (not yet implemented)

The mandated structure separates `roles/` (dashboards, navigation, route files,
workspaces) from `modules/` (canonical business screens). That split is
documented here as the target and recorded as a gap in
[`remaining-gaps.md`](remaining-gaps.md). No module screen has been duplicated
to fake the structure; the existing `pages/` files remain the single source.

## PWA-only responsibilities

- Formal assessment execution, examination/assignment/practical workspaces,
  marking, moderation, results release and appeals.
- Academic and institutional administration.
- Regional administration and super administration.
- Platform security, audit, rollout, break-glass and background operations.
- Finance, subscriptions and payment verification.
- External engagement and moderation.

## Role entry points required by the mandate

Student, Lecturer, School Administrator, Institution Administrator, County
Administrator, Regional Administrator, Super Administrator, Mentor and External
Partner dashboards under `src/roles/<role>/dashboard/`. These are **not built**;
the current application uses one shell with role-aware navigation from
`AuthContext`. Recorded as a blocking gap for the final completion claim.

## Design rules

- No grid-of-cards dashboards and no boxed tiles; use open layouts, typographic
  hierarchy, vertical lists and tables.
- Only human-readable labels: never render model names, enum values or raw
  identifiers.
- Payment success is shown only from verified backend/provider status.
- Audit screens must read authoritative audit records.

See [`../design/design-system.md`](../design/design-system.md).
