# Smart Comrade PWA - Git Source-of-Truth Report

**Date:** 24 November 2026  
**Scope:** read-only Git and frontend comparison. This task created this report only. It did not change application files, index contents, branches, commits, stashes or database files.

## 1. Recommendation

**Recommended canonical source path: `frontend/pwa/`.** This is a recommendation, not an applied Git migration.

The current `frontend/pwa/` tree is the most complete inspected React implementation. It contains the public site, shared authentication, authenticated student/lecturer/external routes, assessment execution and evaluation pages, and administration routes in the same React router. It retains every relative file path from the PWA committed at `HEAD`, and contains all 86 relative file paths from the later local agent checkpoint, plus five files. Package dependency declarations and lockfile resolved versions match that checkpoint; the current package adds a test script and the current tree built and passed five cache tests during the Phase 1 audit.

There is strong content-similarity evidence that the current tree is a relocated/continued version of the old PWA: at `HEAD`, 47 tracked files under `smart-comrade-pwa/` have the same relative paths in `frontend/pwa/`; 11 are byte-identical and 36 are modified. Compared with the later agent checkpoint at `c8c0cfb`, all 86 checkpoint paths exist in the current tree; 23 are byte-identical and 63 have changed content. This establishes path/content overlap, but not who moved/copied the tree or when. `frontend/pwa/` itself has no commit history.

Do **not** delete or overwrite either tree now. Preserve the deleted-but-committed `smart-comrade-pwa/` history, untracked `frontend/pwa/`, existing index/worktree changes and existing stash until the owner approves a narrowly scoped migration. The evidence supports recommending `frontend/pwa/`, but the repository is **not ready for implementation or a PWA commit** until the broad staged/unstaged/untracked state is reviewed and backed up.

## 2. Git state snapshot

- Current branch: `main`.
- `HEAD`: `4d36e86415f6093cf7fe148c47a20e4c2b26ecbf` (`First Commit`, 21 November 2026).
- Local `main` tracks `origin/main`; both point to the same `HEAD` commit.
- The only remote branch visible in `git branch --all` is `origin/main`. The configured remote is `origin` (GitHub).
- Local refs also include two `refs/agents/.../checkpoints/turn/*` refs, several `refs/codex/turn-diffs/*` refs, and `refs/stash`. These are not remote branches. They were inspected as provenance only and left untouched.
- One existing stash is present: `stash@{0}` with subject `backup: local changes before revert to origin`. It was not applied, dropped or rewritten.
- `git status --short --untracked-files=all` reports 35 staged rename records, 87 unstaged changes (61 deletions and 26 modifications in the diff), and 263 untracked files. Seven staged backend renames also have unstaged edits (`RM`). Default short status compresses untracked directories; Appendix B expands them.
- No secret values or environment-file contents were read into this report. `frontend/pwa/.env` is ignored by Git; only its filename was observed during comparison.

### Staged changes

`git diff --cached --name-status` reports 35 `R100` renames, principally moving backend API files from `backend/app/api/` into `backend/app/api/v1/<module>/`. The routes span identity/auth, academics, assessment, communication, events, finance, groups, mentorship, projects and representation. Seven destinations also have unstaged edits (`RM` in status).

### Unstaged changes

`git diff --name-status` reports 61 deletions and 26 modifications. These include backend/API/schema/service edits, deleted root documents/assets and deletions of the tracked `smart-comrade-pwa/` files. Those PWA deletions are **unstaged**; the files remain recoverable from Git history.

### Untracked work

There are 263 untracked files (33 collapsed entries in default short status). They include `frontend/` (Flutter and PWA), new backend modules/APIs/migrations, `.github/`, operational documents and reports under `docs/`. Appendix B enumerates the expanded list. These files were not staged.

Appendix A contains the complete short-status output observed for this report. Appendix B expands untracked directories to file paths. The report itself is within the already-untracked `docs/` directory and appears in Appendix B.

## 3. Frontend history and provenance

### Committed path on the current branch

At `HEAD`, the tracked frontend is `smart-comrade-pwa/` with 47 files. PWA path history:

| Commit | Reachability | PWA effect |
|---|---|---|
| `4d36e86415f6093cf7fe148c47a20e4c2b26ecbf` | `main`, `origin/main` | Introduces the 47-file public/auth/admin React/Vite frontend under `smart-comrade-pwa/`. |
| `590f8df8340ecb0d021645c9ccbafbd964ea5976` | Local agent checkpoint ref; ancestor of next checkpoint, not on `main` | Contains an 86-file expanded PWA under the old path, including authenticated app pages and more administration workflows. |
| `c8c0cfbbfaa1206622daea9c8193693634990134` | Local agent checkpoint ref; not on `main` | Modifies `AdminLayout.jsx`, `AppLayout.jsx`, `Users.jsx` and `adminService.js` under the old path. |

`c471d28` is the checkpoint's turn-start commit between `590f8df` and `c8c0cfb`; it has no additional `smart-comrade-pwa/` path-history entry in the filtered log. These agent commits are not on `main` and are not remote branches. Keep their refs intact while reconciling the worktree.

### Current path

`frontend/pwa/` is untracked and has no commits in its path history (`git log --all -- frontend/pwa/` is empty). It currently has 91 files excluding installed `node_modules` and generated `dist` directories. Its relationship to the checkpoints is based on path/hash comparison, not a recorded rename commit.

