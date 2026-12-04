# Smart Comrade — Automated Security Probe

Generated 2026-11-22 22:28 UTC

| Area | Status | Evidence |
| --- | --- | --- |
| Route authorization | ⚠️ REVIEW | 14 non-public API route(s) have no recognizable auth dependency: POST /api/v1/break-glass/unlock, GET /api/v1/portfolio/verify/{code}, GET /api/v1/problems, GET /api/v1/awards/verify/{code}, GET /api/v1/awards, GET /api/v1/mentors, GET /api/v1/mentors/{mentor_profile_id}, POST /api/v1/productivity/reminders/dispatch, POST /api/v1/productivity/missed-classes/system/notify-overdue, GET /api/v1/ai/catalogue, POST /api/v1/ai/allowance/expire-stale, POST /api/v1/external/{external_user_id}/email-verified… |
| Session expiry | ✅ PASS | Expired JWT is rejected by the decoder. |
| Session signing | ✅ PASS | Valid JWT round-trips through the decoder. |
| Session revocation | ✅ PASS | Unknown/forged token has no valid server-side session. |
| Session issuing | ✅ PASS | Issued session is recognised as valid. |
| Authenticated access | ✅ PASS | GET /auth/me with a valid student session returned 200. |
| Forged token | ✅ PASS | GET /auth/me with a malformed token returned 401. |
| Privilege escalation | ✅ PASS | student token blocked from /admin/roles (403). |
| Privilege escalation | ✅ PASS | student token blocked from /admin/actions (403). |
| Privilege escalation | ✅ PASS | student token blocked from /admin/analytics (403). |
| Admin control | ✅ PASS | Super-admin session reaches /admin/roles (200); the denial above is a real role boundary, not a broken route. |
| Object-level leak | ✅ PASS | Cross-user profile read blocked (404). |
| Anonymous access | ✅ PASS | GET /notifications without a token returned 401. |
| Webhook verification | ✅ PASS | Unsigned M-Pesa callback rejected with 400. |
| CORS | ✅ PASS | Preflight from an unlisted origin returned allow-origin=none. |
| Security headers | ✅ PASS | Present: x-content-type-options, x-frame-options, referrer-policy, content-security-policy; HSTS on HTTPS=set only over TLS. |
| Cache isolation | ✅ PASS | Per-user cache keys do not collide. |
| Cache expiry | ✅ PASS | Expired cache entry is evicted. |
| Cache revocation | ✅ PASS | Deleting a user's cache entry removes it. |
| Rate limiting | ✅ PASS | Enabled=True backend=memory. |
| Token lifetime | ✅ PASS | ACCESS_TOKEN_EXPIRE_MINUTES=60. |
| Allowed origins | ⚠️ REVIEW | CORS_ORIGINS=http://localhost:5173,http://localhost:5174. |

**22 checks, 0 failure(s).**
