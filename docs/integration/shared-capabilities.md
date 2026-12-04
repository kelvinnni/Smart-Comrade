# Shared capabilities

Capabilities both applications use, each with one canonical backend contract.

| Capability | Backend | Flutter use | PWA use |
| --- | --- | --- | --- |
| Authentication and session | `/auth/*` | Student login, logout, switch account, 2FA notice | All roles; role selection and admin 2FA |
| Profile | `/auth/me`, `PATCH /auth/me` | View/edit permitted student fields | View/edit account profile |
| Search | `GET /search` | Student search | Admin search where permitted |
| Reports | `POST /reports`, `GET /reports/mine` | Content and representation reports | Moderation review of reports |
| Notifications | `/notifications/*` | Notification centre | Notification pages |
| Files and uploads | `/files/*`, `/uploads/*` | Learning materials, downloads | Document management |
| Announcements | `/announcements/*` | Student feed and group notices | Authoring, approval, publication |
| Events | `/events/*` | Discovery and registration | Administration and attendance |
| Projects | `/projects/*` | Participation and workspace | Administration and evaluation |
| Elections | `/elections/*` | Voting and results awareness | Oversight and administration |
| Impeachment records | `/impeachments/*` | Institution dialogue records, county voting | Oversight |

## Rule

The screen differs by role; the contract does not fork. Authorization and
jurisdiction are decided by the backend for every call, and neither frontend
treats a hidden control as a security boundary.