The `c8c0cfb` checkpoint has 86 files under `smart-comrade-pwa/`. The current tree contains all 86 relative paths, no checkpoint-only paths, and five current-only paths:

```text
.env (ignored; contents not inspected)
src/pages/admin/InstitutionSubscriptions.jsx
src/pages/app/TeachingClassesPage.jsx
src/services/cache.js
src/services/cache.test.mjs
```

Preserve `.env` privately; do not stage it or copy its values into documentation.

## 4. Detailed comparison

### File/hash comparison

| Comparison base | Base files | Matching relative paths | Byte-identical | Same-path content changed | Base-only paths | Current-only paths |
|---|---:|---:|---:|---:|---:|---:|
| `HEAD:smart-comrade-pwa/` | 47 | 47 | 11 | 36 | 0 | 44 |
| `c8c0cfb:smart-comrade-pwa/` | 86 | 86 | 23 | 63 | 0 | 5 |

The 44 relative paths absent from the `HEAD` tree but present in the current tree are listed below. Paths are relative to `frontend/pwa/`:

```text
.env
src/components/admin/AdminUI.jsx
src/components/app/AppUI.jsx
src/components/app/AssessmentList.jsx
src/components/auth/RequireAuth.jsx
src/components/layout/AppLayout.jsx
src/components/layout/ThemeToggle.jsx
src/context/StepUpContext.jsx
src/pages/admin/AcademicStructure.jsx
src/pages/admin/AcademicYearsSemesters.jsx
src/pages/admin/BreakGlass.jsx
src/pages/admin/EnrollmentsMemberships.jsx
src/pages/admin/InstitutionSubscriptions.jsx
src/pages/admin/InstitutionTransitions.jsx
src/pages/admin/Institutions.jsx
src/pages/admin/RegionalApprovals.jsx
src/pages/admin/RegionalDashboard.jsx
src/pages/admin/SchoolsCoursesUnits.jsx
src/pages/admin/UnitProposalQueue.jsx
src/pages/app/AppHome.jsx
src/pages/app/AssessmentBuilderPage.jsx
src/pages/app/AssessmentTakePage.jsx
src/pages/app/AssessmentsPage.jsx
src/pages/app/AssignmentsPage.jsx
src/pages/app/CatalogPage.jsx
src/pages/app/EventsPage.jsx
src/pages/app/GradingPage.jsx
src/pages/app/ManageAssessmentsPage.jsx
src/pages/app/MentorshipPage.jsx
src/pages/app/NotificationsPage.jsx
src/pages/app/OpportunitiesPage.jsx
src/pages/app/ProductivityPage.jsx
src/pages/app/ProfilePage.jsx
src/pages/app/ProjectsPage.jsx
src/pages/app/ResultsPage.jsx
src/pages/app/TeachingClassesPage.jsx
src/pages/auth/ForgotPasswordPage.jsx
src/pages/auth/RegisterPage.jsx
src/pages/auth/ResetPasswordPage.jsx
src/pages/auth/VerifyEmailPage.jsx
src/services/appService.js
src/services/cache.js
src/services/cache.test.mjs
src/utils/format.js
```

There are no old-only paths versus either comparison base. That is a pathname result, not proof that every behavior in the 36/63 modified files is unchanged. Review the content diffs before accepting the migration.

### Dependencies and build configuration

- Both package manifests have identical dependency and dev-dependency declarations: React 19, React Router 7, Vite 8, Axios, Tailwind 4, forms, charts, icons, toast and Turnstile. No dependency was added between the checkpoint and current tree.
- The current `package.json` adds `test: node --test src/services/*.test.mjs`; the checkpoint has no test script. The current tree contains `src/services/cache.test.mjs`.
- Both lockfiles have 201 package entries with identical resolved package versions. This report does not edit package files.
- Current Vite config proxies `/api/v1` to `VITE_PROXY_TARGET`; the Axios client uses an `/api/v1` base and requires HTTPS for a configured production API URL.
- Phase 1 ran `npm.cmd test` successfully (5/5), `npm.cmd run lint` successfully with 45 warnings, and a production Vite build successfully. The build emitted a 1,258.46 kB JS chunk (331.03 kB gzip) warning. These results do not establish backend/runtime correctness.

### Authentication and API integration

- Current `AuthContext` stores the access token in `sessionStorage`, validates `/auth/me` and `/auth/me/roles` at startup, and uses backend roles/permissions in the user snapshot. It adds client idle expiry and logout/session cleanup. The older `HEAD` version stored token and user data in `localStorage` and trusted the saved snapshot at startup.
- Current Axios adds a timeout, `/api/v1` base, production HTTPS check, bearer handling, 401 cleanup and a per-user short-lived GET cache. The local checkpoint already contains much of this later auth/API evolution; the current tree is a modified continuation rather than a new dependency fork.
- Current React service wrappers cover auth, assessments, attempts/submissions, results/grading, notifications, events, projects, mentorship, productivity, academic administration and platform administration. Runtime calls were not verified in this Git task.

### Routing, user environments and administration

