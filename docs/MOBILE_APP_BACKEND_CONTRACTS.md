# Student Mobile Backend Contracts and Assets

This note separates existing backend use from contracts that still need an
API owner to confirm. A screen foundation is not evidence that an endpoint or
permission policy exists.

## Existing integration points retained

The current Flutter screens already call authentication/profile, academic
structure, group, project, event, message, notification, announcement,
resource, governance and opportunity APIs through the shared Dio client. Their
live response parsing remains in the existing screens while modules are
migrated into feature-owned repositories.

Institution identity is read from the authenticated account's backend profile.
The API response must contain `institution: { id, name, logo_url }` and
`registration_number_verified`. The institution image must be managed by an
authorized institution profile workflow. The mobile app must never accept a
student image as the institutional logo.

## Contracts to confirm or provide

| Module | Contract needed before live integration |
|---|---|
| Representation | Student-scoped unit, school and institution representatives; profiles, history and notice visibility. |
| Timetable | Current timetable, class detail, personal schedule, academic calendar, timezone and cancellation/update semantics. |
| Community | Student-visible organization directory, feed, post details, reactions/reporting and organization membership rules. |
| Student Support | Support categories, request creation, attachment policy, status history and help-centre content. Keep this separate from the Comrade Support product. |
| Innovation | Challenge discovery, workspace permissions, contribution review and published outcomes. |
| Portfolio | Skills, contribution provenance, certificate verification and evidence attachment permissions. |
| Mentorship | Student-accessible mentor directory, consent, request lifecycle, availability and session details. |
| Opportunities | Eligibility explanation, saved opportunities, application links/status and expiration behavior. |
| Assessment Awareness | Read-only assessment schedule, instructions, status, released results and history. No exam workspace or formal submission contract belongs in this app. |
| Subscriptions and Payments | Available plans, institution entitlements, payment initiation idempotency, provider handoff, server-confirmed payment status, receipts and history. Never infer payment success from a client callback. |
| Account | Active session list/revoke contract, privacy preferences, accessibility/preferences persistence and logout-all behavior where supported. The app also needs a backend-owned onboarding-complete state and any per-module verification/entitlement gates to protect incomplete onboarding and restricted operations accurately. |
| Search | Searchable resource types, paging, access filtering, ranking contract and safe empty/error responses. |
| File transfer | Upload limits, allowed media types, signed download URL expiry, ownership checks, malware scanning result and retry/idempotency behavior. |

For each contract, document HTTP method/path, authentication scope, request and
response schema, paging, empty/error behavior, role/entitlement checks,
cacheability and data retention before implementing a production repository.

## Access-control boundary

Authentication, institutional verification, role authorization and
subscription entitlement are separate states. The app may hide or explain
features based on backend state but must not decide election eligibility,
student verification, project membership, official assessment results,
subscription status or payment completion on-device.

## External artwork required

- Official N.O.U. Digital Systems logo in an approved light/dark or
  transparent variant, with permitted clear-space and minimum-size guidance.
- Institution logos maintained on each approved institution profile, with
  stable HTTPS URLs and image dimensions/caching guidance.
- Optional app launcher and splash assets if the approved identity system
  provides versions distinct from the institution login logo.

No official artwork was present in the repository at implementation time. The
text fallback is intentionally not presented as official logo artwork.
