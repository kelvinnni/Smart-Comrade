# Admin operations and module guide

This document describes the modules currently exposed by the FastAPI service and browser PWA, the admin workflows, and the automated steps attached to each workflow.

## Module map

| Area | Main capabilities | Admin responsibilities |
| --- | --- | --- |
| Identity and access | Registration, verification, authentication, roles, invitations, sessions, two factor authentication | Manage accounts, role assignments, invitations, access recovery, and audit records |
| Academic structure | Regions, counties, institutions, schools, courses, units, academic years, semesters, enrollments | Maintain the academic hierarchy and review changes in the correct jurisdiction |
| Groups and governance | Group membership, subscriptions, elections, transfers, clubs, impeachment, and community membership | Review scoped requests, election progression, membership exceptions, and club decisions |
| Unit representation | Unit representatives, networks, issues, discussions, questions, and resources | Review unit activity and resource scan results |
| Assessment | Assessment authoring, question banks, attempts, grading, appeals, results, analytics | Manage assessment policy and resolve escalated decisions |
| Projects and innovation | Project lifecycle, teams, milestones, submissions, evaluation, portfolios, showcases, and AI assistance | Moderate, review, and approve public project activity |
| Communication and events | Messages, announcements, notifications, files, forums, event publishing, and event participation | Moderate content and manage event permissions and reporting |
| Mentorship | Mentor profiles, matching, sessions, goals, feedback, certification, and moderation | Verify mentors and resolve escalated programme issues |
| Productivity | Study planning, attendance support, AI allowances, and catch up workflows | Configure limits and review operational exceptions |
| Finance | Fee schedules, payments, subscriptions, invoices, receipts, refunds, reconciliation, and provider webhooks | Set prices with the fee selector, inspect payment activity, and resolve reconciliation issues |
| External engagement | External account verification, opportunities, relationships, projects, and engagement notifications | Verify external users and approve public opportunities |
| Platform administration | Configuration, encryption, idempotency, rollout, kill switches, incidents, reports, exports, and system analytics | Protect production settings, review audit trails, and monitor service health |

## Admin role scope

Super admins have platform wide access to the admin console, including platform controls and the final unit proposal review stage. Regional admins are restricted to the regional dashboard and approval queues. Their API access is scoped by the region and jurisdiction checks in the backend. School and institution representatives work through the unit proposal approval ladder and their assigned jurisdiction. The backend remains authoritative for every read and decision; hiding a screen is not used as the access control.

## Academic structure maintenance

1. Create regions and their counties.
2. Create an institution by selecting its county, type, and campus role. The backend assigns a unique code when none is supplied. The PWA no longer asks the admin to invent that code.
   Select every level the institution offers: certificate, diploma, bachelor’s degree, postgraduate certificate, postgraduate diploma, master’s degree, and doctoral degree.
3. Create schools under an institution. The backend assigns each school a unique code within that institution.
4. Create courses under a school and units under a course. Course and unit codes remain admin supplied.
5. Assign units to a year level and semester, then maintain academic years, semesters, enrollments, and memberships in their linked sections.

## Scanned unit approval flow

1. An authorized group member uploads a timetable and selects pages to scan.
2. FastAPI queues the scan as a background task. OCR stores extracted unit codes, names, source pages, and confidence values.
3. When scanning completes, the backend creates one OCR unit proposal from the extracted units. It uses the group's institution, school, course, year, and semester. A proposal is created only when that academic context is complete and at least one unit was extracted. A source upload is not submitted twice.
4. The proposal enters the existing approval ladder: school representative, institution representative, regional admin, then super admin. Approvers can edit proposed codes and names, approve the batch, or reject it with a reason. Approval creates or updates units and ensures the semester offerings exist.
5. The regional queue shows proposals assigned to the regional stage. The super admin Unit Approval Queue shows proposals at the final stage, including scan source page and confidence details.

The proposal service advances overdue items after its escalation deadline when a proposal queue is listed. Super admins can also run the escalation sweep from the Unit Approval Queue. This repository does not configure a separate scheduled worker for that sweep; production operators should schedule the protected sweep endpoint if escalations must run while all admin screens are idle.

## Other automated processes

- Timetable OCR runs through FastAPI background tasks and stores source page and confidence metadata.
- Approved unit proposals create unit offerings for the selected academic year and semester.
- Institution and county creation invokes the existing election cascade checks.
- Approved enrollment flows create the related community memberships where required.
- Payment provider callbacks are validated and recorded through the webhook and idempotency services.
- Due fee and environment review jobs have admin endpoints and UI controls. They require a scheduler or an operator to invoke them; they are not implied to run continuously by the PWA.
- Platform analytics aggregate registrations, payments, regional contributions, webhook events, and API request metrics. API request metrics are in memory per backend worker and reset when that worker restarts; they are not durable or combined across workers.

## Operational entry points

- The PWA **Academic Structure** page links to hierarchy maintenance, academic calendars, unit approvals, enrollments, and institution transitions.
- Regional admins use **Approval Queues** for regional club decisions and unit proposals assigned to their stage.
- Super admins use **Unit Approval Queue** for final unit decisions and overdue proposal escalation.
- Super admins use **Analytics** for time series, regional financial contribution, webhook activity, and current worker API request metrics.
- Institution and school administration show distinct registered student counts. Institution totals include student accounts affiliated with the institution and active enrollments. School totals count distinct learners with active enrollments in courses belonging to the school.
- Super admins and authorized regional administrators can open **Mentors & External Users** under Users & Invitations to view registered mentors and external accounts. External and mentor registrations become active immediately after email verification; they are not held in `pending_approval`.
- External and mentor accounts receive view-only external access. Their navigation excludes learner assessments, assignments, practice productivity, and teaching actions. Editing and component interaction permissions should remain absent unless an administrator explicitly grants a separate role.
- Every final decision and administrative mutation should continue to use the existing API service so jurisdiction checks and audit records are preserved.