- Current `App.jsx` adds registration/verification/reset routes and authenticated `/app/*` routes for student, lecturer, external, admin and super-admin user types. `RequireAuth` uses backend user/role data for client navigation.
- Formal assessment authoring, attempt execution, assignments, grading, appeals and results pages exist under `/app`; the inspected Flutter screens show assessment summaries/status rather than attempt execution. Keep assessment execution/evaluation in the PWA/backend.
- Administration remains in the same React router at `/admin/*`. Current screens include platform and regional admin, institution/academic structure, enrollments, subscriptions, moderation, audit, break-glass, system configuration and operations. `AdminLayout` checks administrator roles and scopes regional navigation.
- The current route tree best preserves one PWA, shared authentication, student/lecturer/external environments, assessment workflows and integrated administration. Existing admin files remain at shared paths; current additions extend them rather than making another app.

### Themes, styling and functionality changes

- Current styling adds Tailwind v4 CSS variables, shared app/admin UI components and a local theme toggle. It still uses light teal/white and dark teal rather than the confirmed black/gold default and teal/white alternative. This is a later requirement gap, not a reason to prefer the older tree.
- The older `HEAD` tree has less authenticated-app structure and less theme/state infrastructure. No old-only file paths were found, but content changes in the matching admin/auth/layout/CSS files may change behavior; diff review is still needed.
- At file-path level, no functionality file is deleted from the current tree. The PWA working-tree deletions are recoverable from Git history and represented by matching paths in `frontend/pwa/`. Do not infer behavioral equivalence solely from matching names.

### Modified files at common relative paths

Compared with the 47-file `HEAD` PWA, these 36 common paths differ by SHA-256:

```text
README.md
index.html
package.json
src/App.jsx
src/components/auth/TurnstileWidget.jsx
src/components/landing/Features.jsx
src/components/landing/Hero.jsx
src/components/layout/AdminLayout.jsx
src/components/layout/MainLayout.jsx
src/components/layout/Navbar.jsx
src/context/AuthContext.jsx
src/index.css
src/pages/LandingPage.jsx
src/pages/PrivacyPage.jsx
src/pages/PublicProjectsPage.jsx
src/pages/ResourcesPage.jsx
src/pages/TermsPage.jsx
src/pages/admin/Analytics.jsx
src/pages/admin/Audit.jsx
src/pages/admin/Dashboard.jsx
src/pages/admin/Encryption.jsx
src/pages/admin/Environments.jsx
src/pages/admin/Idempotency.jsx
src/pages/admin/Incidents.jsx
src/pages/admin/KillSwitches.jsx
src/pages/admin/Moderation.jsx
src/pages/admin/Pricing.jsx
src/pages/admin/Reports.jsx
src/pages/admin/Roles.jsx
src/pages/admin/Rollout.jsx
src/pages/admin/SystemConfig.jsx
src/pages/admin/Users.jsx
src/pages/auth/LoginPage.jsx
src/services/adminService.js
src/services/api.js
vite.config.js
```

The old comparison has no unique paths. This file comparison covers the tracked source tree at `HEAD`; later checkpoint-only additions are accounted for separately above.

## 5. Work that must be preserved

1. Entire current `frontend/pwa/`, including untracked files and ignored local `.env` (keep values private and untracked).
2. History under `smart-comrade-pwa/` on `main`, plus local checkpoint refs `590f8df` and `c8c0cfb` until migration review.
3. Staged backend API moves and all unstaged backend modifications/deletions. They are outside the PWA path and must not enter a PWA commit.
4. All untracked backend, Flutter, documentation, report and workflow work.
5. Existing `stash@{0}` and `refs/agents/*` / `refs/codex/*` refs. Do not drop/prune them as cleanup.

## 6. Canonical choice and unresolved questions

### Recommendation

Adopt `frontend/pwa/` as the canonical source path after owner review. It matches repository organization beside `frontend/flutter/`, contains all previous/checkpoint paths, and adds app/teaching/subscription/cache/test work. It contains the unified role-aware app and integrated administration. Keep one PWA; do not create an Admin PWA.

### Unresolved before migration

- Who moved/copied the current PWA to `frontend/pwa/`, and whether all 36 current-vs-`HEAD` / 63 current-vs-checkpoint content changes are intended.
- Whether local ignored `.env` values are needed by the operator. Contents were not inspected; keep them out of Git and reports.
- Whether the staged backend API reorganization and unstaged backend changes should be coordinated with the PWA branch/PR. This report does not decide that.
- Whether the old PWA path should remain an archival copy. Recommendation: do not retain two active source trees after migration; preserve history through Git and similarity, not a duplicate deployed app.
- FastAPI/PostgreSQL runtime compatibility remains a separate blocker from choosing a frontend source path.

## 7. Proposed safe migration/restoration procedure (not executed)

1. Review and back up the current index, worktree and all untracked work. Do not assume the existing stash fully backs up today's state.
2. Review all 36 `HEAD` path diffs and 63 checkpoint path diffs, especially `src/App.jsx`, `AuthContext.jsx`, `api.js`, admin pages and CSS. Confirm `.env` remains ignored.
3. After owner approval, create a focused branch from current `HEAD`; do not reset, clean or check out over the working files.
4. Stage only `smart-comrade-pwa/` and `frontend/pwa/`; inspect the staged rename/add/delete summary and check it. Do not use root-wide `git add .` or `git add -A`.
5. Commit only those PWA paths, leaving staged backend reorganization and all other work out of the PWA commit. Git infers renames by content similarity; it does not store rename metadata.
6. Keep the old path's prior commits and local checkpoint refs. No historical commit needs rewriting.

