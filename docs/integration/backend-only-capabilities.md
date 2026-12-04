# Backend-only capabilities

Operations with no dedicated user-facing screen. They appear here so that the
inventory does not force an artificial screen for internal machinery.

| Area | Routes | Why no screen |
| --- | --- | --- |
| Audit and activity records | `/admin/audit*`, `/analytics` | Surfaced inside authorised admin screens; no separate workflow |
| Rollout, environments, kill switches | `/admin/rollout`, `/admin/environments`, `/admin/kill-switches` | PWA admin pages exist; no Flutter surface |
| Break-glass | `/break-glass/*` | PWA-only emergency workflow, already screened |
| Idempotency and webhooks | `/admin/idempotency`, `/webhooks/*` | Provider/infrastructure integration |
| Encryption and key management | `/admin/encryption/*` | Platform configuration |
| Scheduled system reports | `/admin/reports/system/run-scheduled` | Background job |
| Cascade/election automation | `/cascade/*` | Triggered by election lifecycle |
| AI logs | `/ai-logs` | Diagnostic record |
| Eligibility rules | `/eligibility-rules/*` | Configuration consumed by other flows |

Anything that changes a student's record, assessment, payment or representation
status must be reachable through a screened workflow or an audited admin action;
none of the above bypasses that rule.