### Exact commands for the approved future operation

Provided for review only; **not run**:

```powershell
# First create an external backup of the current index/worktree and all untracked work.
# After review and owner approval:
git switch -c pwa/canonical-frontend
git add -A -- smart-comrade-pwa frontend/pwa
git diff --cached --summary -- smart-comrade-pwa frontend/pwa
git diff --cached --check -- smart-comrade-pwa frontend/pwa
git status --short

# Commit only the PWA paths; other staged backend changes remain outside this commit.
git commit --only -m "Consolidate Smart Comrade PWA under frontend/pwa" -- smart-comrade-pwa frontend/pwa
```

The scoped `git add -A` stages deletion of the old tracked path plus addition/modification of the current path; it does not overwrite current files. Review the summary before committing. The ignored `.env` should remain ignored. `git commit --only` is path-limited so staged backend/API moves do not enter this PWA commit. These commands must wait for source review and approval.

## 8. Final readiness

- **Canonical directory recommendation:** `frontend/pwa/`, after review and explicit migration approval.
- **Why:** it is the most complete current React client, retains every prior relative path and extends the unified application with authenticated environments, formal assessment workflows, expanded integrated admin, cache and a test.
- **Preserve:** current PWA files and ignored `.env`, old history/checkpoint refs, staged/unstaged backend changes, all untracked work and the stash.
- **Do not delete:** do not run `git clean`, reset, prune refs, remove old PWA history or overwrite either tree during this inspection. Stage the existing old-path deletion only as part of an approved reviewed relocation.
- **Git operations required:** focused branch, scoped path staging, staged summary/check, then a path-limited PWA commit. No history rewrite, separate admin app, root-wide staging or cleanup.
- **Ready for implementation?** **No.** First back up/review the mixed index/worktree, review content differences, and approve/record the PWA path migration. The PWA build passed, but backend runtime verification remains separate.

## Appendix A - complete `git status --short`

The complete short-status snapshot follows. Untracked directories use Git's default collapsed form. Appendix B expands these to individual file paths.

```text
 M .gitignore
 D "ChatGPT Image Sep 30, 2026, 12_17_23 PM.png"
 D PWA_External_Engagement.txt
 M README.md
 D administration.txt
 D backend/_routes.json
 D backend/app/api/admin_platform.py
RM backend/app/api/academic.py -> backend/app/api/v1/academic/academic.py
R  backend/app/api/combination.py -> backend/app/api/v1/academic/combination.py
R  backend/app/api/lecturer.py -> backend/app/api/v1/academic/lecturer.py
R  backend/app/api/registration_verification.py -> backend/app/api/v1/academic/registration_verification.py
R  backend/app/api/unit_offering.py -> backend/app/api/v1/academic/unit_offering.py
RM backend/app/api/unit_proposal.py -> backend/app/api/v1/academic/unit_proposal.py
RM backend/app/api/upload.py -> backend/app/api/v1/academic/upload.py
R  backend/app/api/assessment.py -> backend/app/api/v1/assessment/assessment.py
R  backend/app/api/announcements.py -> backend/app/api/v1/communication/announcements.py
R  backend/app/api/files.py -> backend/app/api/v1/communication/files.py
R  backend/app/api/forums.py -> backend/app/api/v1/communication/forums.py
R  backend/app/api/messages.py -> backend/app/api/v1/communication/messages.py
R  backend/app/api/notifications.py -> backend/app/api/v1/communication/notifications.py
R  backend/app/api/event.py -> backend/app/api/v1/events/event.py
R  backend/app/api/event_class.py -> backend/app/api/v1/events/event_class.py
R  backend/app/api/event_governance.py -> backend/app/api/v1/events/event_governance.py
R  backend/app/api/pwa_external.py -> backend/app/api/v1/external/pwa_external.py
RM backend/app/api/financial.py -> backend/app/api/v1/finance/financial.py
R  backend/app/api/webhooks.py -> backend/app/api/v1/finance/webhooks.py
RM backend/app/api/activity_club.py -> backend/app/api/v1/groups/activity_club.py
R  backend/app/api/cascade.py -> backend/app/api/v1/groups/cascade.py
R  backend/app/api/community.py -> backend/app/api/v1/groups/community.py
R  backend/app/api/election.py -> backend/app/api/v1/groups/election.py
R  backend/app/api/group.py -> backend/app/api/v1/groups/group.py
R  backend/app/api/group_transfer.py -> backend/app/api/v1/groups/group_transfer.py
R  backend/app/api/impeachment.py -> backend/app/api/v1/groups/impeachment.py
R  backend/app/api/solo_learner.py -> backend/app/api/v1/groups/solo_learner.py
R  backend/app/api/admin.py -> backend/app/api/v1/identity/admin.py
RM backend/app/api/admin_roles.py -> backend/app/api/v1/identity/admin_roles.py
RM backend/app/api/auth.py -> backend/app/api/v1/identity/auth.py
R  backend/app/api/break_glass.py -> backend/app/api/v1/identity/break_glass.py
R  backend/app/api/mentorship.py -> backend/app/api/v1/mentorship/mentorship.py
R  backend/app/api/productivity.py -> backend/app/api/v1/productivity/productivity.py
R  backend/app/api/project.py -> backend/app/api/v1/projects/project.py
R  backend/app/api/unit_representation.py -> backend/app/api/v1/representation/unit_representation.py
 M backend/app/core/config.py
 M backend/app/main.py
 M backend/app/models/__init__.py
 M backend/app/models/academic.py
 M backend/app/schemas/academic.py
 M backend/app/schemas/auth_extra.py
 M backend/app/schemas/user.py
 M backend/app/scripts/seed.py
 M backend/app/scripts/seed_external_roles.py
 M backend/app/services/academic_service.py
 M backend/app/services/auth_service.py
 M backend/app/services/platform_reporting_service.py
 M backend/app/services/rollout_service.py
 M backend/app/services/session_service.py
 M backend/app/services/subscription_gate_service.py
 M backend/app/services/verification_service.py
 D backend/dump_files.py
 D backend/page10.png
 M backend/scripts/run_maintenance_jobs.py
 D events.txt
 D events_code.txt
 D freebuff.txt
 D mentor.txt
 D productivity.txt
 D projects_.txt
 D smart
 D smart-comrade-pwa/.gitignore
 D smart-comrade-pwa/.oxlintrc.json
 D smart-comrade-pwa/README.md
 D smart-comrade-pwa/index.html
 D smart-comrade-pwa/package-lock.json
 D smart-comrade-pwa/package.json
 D smart-comrade-pwa/public/favicon.svg
 D smart-comrade-pwa/public/icons.svg
 D smart-comrade-pwa/src/App.jsx
 D smart-comrade-pwa/src/assets/hero.png
 D smart-comrade-pwa/src/assets/images/jooust1.jpeg
 D smart-comrade-pwa/src/assets/images/student-studying.jpeg
 D smart-comrade-pwa/src/assets/react.svg
 D smart-comrade-pwa/src/assets/vite.svg
 D smart-comrade-pwa/src/components/auth/TurnstileWidget.jsx
 D smart-comrade-pwa/src/components/landing/Features.jsx
 D smart-comrade-pwa/src/components/landing/Hero.jsx
 D smart-comrade-pwa/src/components/layout/AdminLayout.jsx
 D smart-comrade-pwa/src/components/layout/MainLayout.jsx
 D smart-comrade-pwa/src/components/layout/Navbar.jsx
 D smart-comrade-pwa/src/context/AuthContext.jsx
 D smart-comrade-pwa/src/index.css
 D smart-comrade-pwa/src/main.jsx
 D smart-comrade-pwa/src/pages/LandingPage.jsx
 D smart-comrade-pwa/src/pages/PrivacyPage.jsx
 D smart-comrade-pwa/src/pages/PublicProjectsPage.jsx
 D smart-comrade-pwa/src/pages/ResourcesPage.jsx
 D smart-comrade-pwa/src/pages/TermsPage.jsx
 D smart-comrade-pwa/src/pages/admin/Analytics.jsx
 D smart-comrade-pwa/src/pages/admin/Audit.jsx
 D smart-comrade-pwa/src/pages/admin/Dashboard.jsx
 D smart-comrade-pwa/src/pages/admin/Encryption.jsx
 D smart-comrade-pwa/src/pages/admin/Environments.jsx
 D smart-comrade-pwa/src/pages/admin/Idempotency.jsx
 D smart-comrade-pwa/src/pages/admin/Incidents.jsx
 D smart-comrade-pwa/src/pages/admin/KillSwitches.jsx
 D smart-comrade-pwa/src/pages/admin/Moderation.jsx
 D smart-comrade-pwa/src/pages/admin/Pricing.jsx
 D smart-comrade-pwa/src/pages/admin/Reports.jsx
 D smart-comrade-pwa/src/pages/admin/Roles.jsx
 D smart-comrade-pwa/src/pages/admin/Rollout.jsx
 D smart-comrade-pwa/src/pages/admin/SystemConfig.jsx
 D smart-comrade-pwa/src/pages/admin/Users.jsx
 D smart-comrade-pwa/src/pages/auth/LoginPage.jsx
 D smart-comrade-pwa/src/services/adminService.js
 D smart-comrade-pwa/src/services/api.js
 D smart-comrade-pwa/vite.config.js
?? .github/
?? ADMIN_OPERATIONS.md
?? backend/alembic/versions/c9d0e1f2a3b4_institution_subscriptions.py
?? backend/alembic/versions/content_reports_001_content_reports.py
?? backend/alembic/versions/institution_study_levels.py
?? backend/app/api/v1/__init__.py
?? backend/app/api/v1/academic/__init__.py
?? backend/app/api/v1/academic/institution_subscription.py
?? backend/app/api/v1/assessment/__init__.py
?? backend/app/api/v1/communication/__init__.py
?? backend/app/api/v1/events/__init__.py
?? backend/app/api/v1/external/__init__.py
?? backend/app/api/v1/finance/__init__.py
?? backend/app/api/v1/groups/__init__.py
?? backend/app/api/v1/identity/__init__.py
?? backend/app/api/v1/mentorship/__init__.py
?? backend/app/api/v1/modules.py
?? backend/app/api/v1/platform/
?? backend/app/api/v1/productivity/__init__.py
?? backend/app/api/v1/projects/__init__.py
?? backend/app/api/v1/representation/__init__.py
?? backend/app/models/content_report.py
?? backend/app/models/institution_subscription.py
?? backend/app/modules/
?? backend/app/schemas/institution_subscription.py
?? backend/app/services/institution_subscription_service.py
?? backend/scripts/conformance_test.py
?? backend/scripts/generate_system_report.py
?? backend/scripts/security_probe.py
?? backend/scripts/seed_student_fixture.py
?? continue.md
?? docs/
?? frontend/
```

## Appendix B - untracked files (`git ls-files --others --exclude-standard`)

```text
.github/workflows/verify.yml
ADMIN_OPERATIONS.md
backend/alembic/versions/c9d0e1f2a3b4_institution_subscriptions.py
backend/alembic/versions/content_reports_001_content_reports.py
backend/alembic/versions/institution_study_levels.py
backend/app/api/v1/__init__.py
backend/app/api/v1/academic/__init__.py
backend/app/api/v1/academic/institution_subscription.py
backend/app/api/v1/assessment/__init__.py
backend/app/api/v1/communication/__init__.py
backend/app/api/v1/events/__init__.py
backend/app/api/v1/external/__init__.py
backend/app/api/v1/finance/__init__.py
backend/app/api/v1/groups/__init__.py
backend/app/api/v1/identity/__init__.py
backend/app/api/v1/mentorship/__init__.py
backend/app/api/v1/modules.py
backend/app/api/v1/platform/__init__.py
backend/app/api/v1/platform/admin_platform.py
backend/app/api/v1/platform/discovery.py
backend/app/api/v1/productivity/__init__.py
backend/app/api/v1/projects/__init__.py
backend/app/api/v1/representation/__init__.py
backend/app/models/content_report.py
backend/app/models/institution_subscription.py
backend/app/modules/__init__.py
backend/app/modules/academic.py
backend/app/modules/assessment.py
backend/app/modules/communication.py
backend/app/modules/events.py
backend/app/modules/external.py
backend/app/modules/finance.py
backend/app/modules/groups.py
backend/app/modules/identity.py
backend/app/modules/mentorship.py
backend/app/modules/platform.py
backend/app/modules/productivity.py
backend/app/modules/projects.py
backend/app/modules/representation.py
backend/app/schemas/institution_subscription.py
backend/app/services/institution_subscription_service.py
backend/scripts/conformance_test.py
backend/scripts/generate_system_report.py
backend/scripts/security_probe.py
backend/scripts/seed_student_fixture.py
continue.md
docs/CONFORMANCE_REPORT.md
docs/CONFORMANCE_TESTING.md
docs/DEVELOPMENT_REPORT.md
docs/IMPLEMENTATION_AUDIT.md
docs/MOBILE_APP_BACKEND_CONTRACTS.md
docs/PWA_ARCHITECTURE_RECOMMENDATION.md
docs/PWA_BACKEND_API_INVENTORY.md
docs/PWA_CODEBASE_AUDIT.md
docs/PWA_FEATURE_IMPLEMENTATION_MATRIX.md
docs/PWA_GIT_SOURCE_OF_TRUTH_REPORT.md
docs/PWA_SECURITY_AUDIT.md
docs/SCREEN_REGISTER.md
docs/SECURITY_PROBE.md
docs/SECURITY_REVIEW.md
docs/SmartComrade_System_Architecture.drawio
docs/Smart_Comrade_ERD.drawio
docs/Smart_Comrade_ERD_FIXED.drawio
docs/Smart_Comrade_ERD_REBUILT.drawio
docs/assets/ChatGPT Image Sep 30, 2026, 12_17_23 PM.png
docs/conformance/requirements.json
docs/conformance/results.json
docs/flutter-implementation-audit-spec.md
docs/smart-comrade-admin.html
docs/specs/Full_Implementation.txt
docs/specs/PWA_External_Engagement.txt
docs/specs/administration.txt
docs/specs/events.txt
docs/specs/frontend-flutter.txt
docs/specs/mentor.txt
docs/specs/productivity.txt
docs/specs/projects_.txt
frontend/flutter/.gitignore
frontend/flutter/.metadata
frontend/flutter/README.md
frontend/flutter/analysis_options.yaml
frontend/flutter/android/.gitignore
frontend/flutter/android/app/build.gradle.kts
frontend/flutter/android/app/src/debug/AndroidManifest.xml
frontend/flutter/android/app/src/main/AndroidManifest.xml
frontend/flutter/android/app/src/main/kotlin/ke/ac/jooust/smart_comrade/MainActivity.kt
frontend/flutter/android/app/src/main/res/drawable-v21/launch_background.xml
frontend/flutter/android/app/src/main/res/drawable/launch_background.xml
frontend/flutter/android/app/src/main/res/mipmap-hdpi/ic_launcher.png
frontend/flutter/android/app/src/main/res/mipmap-mdpi/ic_launcher.png
frontend/flutter/android/app/src/main/res/mipmap-xhdpi/ic_launcher.png
frontend/flutter/android/app/src/main/res/mipmap-xxhdpi/ic_launcher.png
frontend/flutter/android/app/src/main/res/mipmap-xxxhdpi/ic_launcher.png
frontend/flutter/android/app/src/main/res/values-night/styles.xml
frontend/flutter/android/app/src/main/res/values/styles.xml
frontend/flutter/android/app/src/profile/AndroidManifest.xml
frontend/flutter/android/build.gradle.kts
frontend/flutter/android/gradle.properties
frontend/flutter/android/gradle/wrapper/gradle-wrapper.properties
frontend/flutter/android/settings.gradle.kts
frontend/flutter/assets/images/README.md
frontend/flutter/lib/app.dart
frontend/flutter/lib/core/api.dart
frontend/flutter/lib/core/branding/branding_decision.dart
frontend/flutter/lib/core/branding/branding_provider.dart
frontend/flutter/lib/core/branding/branding_service.dart
frontend/flutter/lib/core/config/app_config.dart
frontend/flutter/lib/core/constants/api_endpoints.dart
frontend/flutter/lib/core/network/paginated_response.dart
frontend/flutter/lib/core/routes.dart
frontend/flutter/lib/core/routing/app_router.dart
frontend/flutter/lib/core/routing/route_access_policy.dart
frontend/flutter/lib/core/routing/smart_navigator.dart
frontend/flutter/lib/core/storage/local_database.dart
frontend/flutter/lib/core/storage/secure_token_storage.dart
frontend/flutter/lib/core/theme.dart
frontend/flutter/lib/features/academic/presentation/screens/academic_feature.dart
frontend/flutter/lib/features/account/presentation/screens/account_feature.dart
frontend/flutter/lib/features/account/presentation/screens/more_services_screen.dart
frontend/flutter/lib/features/assessment_awareness/presentation/screens/assessment_awareness_feature.dart
frontend/flutter/lib/features/authentication/presentation/screens/auth_foundation_screens.dart
frontend/flutter/lib/features/communication/presentation/screens/communication_feature.dart
frontend/flutter/lib/features/community/presentation/screens/community_feature.dart
frontend/flutter/lib/features/community/presentation/screens/community_home_screen.dart
frontend/flutter/lib/features/events/presentation/screens/events_feature.dart
frontend/flutter/lib/features/feature_catalog.dart
frontend/flutter/lib/features/governance/presentation/screens/governance_feature.dart
frontend/flutter/lib/features/groups/presentation/screens/groups_feature.dart
frontend/flutter/lib/features/home/presentation/screens/home_feature.dart
frontend/flutter/lib/features/innovation/presentation/screens/innovation_feature.dart
frontend/flutter/lib/features/learning/presentation/screens/learning_feature.dart
frontend/flutter/lib/features/mentorship/presentation/screens/mentorship_feature.dart
frontend/flutter/lib/features/opportunities/presentation/screens/opportunities_feature.dart
frontend/flutter/lib/features/portfolio/presentation/screens/portfolio_feature.dart
frontend/flutter/lib/features/projects/presentation/screens/projects_feature.dart
frontend/flutter/lib/features/representation/presentation/screens/representation_feature.dart
frontend/flutter/lib/features/shared/data/repositories/api_feature_repository.dart
frontend/flutter/lib/features/shared/domain/feature_definition.dart
frontend/flutter/lib/features/shared/domain/repositories/feature_repository.dart
frontend/flutter/lib/features/shared/presentation/feature_foundation_page.dart
frontend/flutter/lib/features/subscriptions/presentation/screens/subscriptions_feature.dart
frontend/flutter/lib/features/support/presentation/screens/support_feature.dart
frontend/flutter/lib/features/timetable/presentation/screens/timetable_feature.dart
frontend/flutter/lib/main.dart
frontend/flutter/lib/screens/academics.dart
frontend/flutter/lib/screens/auth.dart
frontend/flutter/lib/screens/governance.dart
frontend/flutter/lib/screens/groups.dart
frontend/flutter/lib/screens/home.dart
frontend/flutter/lib/screens/messages.dart
frontend/flutter/lib/screens/profile.dart
frontend/flutter/lib/screens/projects.dart
frontend/flutter/lib/screens/shell.dart
frontend/flutter/lib/screens/study.dart
frontend/flutter/lib/state/auth.dart
frontend/flutter/lib/state/providers.dart
frontend/flutter/lib/widgets/institution_logo.dart
frontend/flutter/lib/widgets/login_brand_header.dart
frontend/flutter/lib/widgets/ui.dart
frontend/flutter/pubspec.lock
frontend/flutter/pubspec.yaml
frontend/flutter/test/branding_selection_test.dart
frontend/flutter/test/feature_catalog_test.dart
frontend/flutter/test/feature_foundation_widget_test.dart
frontend/flutter/test/pagination_test.dart
frontend/flutter/test/route_access_policy_test.dart
frontend/flutter/test/widget_test.dart
frontend/flutter/web/favicon.png
frontend/flutter/web/icons/Icon-192.png
frontend/flutter/web/icons/Icon-512.png
frontend/flutter/web/icons/Icon-maskable-192.png
frontend/flutter/web/icons/Icon-maskable-512.png
frontend/flutter/web/index.html
frontend/flutter/web/manifest.json
frontend/pwa/.gitignore
frontend/pwa/.oxlintrc.json
frontend/pwa/README.md
frontend/pwa/index.html
frontend/pwa/package-lock.json
frontend/pwa/package.json
frontend/pwa/public/favicon.svg
frontend/pwa/public/icons.svg
frontend/pwa/src/App.jsx
frontend/pwa/src/assets/hero.png
frontend/pwa/src/assets/images/jooust1.jpeg
frontend/pwa/src/assets/images/student-studying.jpeg
frontend/pwa/src/assets/react.svg
frontend/pwa/src/assets/vite.svg
frontend/pwa/src/components/admin/AdminUI.jsx
frontend/pwa/src/components/app/AppUI.jsx
frontend/pwa/src/components/app/AssessmentList.jsx
frontend/pwa/src/components/auth/RequireAuth.jsx
frontend/pwa/src/components/auth/TurnstileWidget.jsx
frontend/pwa/src/components/landing/Features.jsx
frontend/pwa/src/components/landing/Hero.jsx
frontend/pwa/src/components/layout/AdminLayout.jsx
frontend/pwa/src/components/layout/AppLayout.jsx
frontend/pwa/src/components/layout/MainLayout.jsx
frontend/pwa/src/components/layout/Navbar.jsx
frontend/pwa/src/components/layout/ThemeToggle.jsx
frontend/pwa/src/context/AuthContext.jsx
frontend/pwa/src/context/StepUpContext.jsx
frontend/pwa/src/index.css
frontend/pwa/src/main.jsx
frontend/pwa/src/pages/LandingPage.jsx
frontend/pwa/src/pages/PrivacyPage.jsx
frontend/pwa/src/pages/PublicProjectsPage.jsx
frontend/pwa/src/pages/ResourcesPage.jsx
frontend/pwa/src/pages/TermsPage.jsx
frontend/pwa/src/pages/admin/AcademicStructure.jsx
frontend/pwa/src/pages/admin/AcademicYearsSemesters.jsx
frontend/pwa/src/pages/admin/Analytics.jsx
frontend/pwa/src/pages/admin/Audit.jsx
frontend/pwa/src/pages/admin/BreakGlass.jsx
frontend/pwa/src/pages/admin/Dashboard.jsx
frontend/pwa/src/pages/admin/Encryption.jsx
frontend/pwa/src/pages/admin/EnrollmentsMemberships.jsx
frontend/pwa/src/pages/admin/Environments.jsx
frontend/pwa/src/pages/admin/Idempotency.jsx
frontend/pwa/src/pages/admin/Incidents.jsx
frontend/pwa/src/pages/admin/InstitutionSubscriptions.jsx
frontend/pwa/src/pages/admin/InstitutionTransitions.jsx
frontend/pwa/src/pages/admin/Institutions.jsx
frontend/pwa/src/pages/admin/KillSwitches.jsx
frontend/pwa/src/pages/admin/Moderation.jsx
frontend/pwa/src/pages/admin/Pricing.jsx
frontend/pwa/src/pages/admin/RegionalApprovals.jsx
frontend/pwa/src/pages/admin/RegionalDashboard.jsx
frontend/pwa/src/pages/admin/Reports.jsx
frontend/pwa/src/pages/admin/Roles.jsx
frontend/pwa/src/pages/admin/Rollout.jsx
frontend/pwa/src/pages/admin/SchoolsCoursesUnits.jsx
frontend/pwa/src/pages/admin/SystemConfig.jsx
frontend/pwa/src/pages/admin/UnitProposalQueue.jsx
frontend/pwa/src/pages/admin/Users.jsx
frontend/pwa/src/pages/app/AppHome.jsx
frontend/pwa/src/pages/app/AssessmentBuilderPage.jsx
frontend/pwa/src/pages/app/AssessmentTakePage.jsx
frontend/pwa/src/pages/app/AssessmentsPage.jsx
frontend/pwa/src/pages/app/AssignmentsPage.jsx
frontend/pwa/src/pages/app/CatalogPage.jsx
frontend/pwa/src/pages/app/EventsPage.jsx
frontend/pwa/src/pages/app/GradingPage.jsx
frontend/pwa/src/pages/app/ManageAssessmentsPage.jsx
frontend/pwa/src/pages/app/MentorshipPage.jsx
frontend/pwa/src/pages/app/NotificationsPage.jsx
frontend/pwa/src/pages/app/OpportunitiesPage.jsx
frontend/pwa/src/pages/app/ProductivityPage.jsx
frontend/pwa/src/pages/app/ProfilePage.jsx
frontend/pwa/src/pages/app/ProjectsPage.jsx
frontend/pwa/src/pages/app/ResultsPage.jsx
frontend/pwa/src/pages/app/TeachingClassesPage.jsx
frontend/pwa/src/pages/auth/ForgotPasswordPage.jsx
frontend/pwa/src/pages/auth/LoginPage.jsx
frontend/pwa/src/pages/auth/RegisterPage.jsx
frontend/pwa/src/pages/auth/ResetPasswordPage.jsx
frontend/pwa/src/pages/auth/VerifyEmailPage.jsx
frontend/pwa/src/services/adminService.js
frontend/pwa/src/services/api.js
frontend/pwa/src/services/appService.js
frontend/pwa/src/services/cache.js
frontend/pwa/src/services/cache.test.mjs
frontend/pwa/src/utils/format.js
frontend/pwa/vite.config.js
```
