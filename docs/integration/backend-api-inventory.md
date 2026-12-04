# Backend API inventory

Generated from the live FastAPI route table on 2026-11-24 06:48 UTC.

Canonical `/api/v1` routes: **957** across **98** top-level module prefixes.

A registered route is not proof of a working business workflow. Permissions are enforced by the handler dependencies and are not restated here.

## Routes by module

| Module | Routes | Ownership |
| --- | --- | --- |
| `academic` | 55 | Flutter + PWA |
| `admin` | 75 | PWA |
| `agreements` | 1 | PWA |
| `ai` | 4 | PWA / backend-only |
| `ai-logs` | 2 | PWA |
| `analytics` | 1 | PWA |
| `announcements` | 10 | Flutter + PWA |
| `appeals` | 2 | PWA / backend-only |
| `assessment-catalog` | 4 | PWA / backend-only |
| `assessments` | 20 | Flutter + PWA |
| `attempts` | 8 | Flutter + PWA |
| `auth` | 41 | Flutter + PWA |
| `awards` | 4 | PWA / backend-only |
| `blocks` | 3 | PWA / backend-only |
| `break-glass` | 5 | PWA |
| `cascade` | 9 | PWA |
| `challenge-experts` | 1 | PWA / backend-only |
| `challenge-submissions` | 1 | PWA / backend-only |
| `challenge-teams` | 1 | PWA / backend-only |
| `challenges` | 8 | PWA |
| `classes` | 13 | PWA / backend-only |
| `clubs` | 49 | Flutter + PWA |
| `combinations` | 6 | PWA / backend-only |
| `communities` | 18 | Flutter + PWA |
| `conversation-requests` | 7 | PWA / backend-only |
| `conversations` | 6 | Flutter + PWA |
| `elections` | 43 | Flutter + PWA |
| `eligibility-rules` | 1 | PWA / backend-only |
| `engagement-requests` | 3 | PWA / backend-only |
| `events` | 39 | Flutter + PWA |
| `external` | 16 | PWA |
| `external-abuse-signals` | 1 | PWA |
| `external-moderation` | 3 | PWA |
| `external-moderation-appeals` | 1 | PWA / backend-only |
| `external-relationships` | 7 | PWA |
| `files` | 7 | Flutter + PWA |
| `financial` | 37 | PWA |
| `forums` | 12 | Flutter + PWA |
| `group-mentorships` | 8 | PWA / backend-only |
| `group-transfers` | 5 | PWA / backend-only |
| `groups` | 37 | Flutter + PWA |
| `hosting` | 1 | PWA |
| `impeachments` | 21 | Flutter + PWA |
| `incubation` | 1 | PWA |
| `institutions` | 7 | PWA |
| `lecturers` | 5 | PWA |
| `me` | 5 | Flutter + PWA |
| `meetings` | 1 | Flutter + PWA |
| `mentor-candidates` | 11 | PWA / backend-only |
| `mentor-evaluation-appeals` | 1 | PWA / backend-only |
| `mentor-evaluations` | 6 | PWA / backend-only |
| `mentor-match-requests` | 3 | PWA / backend-only |
| `mentors` | 16 | Flutter + PWA |
| `mentorship` | 6 | PWA / backend-only |
| `mentorship-feedback` | 1 | PWA / backend-only |
| `mentorship-goals` | 6 | Flutter + PWA |
| `mentorship-milestones` | 1 | PWA / backend-only |
| `mentorship-sessions` | 9 | Flutter + PWA |
| `mentorships` | 9 | Flutter + PWA |
| `messages` | 3 | Flutter + PWA |
| `notifications` | 6 | Flutter + PWA |
| `opportunities` | 6 | Flutter + PWA |
| `opportunity-matches` | 1 | PWA / backend-only |
| `polls` | 3 | PWA / backend-only |
| `portfolio` | 8 | Flutter + PWA |
| `problems` | 6 | PWA / backend-only |
| `productivity` | 33 | Flutter + PWA |
| `project-documentation` | 3 | PWA / backend-only |
| `project-evaluations` | 4 | PWA / backend-only |
| `project-files` | 1 | PWA / backend-only |
| `project-invitations` | 2 | PWA / backend-only |
| `project-join-requests` | 1 | PWA / backend-only |
| `project-milestones` | 2 | PWA / backend-only |
| `project-submissions` | 3 | PWA / backend-only |
| `project-tasks` | 1 | PWA / backend-only |
| `projects` | 54 | Flutter + PWA |
| `publication-requests` | 3 | PWA / backend-only |
| `question-banks` | 6 | Flutter + PWA |
| `questions` | 3 | PWA / backend-only |
| `recordings` | 1 | PWA / backend-only |
| `replies` | 1 | Flutter + PWA |
| `reports` | 2 | Flutter + PWA |
| `responses` | 2 | PWA / backend-only |
| `results` | 4 | Flutter + PWA |
| `search` | 1 | Flutter + PWA |
| `showcase` | 1 | Flutter + PWA |
| `solo` | 9 | Flutter + PWA |
| `sponsorship-seatings` | 1 | PWA / backend-only |
| `sponsorships` | 6 | PWA |
| `topics` | 4 | Flutter + PWA |
| `unit-networks` | 7 | PWA / backend-only |
| `unit-offerings` | 40 | Flutter + PWA |
| `unit-proposals` | 8 | PWA / backend-only |
| `unit-representatives` | 11 | Flutter + PWA |
| `units` | 2 | Flutter + PWA |
| `uploads` | 8 | Flutter + PWA |
| `verification` | 9 | PWA |
| `webhooks` | 7 | PWA |

## Endpoint detail

### `academic`

| Method | Path | Handler |
| --- | --- | --- |
| GET | `/api/v1/academic/academic-years` | `get_academic_years` |
| POST | `/api/v1/academic/academic-years` | `post_academic_year` |
| PATCH | `/api/v1/academic/academic-years/{ay_id}` | `patch_academic_year` |
| POST | `/api/v1/academic/academic-years/{ay_id}/activate` | `post_academic_year_activate` |
| POST | `/api/v1/academic/academic-years/{ay_id}/complete` | `post_academic_year_complete` |
| POST | `/api/v1/academic/academic-years/{ay_id}/deactivate` | `post_academic_year_deactivate` |
| GET | `/api/v1/academic/cascade/options` | `get_cascade_options` |
| GET | `/api/v1/academic/counties` | `get_counties` |
| POST | `/api/v1/academic/counties` | `post_county` |
| GET | `/api/v1/academic/courses` | `get_courses` |
| POST | `/api/v1/academic/courses` | `post_course` |
| PATCH | `/api/v1/academic/courses/{course_id}` | `patch_course` |
| POST | `/api/v1/academic/courses/{course_id}/deactivate` | `post_course_deactivate` |
| POST | `/api/v1/academic/courses/{course_id}/reactivate` | `post_course_reactivate` |
| GET | `/api/v1/academic/institution-transition-requests` | `get_transition_requests` |
| POST | `/api/v1/academic/institution-transition-requests/{request_id}/approve` | `approve_request` |
| POST | `/api/v1/academic/institution-transition-requests/{request_id}/reject` | `reject_request` |
| POST | `/api/v1/academic/institution-transition-requests/{request_id}/withdraw` | `withdraw_request` |
| GET | `/api/v1/academic/institutions` | `get_institutions` |
| POST | `/api/v1/academic/institutions` | `post_institution` |
| GET | `/api/v1/academic/institutions/main-campuses` | `get_main_campuses` |
| GET | `/api/v1/academic/institutions/{institution_id}` | `get_one_institution` |
| PATCH | `/api/v1/academic/institutions/{institution_id}` | `patch_institution` |
| POST | `/api/v1/academic/institutions/{institution_id}/approve` | `post_institution_approve` |
| POST | `/api/v1/academic/institutions/{institution_id}/deactivate` | `post_institution_deactivate` |
| POST | `/api/v1/academic/institutions/{institution_id}/reactivate` | `post_institution_reactivate` |
| POST | `/api/v1/academic/institutions/{institution_id}/reject` | `post_institution_reject` |
| POST | `/api/v1/academic/institutions/{institution_id}/suspend` | `post_institution_suspend` |
| POST | `/api/v1/academic/institutions/{institution_id}/transition` | `post_institution_transition` |
| POST | `/api/v1/academic/institutions/{institution_id}/transition-requests` | `post_transition_request` |
| GET | `/api/v1/academic/institutions/{institution_id}/transitions` | `get_institution_transitions` |
| GET | `/api/v1/academic/regions` | `get_regions` |
| POST | `/api/v1/academic/regions` | `post_region` |
| GET | `/api/v1/academic/registration-statistics` | `get_registration_statistics` |
| GET | `/api/v1/academic/schools` | `get_schools` |
| POST | `/api/v1/academic/schools` | `post_school` |
| PATCH | `/api/v1/academic/schools/{school_id}` | `patch_school` |
| POST | `/api/v1/academic/schools/{school_id}/deactivate` | `post_school_deactivate` |
| POST | `/api/v1/academic/schools/{school_id}/reactivate` | `post_school_reactivate` |
| GET | `/api/v1/academic/semesters` | `get_semesters` |
| POST | `/api/v1/academic/semesters` | `post_semester` |
| PATCH | `/api/v1/academic/semesters/{semester_id}` | `patch_semester` |
| POST | `/api/v1/academic/semesters/{semester_id}/activate` | `post_semester_activate` |
| POST | `/api/v1/academic/semesters/{semester_id}/complete` | `post_semester_complete` |
| POST | `/api/v1/academic/semesters/{semester_id}/deactivate` | `post_semester_deactivate` |
| GET | `/api/v1/academic/student-enrollments` | `get_student_enrollments` |
| POST | `/api/v1/academic/student-enrollments` | `post_student_enrollment` |
| GET | `/api/v1/academic/unit-memberships` | `get_unit_memberships` |
| POST | `/api/v1/academic/unit-memberships` | `post_unit_membership` |
| POST | `/api/v1/academic/unit-memberships/{membership_id}/confirm` | `post_unit_membership_confirm` |
| GET | `/api/v1/academic/units` | `get_units` |
| POST | `/api/v1/academic/units` | `post_unit` |
| PATCH | `/api/v1/academic/units/{unit_id}` | `patch_unit` |
| POST | `/api/v1/academic/units/{unit_id}/deactivate` | `post_unit_deactivate` |
| POST | `/api/v1/academic/units/{unit_id}/reactivate` | `post_unit_reactivate` |

### `admin`

| Method | Path | Handler |
| --- | --- | --- |
| GET | `/api/v1/admin/actions` | `admin_list_actions` |
| GET | `/api/v1/admin/analytics` | `system_analytics` |
| GET | `/api/v1/admin/config` | `admin_list_configs` |
| GET | `/api/v1/admin/config/{key}` | `admin_get_config` |
| PATCH | `/api/v1/admin/config/{key}` | `admin_set_config` |
| POST | `/api/v1/admin/deliver-reminders` | `deliver_reminders` |
| GET | `/api/v1/admin/encryption/keys` | `list_keys` |
| POST | `/api/v1/admin/encryption/rotate` | `rotate_keys` |
| POST | `/api/v1/admin/encryption/secrets` | `store_secret` |
| DELETE | `/api/v1/admin/encryption/secrets/{secret_id}` | `revoke_secret` |
| GET | `/api/v1/admin/encryption/secrets/{secret_id}` | `secret_status` |
| POST | `/api/v1/admin/encryption/secrets/{secret_id}/reveal` | `reveal_secret` |
| POST | `/api/v1/admin/encryption/system/rotation-job` | `rotation_job` |
| POST | `/api/v1/admin/exports` | `create_export` |
| GET | `/api/v1/admin/exports/{job_id}` | `export_payload` |
| GET | `/api/v1/admin/financial/environments` | `list_environments` |
| POST | `/api/v1/admin/financial/environments` | `set_environment` |
| GET | `/api/v1/admin/financial/environments/due-review` | `due_review` |
| POST | `/api/v1/admin/financial/environments/system/check-sandbox` | `check_sandbox` |
| POST | `/api/v1/admin/financial/environments/system/review-cycle` | `run_review_cycle` |
| DELETE | `/api/v1/admin/financial/environments/{config_id}` | `delete_environment` |
| POST | `/api/v1/admin/financial/environments/{config_id}/review` | `review_environment` |
| POST | `/api/v1/admin/financial/environments/{config_id}/rotate` | `rotate_environment` |
| GET | `/api/v1/admin/financial/environments/{config_key}` | `get_environment` |
| GET | `/api/v1/admin/financial/fees` | `list_fees` |
| POST | `/api/v1/admin/financial/fees` | `set_fee` |
| POST | `/api/v1/admin/financial/fees/system/activate-due` | `activate_due` |
| POST | `/api/v1/admin/financial/fees/system/review-due` | `review_due` |
| POST | `/api/v1/admin/financial/fees/verify-amount` | `verify_amount` |
| GET | `/api/v1/admin/financial/fees/{fee_name}/active` | `active_fee` |
| GET | `/api/v1/admin/financial/fees/{fee_name}/history` | `fee_history` |
| DELETE | `/api/v1/admin/financial/fees/{schedule_id}` | `delete_fee` |
| POST | `/api/v1/admin/financial/fees/{schedule_id}/review` | `review_fee` |
| GET | `/api/v1/admin/financial/idempotency` | `idempotency_stats` |
| POST | `/api/v1/admin/financial/idempotency/system/cleanup` | `cleanup_idempotency` |
| POST | `/api/v1/admin/financial/idempotency/ttl` | `set_ttl` |
| DELETE | `/api/v1/admin/financial/idempotency/{key_id}` | `expire_key` |
| GET | `/api/v1/admin/incidents` | `list_incidents` |
| POST | `/api/v1/admin/incidents` | `open_incident` |
| POST | `/api/v1/admin/incidents/{incident_id}/advance` | `advance_incident` |
| POST | `/api/v1/admin/incidents/{incident_id}/lessons` | `record_lessons` |
| GET | `/api/v1/admin/invitations` | `list_invitations` |
| POST | `/api/v1/admin/invitations` | `create_admin_invitation` |
| GET | `/api/v1/admin/kill-switches` | `list_kill_switches` |
| POST | `/api/v1/admin/kill-switches` | `activate_kill_switch` |
| POST | `/api/v1/admin/kill-switches/{kill_switch_id}/release` | `deactivate_kill_switch` |
| GET | `/api/v1/admin/moderation` | `moderation_queue` |
| POST | `/api/v1/admin/moderation` | `open_moderation_case` |
| POST | `/api/v1/admin/moderation/{case_id}/appeal` | `appeal_moderation_case` |
| POST | `/api/v1/admin/moderation/{case_id}/appeal/decide` | `decide_moderation_appeal` |
| POST | `/api/v1/admin/moderation/{case_id}/decide` | `decide_moderation_case` |
| GET | `/api/v1/admin/permissions` | `get_permissions` |
| GET | `/api/v1/admin/reports` | `list_reports` |
| POST | `/api/v1/admin/reports` | `generate_report` |
| POST | `/api/v1/admin/reports/system/run-scheduled` | `run_scheduled_reports` |
| GET | `/api/v1/admin/roles` | `get_roles` |
| GET | `/api/v1/admin/rollout` | `list_rollouts` |
| POST | `/api/v1/admin/rollout` | `upsert_rollout` |
| GET | `/api/v1/admin/rollout/effective` | `effective_rollout` |
| GET | `/api/v1/admin/rollout/history` | `rollout_history` |
| GET | `/api/v1/admin/rollout/region-view` | `region_view` |
| POST | `/api/v1/admin/rollout/system/review-cycle` | `rollout_review_cycle` |
| DELETE | `/api/v1/admin/rollout/{rollout_id}` | `delete_rollout` |
| POST | `/api/v1/admin/rollout/{rollout_id}/review` | `review_rollout` |
| GET | `/api/v1/admin/unit-rep/analytics/ai-sla` | `admin_ai_sla` |
| GET | `/api/v1/admin/unit-rep/analytics/global-coverage` | `admin_global_coverage` |
| GET | `/api/v1/admin/unit-rep/analytics/pending-scans` | `admin_pending_scans` |
| POST | `/api/v1/admin/unit-rep/networks/{network_id}/archive` | `admin_archive_network` |
| DELETE | `/api/v1/admin/user-roles/{user_role_id}` | `revoke_user_role` |
| POST | `/api/v1/admin/users/roles/assign` | `assign_user_role` |
| DELETE | `/api/v1/admin/users/{resource_id}` | `admin_delete_user` |
| POST | `/api/v1/admin/users/{resource_id}/reactivate` | `admin_reactivate_user` |
| POST | `/api/v1/admin/users/{resource_id}/suspend` | `admin_suspend_user` |
| GET | `/api/v1/admin/users/{user_id}/permissions` | `get_user_effective_permissions` |
| GET | `/api/v1/admin/users/{user_id}/roles` | `get_user_role_assignments` |

### `agreements`

| Method | Path | Handler |
| --- | --- | --- |
| POST | `/api/v1/agreements/{letter_id}/forward` | `forward_agreement` |

### `ai`

| Method | Path | Handler |
| --- | --- | --- |
| GET | `/api/v1/ai/allowance` | `ai_allowance` |
| POST | `/api/v1/ai/allowance/expire-stale` | `expire_stale` |
| GET | `/api/v1/ai/catalogue` | `ai_catalogue` |
| POST | `/api/v1/ai/passes` | `purchase_pass` |

### `ai-logs`

| Method | Path | Handler |
| --- | --- | --- |
| GET | `/api/v1/ai-logs` | `ai_logs_endpoint` |
| GET | `/api/v1/ai-logs/cost-summary` | `ai_cost_endpoint` |

### `analytics`

| Method | Path | Handler |
| --- | --- | --- |
| GET | `/api/v1/analytics/dashboard` | `analytics_dashboard` |

### `announcements`

| Method | Path | Handler |
| --- | --- | --- |
| GET | `/api/v1/announcements` | `list_announcements` |
| POST | `/api/v1/announcements` | `create_announcement` |
| GET | `/api/v1/announcements/mine` | `list_my_announcements` |
| POST | `/api/v1/announcements/publish-scheduled` | `publish_scheduled` |
| GET | `/api/v1/announcements/{announcement_id}` | `get_announcement` |
| PATCH | `/api/v1/announcements/{announcement_id}` | `update_announcement` |
| POST | `/api/v1/announcements/{announcement_id}/archive` | `archive_announcement` |
| GET | `/api/v1/announcements/{announcement_id}/audience` | `list_audience` |
| POST | `/api/v1/announcements/{announcement_id}/correct` | `publish_correction` |
| POST | `/api/v1/announcements/{announcement_id}/read` | `mark_announcement_read` |

### `appeals`

| Method | Path | Handler |
| --- | --- | --- |
| GET | `/api/v1/appeals/{appeal_id}` | `get_appeal_endpoint` |
| POST | `/api/v1/appeals/{appeal_id}/review` | `review_appeal_endpoint` |

### `assessment-catalog`

| Method | Path | Handler |
| --- | --- | --- |
| GET | `/api/v1/assessment-catalog` | `catalog_list_endpoint` |
| GET | `/api/v1/assessment-catalog/{assessment_id}` | `catalog_detail_endpoint` |
| POST | `/api/v1/assessment-catalog/{assessment_id}/rate` | `catalog_rate_endpoint` |
| POST | `/api/v1/assessment-catalog/{assessment_id}/start` | `catalog_start_endpoint` |

### `assessments`

| Method | Path | Handler |
| --- | --- | --- |
| GET | `/api/v1/assessments` | `list_assessments_endpoint` |
| POST | `/api/v1/assessments/directed` | `post_directed_assessment` |
| POST | `/api/v1/assessments/system-wide` | `post_system_wide_assessment` |
| GET | `/api/v1/assessments/{assessment_id}` | `get_assessment_endpoint` |
| PATCH | `/api/v1/assessments/{assessment_id}` | `patch_assessment` |
| POST | `/api/v1/assessments/{assessment_id}/ai/draft-questions` | `ai_draft_endpoint` |
| POST | `/api/v1/assessments/{assessment_id}/ai/summarize` | `ai_summarize_endpoint` |
| GET | `/api/v1/assessments/{assessment_id}/analytics` | `assessment_analytics_endpoint` |
| POST | `/api/v1/assessments/{assessment_id}/archive` | `archive_assessment_endpoint` |
| POST | `/api/v1/assessments/{assessment_id}/attempts` | `start_attempt_endpoint` |
| GET | `/api/v1/assessments/{assessment_id}/audience` | `list_assessment_audience` |
| POST | `/api/v1/assessments/{assessment_id}/close` | `close_assessment_endpoint` |
| GET | `/api/v1/assessments/{assessment_id}/pending-grading` | `pending_grading_endpoint` |
| POST | `/api/v1/assessments/{assessment_id}/publish` | `publish_assessment_endpoint` |
| GET | `/api/v1/assessments/{assessment_id}/questions` | `list_questions_endpoint` |
| POST | `/api/v1/assessments/{assessment_id}/questions` | `add_question_endpoint` |
| POST | `/api/v1/assessments/{assessment_id}/questions/reorder` | `reorder_questions_endpoint` |
| DELETE | `/api/v1/assessments/{assessment_id}/questions/{question_id}` | `delete_question_endpoint` |
| GET | `/api/v1/assessments/{assessment_id}/questions/{question_id}` | `get_question_endpoint` |
| PATCH | `/api/v1/assessments/{assessment_id}/questions/{question_id}` | `patch_question_endpoint` |

### `attempts`

| Method | Path | Handler |
| --- | --- | --- |
| GET | `/api/v1/attempts/{attempt_id}` | `get_attempt_endpoint` |
| POST | `/api/v1/attempts/{attempt_id}/auto-grade` | `auto_grade_endpoint` |
| POST | `/api/v1/attempts/{attempt_id}/finalise` | `finalise_attempt_endpoint` |
| GET | `/api/v1/attempts/{attempt_id}/questions` | `attempt_questions_endpoint` |
| POST | `/api/v1/attempts/{attempt_id}/responses` | `submit_response_endpoint` |
| PATCH | `/api/v1/attempts/{attempt_id}/responses/{response_id}` | `update_response_endpoint` |
| GET | `/api/v1/attempts/{attempt_id}/status` | `attempt_status_endpoint` |
| POST | `/api/v1/attempts/{attempt_id}/submit` | `submit_attempt_endpoint` |

### `auth`

| Method | Path | Handler |
| --- | --- | --- |
| POST | `/api/v1/auth/2fa/disable` | `two_factor_disable` |
| POST | `/api/v1/auth/2fa/enable-email` | `two_factor_enable_email` |
| POST | `/api/v1/auth/2fa/enable-sms` | `two_factor_enable_sms` |
| POST | `/api/v1/auth/2fa/resend-challenge` | `two_factor_resend` |
| POST | `/api/v1/auth/2fa/setup` | `two_factor_setup_totp` |
| GET | `/api/v1/auth/2fa/status` | `two_factor_status` |
| POST | `/api/v1/auth/2fa/verify-login` | `two_factor_verify_login` |
| POST | `/api/v1/auth/2fa/verify-setup` | `two_factor_verify_setup` |
| POST | `/api/v1/auth/change-password` | `change_password` |
| POST | `/api/v1/auth/deactivate` | `deactivate_account` |
| POST | `/api/v1/auth/forgot-password` | `forgot_password` |
| POST | `/api/v1/auth/invitations/accept` | `accept_admin_invitation` |
| POST | `/api/v1/auth/login` | `login` |
| POST | `/api/v1/auth/logout` | `logout` |
| GET | `/api/v1/auth/me` | `me` |
| PATCH | `/api/v1/auth/me` | `update_me` |
| GET | `/api/v1/auth/me/roles` | `my_roles` |
| GET | `/api/v1/auth/notification-preferences` | `get_notification_preferences` |
| PATCH | `/api/v1/auth/notification-preferences` | `update_notification_preferences` |
| GET | `/api/v1/auth/pending-approvals` | `get_pending_approvals` |
| POST | `/api/v1/auth/pending-approvals/{user_id}` | `approve_or_reject` |
| POST | `/api/v1/auth/reactivate` | `reactivate_account` |
| POST | `/api/v1/auth/reactivate/{email}` | `reactivate_account_by_email` |
| POST | `/api/v1/auth/register/alumni` | `register_alumni_endpoint` |
| POST | `/api/v1/auth/register/external` | `register_external_endpoint` |
| POST | `/api/v1/auth/register/investor` | `register_investor_endpoint` |
| POST | `/api/v1/auth/register/lecturer` | `register_lecturer_endpoint` |
| POST | `/api/v1/auth/register/mentor` | `register_mentor_endpoint` |
| POST | `/api/v1/auth/register/organization` | `register_organization_endpoint` |
| POST | `/api/v1/auth/register/specialist` | `register_specialist_endpoint` |
| POST | `/api/v1/auth/register/student` | `register_student_endpoint` |
| GET | `/api/v1/auth/registered-external-users` | `get_registered_external_users` |
| POST | `/api/v1/auth/resend-otp` | `resend_otp` |
| POST | `/api/v1/auth/reset-password` | `reset_password` |
| POST | `/api/v1/auth/send-phone-otp` | `send_phone_otp` |
| DELETE | `/api/v1/auth/sessions` | `logout_all_devices` |
| GET | `/api/v1/auth/sessions` | `get_my_sessions` |
| DELETE | `/api/v1/auth/sessions/{session_id}` | `delete_session` |
| POST | `/api/v1/auth/step-up` | `step_up` |
| POST | `/api/v1/auth/verify-email` | `verify_email` |
| POST | `/api/v1/auth/verify-phone` | `verify_phone` |

### `awards`

| Method | Path | Handler |
| --- | --- | --- |
| GET | `/api/v1/awards` | `award_history` |
| POST | `/api/v1/awards` | `issue_award` |
| GET | `/api/v1/awards/verify/{code}` | `verify_award` |
| POST | `/api/v1/awards/{award_id}/revoke` | `revoke_award` |

### `blocks`

| Method | Path | Handler |
| --- | --- | --- |
| GET | `/api/v1/blocks` | `list_my_blocks` |
| POST | `/api/v1/blocks` | `create_block` |
| DELETE | `/api/v1/blocks/{blocked_id}` | `remove_block` |

### `break-glass`

| Method | Path | Handler |
| --- | --- | --- |
| POST | `/api/v1/break-glass/regenerate` | `break_glass_regenerate` |
| DELETE | `/api/v1/break-glass/session` | `break_glass_revoke` |
| POST | `/api/v1/break-glass/setup` | `setup_break_glass` |
| GET | `/api/v1/break-glass/status` | `break_glass_status` |
| POST | `/api/v1/break-glass/unlock` | `break_glass_unlock` |

### `cascade`

| Method | Path | Handler |
| --- | --- | --- |
| GET | `/api/v1/cascade/check/county/{county_id}` | `check_county` |
| GET | `/api/v1/cascade/check/institution/{institution_id}` | `check_institution` |
| GET | `/api/v1/cascade/check/school/{school_id}` | `check_school` |
| GET | `/api/v1/cascade/events` | `get_trigger_events` |
| POST | `/api/v1/cascade/process-queued/{parent_election_id}` | `post_process_queued` |
| POST | `/api/v1/cascade/sweep` | `post_sweep` |
| POST | `/api/v1/cascade/trigger/county/{county_id}` | `post_trigger_county` |
| POST | `/api/v1/cascade/trigger/institution/{institution_id}` | `post_trigger_institution` |
| POST | `/api/v1/cascade/trigger/school/{school_id}` | `post_trigger_school` |

### `challenge-experts`

| Method | Path | Handler |
| --- | --- | --- |
| POST | `/api/v1/challenge-experts/{expert_id}/respond` | `respond_expert` |

### `challenge-submissions`

| Method | Path | Handler |
| --- | --- | --- |
| POST | `/api/v1/challenge-submissions/{submission_id}/reviews` | `submit_expert_review` |

### `challenge-teams`

| Method | Path | Handler |
| --- | --- | --- |
| POST | `/api/v1/challenge-teams/{team_id}/join` | `join_challenge_team` |

### `challenges`

| Method | Path | Handler |
| --- | --- | --- |
| POST | `/api/v1/challenges` | `create_challenge` |
| PATCH | `/api/v1/challenges/{challenge_id}` | `configure_challenge` |
| POST | `/api/v1/challenges/{challenge_id}/aggregate` | `aggregate_scores` |
| POST | `/api/v1/challenges/{challenge_id}/experts` | `invite_expert` |
| POST | `/api/v1/challenges/{challenge_id}/publish` | `publish_challenge` |
| POST | `/api/v1/challenges/{challenge_id}/register` | `register_challenge` |
| POST | `/api/v1/challenges/{challenge_id}/submissions` | `challenge_submit` |
| POST | `/api/v1/challenges/{challenge_id}/teams` | `create_challenge_team` |

### `classes`

| Method | Path | Handler |
| --- | --- | --- |
| GET | `/api/v1/classes` | `list_classes` |
| POST | `/api/v1/classes` | `create_class` |
| GET | `/api/v1/classes/consents/me` | `my_consents` |
| GET | `/api/v1/classes/{class_id}` | `get_class` |
| GET | `/api/v1/classes/{class_id}/attendance` | `list_class_attendance` |
| GET | `/api/v1/classes/{class_id}/attendance/view` | `lecturer_attendance_view` |
| POST | `/api/v1/classes/{class_id}/cancel` | `cancel_class` |
| GET | `/api/v1/classes/{class_id}/conflicts` | `list_conflicts` |
| POST | `/api/v1/classes/{class_id}/consent` | `share_consent` |
| POST | `/api/v1/classes/{class_id}/consent/revoke` | `revoke_consent` |
| POST | `/api/v1/classes/{class_id}/join` | `join_class` |
| POST | `/api/v1/classes/{class_id}/leave` | `leave_class` |
| PATCH | `/api/v1/classes/{class_id}/reschedule` | `reschedule_class` |

### `clubs`

| Method | Path | Handler |
| --- | --- | --- |
| GET | `/api/v1/clubs` | `get_clubs` |
| POST | `/api/v1/clubs` | `post_club` |
| POST | `/api/v1/clubs/admin/mark-graduate/{user_id}` | `post_mark_graduate` |
| POST | `/api/v1/clubs/milestones/reports/{report_id}/close` | `post_close_report` |
| POST | `/api/v1/clubs/milestones/reports/{report_id}/forward-to-regional` | `post_forward_to_regional` |
| POST | `/api/v1/clubs/milestones/reports/{report_id}/institution-review` | `post_institution_review` |
| POST | `/api/v1/clubs/positions/proposals/{proposal_id}/vote` | `post_vote_on_position_proposal` |
| GET | `/api/v1/clubs/regional/pending` | `get_regional_pending_clubs` |
| POST | `/api/v1/clubs/revival-petitions/{petition_id}/review` | `post_review_revival_petition` |
| GET | `/api/v1/clubs/{club_id}` | `get_one_club` |
| PATCH | `/api/v1/clubs/{club_id}` | `patch_club` |
| GET | `/api/v1/clubs/{club_id}/approval-events` | `get_approval_events` |
| GET | `/api/v1/clubs/{club_id}/cycles` | `get_cycles` |
| POST | `/api/v1/clubs/{club_id}/cycles` | `post_initiate_cycle` |
| GET | `/api/v1/clubs/{club_id}/cycles/{cycle_id}/candidates` | `get_cycle_candidates` |
| POST | `/api/v1/clubs/{club_id}/cycles/{cycle_id}/candidates` | `post_register_candidate` |
| POST | `/api/v1/clubs/{club_id}/cycles/{cycle_id}/fee` | `post_record_election_fee` |
| POST | `/api/v1/clubs/{club_id}/cycles/{cycle_id}/open-voting` | `post_open_voting` |
| POST | `/api/v1/clubs/{club_id}/cycles/{cycle_id}/tally` | `post_tally_cycle` |
| POST | `/api/v1/clubs/{club_id}/cycles/{cycle_id}/vote` | `post_cast_vote` |
| GET | `/api/v1/clubs/{club_id}/dissolution-events` | `get_dissolution_events` |
| POST | `/api/v1/clubs/{club_id}/dissolve` | `post_dissolve_club` |
| POST | `/api/v1/clubs/{club_id}/handle-recovery` | `post_handle_recovery` |
| POST | `/api/v1/clubs/{club_id}/institution-rep/approve` | `post_institution_rep_approve` |
| POST | `/api/v1/clubs/{club_id}/institution-rep/reject` | `post_institution_rep_reject` |
| POST | `/api/v1/clubs/{club_id}/join` | `post_join_public` |
| POST | `/api/v1/clubs/{club_id}/leave` | `post_leave_club` |
| GET | `/api/v1/clubs/{club_id}/members` | `get_club_members` |
| DELETE | `/api/v1/clubs/{club_id}/members/{target_user_id}` | `delete_member` |
| POST | `/api/v1/clubs/{club_id}/memberships/{membership_id}/approve` | `post_approve_join` |
| POST | `/api/v1/clubs/{club_id}/memberships/{membership_id}/reject` | `post_reject_join` |
| GET | `/api/v1/clubs/{club_id}/milestones` | `get_milestones` |
| POST | `/api/v1/clubs/{club_id}/milestones` | `post_declare_milestone` |
| GET | `/api/v1/clubs/{club_id}/milestones/reports` | `get_milestone_reports` |
| PATCH | `/api/v1/clubs/{club_id}/milestones/{milestone_id}` | `patch_milestone` |
| POST | `/api/v1/clubs/{club_id}/milestones/{milestone_id}/reports` | `post_submit_milestone_report` |
| GET | `/api/v1/clubs/{club_id}/positions` | `get_positions` |
| POST | `/api/v1/clubs/{club_id}/positions/founder-add` | `post_founder_add_position` |
| GET | `/api/v1/clubs/{club_id}/positions/proposals` | `get_position_proposals` |
| POST | `/api/v1/clubs/{club_id}/positions/propose-custom` | `post_propose_custom_position` |
| POST | `/api/v1/clubs/{club_id}/positions/propose-retirement` | `post_propose_retirement` |
| POST | `/api/v1/clubs/{club_id}/promote-to-county` | `post_promote_to_county` |
| POST | `/api/v1/clubs/{club_id}/publish-positions` | `post_publish_positions` |
| POST | `/api/v1/clubs/{club_id}/regional-rep/approve` | `post_regional_rep_approve` |
| POST | `/api/v1/clubs/{club_id}/regional-rep/reject` | `post_regional_rep_reject` |
| POST | `/api/v1/clubs/{club_id}/remove-founder` | `post_remove_founder` |
| POST | `/api/v1/clubs/{club_id}/request-join` | `post_request_private_join` |
| GET | `/api/v1/clubs/{club_id}/revival-petitions` | `get_revival_petitions` |
| POST | `/api/v1/clubs/{club_id}/revival-petitions` | `post_file_revival_petition` |

### `combinations`

| Method | Path | Handler |
| --- | --- | --- |
| GET | `/api/v1/combinations` | `get_combinations` |
| POST | `/api/v1/combinations` | `post_combination` |
| GET | `/api/v1/combinations/{combination_id}` | `get_one_combination` |
| PATCH | `/api/v1/combinations/{combination_id}` | `patch_combination` |
| POST | `/api/v1/combinations/{combination_id}/deactivate` | `post_combination_deactivate` |
| POST | `/api/v1/combinations/{combination_id}/reactivate` | `post_combination_reactivate` |

### `communities`

| Method | Path | Handler |
| --- | --- | --- |
| GET | `/api/v1/communities` | `get_my_communities` |
| GET | `/api/v1/communities/admin/all` | `admin_list_all_communities` |
| POST | `/api/v1/communities/admin/{community_id}/archive` | `admin_archive_community` |
| DELETE | `/api/v1/communities/messages/{message_id}` | `delete_my_message` |
| POST | `/api/v1/communities/messages/{message_id}/hide` | `post_hide_message` |
| POST | `/api/v1/communities/messages/{message_id}/mod-delete` | `post_mod_delete_message` |
| POST | `/api/v1/communities/messages/{message_id}/report` | `post_report_message` |
| POST | `/api/v1/communities/reports/{report_id}/review` | `post_review_report` |
| GET | `/api/v1/communities/{community_id}` | `get_one_community` |
| POST | `/api/v1/communities/{community_id}/leave` | `post_leave_community` |
| POST | `/api/v1/communities/{community_id}/members/{target_user_id}/ban` | `post_ban_member` |
| POST | `/api/v1/communities/{community_id}/members/{target_user_id}/mute` | `post_mute_member` |
| POST | `/api/v1/communities/{community_id}/members/{target_user_id}/unban` | `post_unban_member` |
| POST | `/api/v1/communities/{community_id}/members/{target_user_id}/unmute` | `post_unmute_member` |
| GET | `/api/v1/communities/{community_id}/messages` | `get_community_messages` |
| POST | `/api/v1/communities/{community_id}/messages` | `post_community_message` |
| POST | `/api/v1/communities/{community_id}/rejoin` | `post_rejoin_community` |
| GET | `/api/v1/communities/{community_id}/stats` | `get_community_stats` |

### `conversation-requests`

| Method | Path | Handler |
| --- | --- | --- |
| POST | `/api/v1/conversation-requests` | `create_conversation_request` |
| GET | `/api/v1/conversation-requests/incoming` | `list_incoming_requests` |
| GET | `/api/v1/conversation-requests/outgoing` | `list_outgoing_requests` |
| GET | `/api/v1/conversation-requests/{request_id}` | `get_conversation_request` |
| POST | `/api/v1/conversation-requests/{request_id}/accept` | `accept_conversation_request` |
| POST | `/api/v1/conversation-requests/{request_id}/reject` | `reject_conversation_request` |
| POST | `/api/v1/conversation-requests/{request_id}/withdraw` | `withdraw_conversation_request` |

### `conversations`

| Method | Path | Handler |
| --- | --- | --- |
| GET | `/api/v1/conversations` | `list_conversations` |
| GET | `/api/v1/conversations/{conversation_id}` | `get_conversation` |
| PATCH | `/api/v1/conversations/{conversation_id}` | `update_conversation_state` |
| GET | `/api/v1/conversations/{conversation_id}/messages` | `list_messages` |
| POST | `/api/v1/conversations/{conversation_id}/messages` | `send_message` |
| POST | `/api/v1/conversations/{conversation_id}/read` | `mark_conversation_read` |

### `elections`

| Method | Path | Handler |
| --- | --- | --- |
| GET | `/api/v1/elections` | `get_elections` |
| POST | `/api/v1/elections` | `post_election` |
| GET | `/api/v1/elections/eligibility/{level}/{constituency_id}` | `get_election_eligibility` |
| GET | `/api/v1/elections/{election_id}` | `get_election_detail` |
| GET | `/api/v1/elections/{election_id}/appeals` | `get_appeals` |
| POST | `/api/v1/elections/{election_id}/appeals` | `post_appeal` |
| POST | `/api/v1/elections/{election_id}/appeals/{appeal_id}/committee` | `post_appeal_committee` |
| POST | `/api/v1/elections/{election_id}/appeals/{appeal_id}/hearing` | `post_appeal_hearing` |
| POST | `/api/v1/elections/{election_id}/appeals/{appeal_id}/verdict` | `post_appeal_verdict` |
| GET | `/api/v1/elections/{election_id}/audit` | `get_audit` |
| GET | `/api/v1/elections/{election_id}/candidates` | `get_candidates` |
| POST | `/api/v1/elections/{election_id}/candidates` | `post_candidate` |
| POST | `/api/v1/elections/{election_id}/candidates/{candidate_id}/approve` | `post_approve_candidate` |
| POST | `/api/v1/elections/{election_id}/candidates/{candidate_id}/fee` | `post_candidate_fee` |
| GET | `/api/v1/elections/{election_id}/candidates/{candidate_id}/status` | `get_candidate_status` |
| POST | `/api/v1/elections/{election_id}/candidates/{candidate_id}/withdraw` | `post_withdraw_candidate` |
| POST | `/api/v1/elections/{election_id}/close-voting` | `post_close_voting` |
| GET | `/api/v1/elections/{election_id}/dashboard` | `get_dashboard` |
| POST | `/api/v1/elections/{election_id}/declare-result` | `post_declare_result` |
| GET | `/api/v1/elections/{election_id}/disputes` | `get_disputes` |
| POST | `/api/v1/elections/{election_id}/disputes` | `post_dispute` |
| POST | `/api/v1/elections/{election_id}/disputes/{dispute_id}/assign` | `post_assign_dispute` |
| POST | `/api/v1/elections/{election_id}/disputes/{dispute_id}/hearing` | `post_dispute_hearing` |
| POST | `/api/v1/elections/{election_id}/disputes/{dispute_id}/verdict` | `post_dispute_verdict` |
| POST | `/api/v1/elections/{election_id}/finalize-ballot` | `post_finalize_ballot` |
| POST | `/api/v1/elections/{election_id}/freeze-roll` | `post_freeze_roll` |
| POST | `/api/v1/elections/{election_id}/grant-dashboard` | `post_grant_dashboard` |
| GET | `/api/v1/elections/{election_id}/no-payer-events` | `get_no_payer_events` |
| POST | `/api/v1/elections/{election_id}/no-payer-fallback` | `post_no_payer_fallback` |
| POST | `/api/v1/elections/{election_id}/positions/{position_id}/tally` | `post_tally_one` |
| POST | `/api/v1/elections/{election_id}/provision` | `post_provision` |
| POST | `/api/v1/elections/{election_id}/reschedule` | `post_reschedule` |
| POST | `/api/v1/elections/{election_id}/reschedule/{reschedule_id}/approve` | `post_approve_reschedule` |
| GET | `/api/v1/elections/{election_id}/reschedules` | `get_reschedules` |
| GET | `/api/v1/elections/{election_id}/results` | `get_results` |
| GET | `/api/v1/elections/{election_id}/roll` | `get_roll` |
| POST | `/api/v1/elections/{election_id}/runoff` | `post_runoff` |
| POST | `/api/v1/elections/{election_id}/schedule` | `post_schedule` |
| POST | `/api/v1/elections/{election_id}/stream/end-and-suspense` | `post_stream_end` |
| POST | `/api/v1/elections/{election_id}/stream/start` | `post_stream_start` |
| POST | `/api/v1/elections/{election_id}/tally` | `post_tally` |
| POST | `/api/v1/elections/{election_id}/transition` | `post_transition` |
| POST | `/api/v1/elections/{election_id}/vote` | `post_vote` |

### `eligibility-rules`

| Method | Path | Handler |
| --- | --- | --- |
| DELETE | `/api/v1/eligibility-rules/{rule_id}` | `delete_eligibility_rule` |

### `engagement-requests`

| Method | Path | Handler |
| --- | --- | --- |
| POST | `/api/v1/engagement-requests/system/expire` | `expire_requests` |
| POST | `/api/v1/engagement-requests/{request_id}/relationship` | `create_relationship` |
| POST | `/api/v1/engagement-requests/{request_id}/review` | `review_request` |

### `events`

| Method | Path | Handler |
| --- | --- | --- |
| GET | `/api/v1/events` | `list_events` |
| POST | `/api/v1/events` | `create_event` |
| POST | `/api/v1/events/expire-stale` | `expire_stale` |
| GET | `/api/v1/events/mine` | `list_my_events` |
| GET | `/api/v1/events/pending-approval` | `list_pending_approval` |
| GET | `/api/v1/events/{event_id}` | `get_event` |
| PATCH | `/api/v1/events/{event_id}` | `update_event` |
| GET | `/api/v1/events/{event_id}/analytics` | `event_analytics` |
| GET | `/api/v1/events/{event_id}/approval` | `get_event_approval` |
| POST | `/api/v1/events/{event_id}/approval` | `decide_approval` |
| GET | `/api/v1/events/{event_id}/attendance` | `list_event_attendance` |
| GET | `/api/v1/events/{event_id}/attendance/me` | `my_attendance` |
| POST | `/api/v1/events/{event_id}/cancel` | `cancel_event` |
| POST | `/api/v1/events/{event_id}/conference` | `mark_conference` |
| GET | `/api/v1/events/{event_id}/eligibility-rules` | `list_eligibility_rules` |
| POST | `/api/v1/events/{event_id}/eligibility-rules` | `create_eligibility_rule` |
| GET | `/api/v1/events/{event_id}/eligibility/audience` | `eligibility_audience` |
| GET | `/api/v1/events/{event_id}/eligibility/me` | `evaluate_my_eligibility` |
| GET | `/api/v1/events/{event_id}/history` | `get_event_history` |
| GET | `/api/v1/events/{event_id}/hosting-charges` | `list_hosting_charges` |
| POST | `/api/v1/events/{event_id}/join` | `join_event` |
| GET | `/api/v1/events/{event_id}/messages` | `list_participant_messages` |
| POST | `/api/v1/events/{event_id}/messages` | `send_participant_message` |
| GET | `/api/v1/events/{event_id}/polls` | `list_polls` |
| POST | `/api/v1/events/{event_id}/polls` | `create_poll` |
| GET | `/api/v1/events/{event_id}/programme` | `conference_programme` |
| GET | `/api/v1/events/{event_id}/questions` | `list_questions` |
| POST | `/api/v1/events/{event_id}/questions` | `create_question` |
| POST | `/api/v1/events/{event_id}/recording-consent` | `grant_recording_consent` |
| POST | `/api/v1/events/{event_id}/recording-consent/revoke` | `revoke_recording_consent` |
| GET | `/api/v1/events/{event_id}/recording-governance` | `recording_governance` |
| GET | `/api/v1/events/{event_id}/recordings` | `list_recordings` |
| GET | `/api/v1/events/{event_id}/region-approvals` | `list_region_approvals` |
| POST | `/api/v1/events/{event_id}/region-approvals/{region_id}` | `decide_region_approval` |
| GET | `/api/v1/events/{event_id}/reminders` | `list_event_reminders` |
| POST | `/api/v1/events/{event_id}/reminders/schedule` | `schedule_reminders` |
| POST | `/api/v1/events/{event_id}/resubmit` | `resubmit_event` |
| POST | `/api/v1/events/{event_id}/sessions` | `add_conference_session` |
| POST | `/api/v1/events/{event_id}/withdraw` | `withdraw_submission` |

### `external`

| Method | Path | Handler |
| --- | --- | --- |
| GET | `/api/v1/external/consent` | `consent_records` |
| POST | `/api/v1/external/consent` | `record_consent` |
| POST | `/api/v1/external/consent/withdraw` | `withdraw_consent` |
| POST | `/api/v1/external/engagement-requests` | `create_request` |
| POST | `/api/v1/external/engagement-requests/{request_id}/withdraw` | `withdraw_request` |
| GET | `/api/v1/external/me` | `my_profile` |
| PATCH | `/api/v1/external/me` | `update_my_profile` |
| GET | `/api/v1/external/me/dashboard` | `dashboard` |
| POST | `/api/v1/external/me/verification` | `submit_verification` |
| POST | `/api/v1/external/opportunities` | `create_opportunity` |
| POST | `/api/v1/external/register` | `register` |
| POST | `/api/v1/external/system/expire-reverifications` | `expire_reverifications` |
| GET | `/api/v1/external/{external_user_id}/capabilities` | `capabilities` |
| POST | `/api/v1/external/{external_user_id}/email-verified` | `email_verified` |
| POST | `/api/v1/external/{external_user_id}/request-reverification` | `trigger_reverification` |
| POST | `/api/v1/external/{external_user_id}/review` | `review_verification` |

### `external-abuse-signals`

| Method | Path | Handler |
| --- | --- | --- |
| POST | `/api/v1/external-abuse-signals/{signal_id}/respond` | `respond_to_signal` |

### `external-moderation`

| Method | Path | Handler |
| --- | --- | --- |
| GET | `/api/v1/external-moderation` | `moderation_queue` |
| POST | `/api/v1/external-moderation` | `apply_moderation` |
| POST | `/api/v1/external-moderation/{action_id}/appeal` | `appeal_moderation` |

### `external-moderation-appeals`

| Method | Path | Handler |
| --- | --- | --- |
| POST | `/api/v1/external-moderation-appeals/{appeal_id}/decide` | `decide_moderation_appeal` |

### `external-relationships`

| Method | Path | Handler |
| --- | --- | --- |
| GET | `/api/v1/external-relationships` | `list_relationships` |
| GET | `/api/v1/external-relationships/{relationship_id}/audit` | `relay_audit` |
| GET | `/api/v1/external-relationships/{relationship_id}/messages` | `list_relay_messages` |
| POST | `/api/v1/external-relationships/{relationship_id}/messages` | `relay_message` |
| POST | `/api/v1/external-relationships/{relationship_id}/renew` | `renew_relationship` |
| POST | `/api/v1/external-relationships/{relationship_id}/suspend` | `suspend_relationship` |
| POST | `/api/v1/external-relationships/{relationship_id}/terminate` | `terminate_relationship` |

### `files`

| Method | Path | Handler |
| --- | --- | --- |
| GET | `/api/v1/files` | `list_files` |
| POST | `/api/v1/files` | `create_shared_file` |
| DELETE | `/api/v1/files/{file_id}` | `delete_file` |
| GET | `/api/v1/files/{file_id}` | `get_file` |
| PATCH | `/api/v1/files/{file_id}` | `update_file` |
| POST | `/api/v1/files/{file_id}/scan-result` | `record_scan_result` |
| GET | `/api/v1/files/{file_id}/versions` | `list_versions` |

### `financial`

| Method | Path | Handler |
| --- | --- | --- |
| GET | `/api/v1/financial/analytics/payments` | `get_payment_analytics` |
| GET | `/api/v1/financial/analytics/revenue` | `get_revenue_analytics` |
| GET | `/api/v1/financial/analytics/subscriptions` | `get_subscription_analytics` |
| GET | `/api/v1/financial/audit` | `get_audit_log` |
| POST | `/api/v1/financial/fees/club-election` | `post_fee_club_election` |
| POST | `/api/v1/financial/fees/club-promotion` | `post_fee_club_promotion` |
| POST | `/api/v1/financial/fees/event-advertisement` | `post_fee_event_ad` |
| POST | `/api/v1/financial/fees/group-exit` | `post_fee_group_exit` |
| POST | `/api/v1/financial/fees/nomination` | `post_fee_nomination` |
| POST | `/api/v1/financial/fees/transfer` | `post_fee_transfer` |
| POST | `/api/v1/financial/fees/vacancy` | `post_fee_vacancy` |
| GET | `/api/v1/financial/invoices` | `get_invoices` |
| GET | `/api/v1/financial/invoices/{invoice_id}` | `get_one_invoice` |
| GET | `/api/v1/financial/notifications` | `get_notifications` |
| POST | `/api/v1/financial/notifications/deliver-due` | `post_deliver_due` |
| GET | `/api/v1/financial/receipts` | `get_receipts` |
| GET | `/api/v1/financial/receipts/{receipt_id}` | `get_one_receipt` |
| GET | `/api/v1/financial/reconciliation/batches` | `get_reconciliation_batches` |
| POST | `/api/v1/financial/reconciliation/batches` | `post_reconciliation_batch` |
| GET | `/api/v1/financial/reconciliation/batches/{batch_id}` | `get_one_reconciliation_batch` |
| GET | `/api/v1/financial/refunds` | `get_all_refunds` |
| POST | `/api/v1/financial/refunds` | `post_refund_request` |
| POST | `/api/v1/financial/refunds/admin-override` | `post_admin_override` |
| GET | `/api/v1/financial/refunds/me` | `get_my_refunds` |
| POST | `/api/v1/financial/refunds/{refund_id}/hold` | `post_hold_refund` |
| POST | `/api/v1/financial/refunds/{refund_id}/release` | `post_release_refund` |
| POST | `/api/v1/financial/refunds/{refund_id}/review` | `post_review_refund` |
| GET | `/api/v1/financial/subscriptions/due-for-renewal` | `get_due_for_renewal` |
| GET | `/api/v1/financial/subscriptions/me` | `get_my_subscription` |
| POST | `/api/v1/financial/subscriptions/me/cancel` | `post_cancel_subscription` |
| POST | `/api/v1/financial/subscriptions/me/subscribe` | `post_subscribe` |
| GET | `/api/v1/financial/subscriptions/{subscription_id}` | `get_one_subscription` |
| POST | `/api/v1/financial/subscriptions/{subscription_id}/pay` | `post_subscription_payment` |
| GET | `/api/v1/financial/transactions` | `get_transactions` |
| POST | `/api/v1/financial/transactions` | `post_transaction` |
| GET | `/api/v1/financial/transactions/by-reference/{reference}` | `get_transaction_by_reference` |
| GET | `/api/v1/financial/transactions/{transaction_id}` | `get_one_transaction` |

### `forums`

| Method | Path | Handler |
| --- | --- | --- |
| GET | `/api/v1/forums` | `list_forums` |
| POST | `/api/v1/forums` | `create_forum` |
| GET | `/api/v1/forums/by-slug/{slug}` | `get_forum_by_slug` |
| GET | `/api/v1/forums/{forum_id}` | `get_forum` |
| PATCH | `/api/v1/forums/{forum_id}` | `update_forum` |
| GET | `/api/v1/forums/{forum_id}/approval` | `get_approval_request` |
| POST | `/api/v1/forums/{forum_id}/approval` | `decide_approval` |
| POST | `/api/v1/forums/{forum_id}/join` | `join_forum` |
| POST | `/api/v1/forums/{forum_id}/leave` | `leave_forum` |
| GET | `/api/v1/forums/{forum_id}/participants` | `list_participants` |
| GET | `/api/v1/forums/{forum_id}/topics` | `list_topics` |
| POST | `/api/v1/forums/{forum_id}/topics` | `create_topic` |

### `group-mentorships`

| Method | Path | Handler |
| --- | --- | --- |
| GET | `/api/v1/group-mentorships` | `list_group_mentorships` |
| POST | `/api/v1/group-mentorships` | `request_group_mentorship` |
| POST | `/api/v1/group-mentorships/{engagement_id}/conclude` | `conclude_group` |
| POST | `/api/v1/group-mentorships/{engagement_id}/consent` | `member_consent` |
| POST | `/api/v1/group-mentorships/{engagement_id}/extension` | `request_extension` |
| POST | `/api/v1/group-mentorships/{engagement_id}/no-show` | `report_no_show` |
| POST | `/api/v1/group-mentorships/{engagement_id}/respond` | `respond_group` |
| POST | `/api/v1/group-mentorships/{engagement_id}/start` | `start_group` |

### `group-transfers`

| Method | Path | Handler |
| --- | --- | --- |
| GET | `/api/v1/group-transfers` | `get_transfers` |
| POST | `/api/v1/group-transfers` | `post_transfer` |
| GET | `/api/v1/group-transfers/{transfer_id}` | `get_one_transfer` |
| POST | `/api/v1/group-transfers/{transfer_id}/fee` | `post_transfer_fee` |
| POST | `/api/v1/group-transfers/{transfer_id}/review` | `post_transfer_review` |

### `groups`

| Method | Path | Handler |
| --- | --- | --- |
| GET | `/api/v1/groups` | `get_groups` |
| POST | `/api/v1/groups` | `post_group` |
| GET | `/api/v1/groups/g/{slug}` | `preview_slug` |
| POST | `/api/v1/groups/g/{slug}/request` | `submit_request_via_slug` |
| GET | `/api/v1/groups/invite/{token}` | `preview_invite` |
| POST | `/api/v1/groups/invite/{token}/request` | `submit_request_via_token` |
| POST | `/api/v1/groups/join-requests/{request_id}/approve` | `approve_request` |
| POST | `/api/v1/groups/join-requests/{request_id}/reject` | `reject_request` |
| POST | `/api/v1/groups/join-requests/{request_id}/withdraw` | `withdraw_request` |
| DELETE | `/api/v1/groups/officials/{official_id}` | `delete_official` |
| POST | `/api/v1/groups/timetables/{timetable_id}/entries` | `post_timetable_entries` |
| GET | `/api/v1/groups/{group_id}` | `get_one_group` |
| PATCH | `/api/v1/groups/{group_id}` | `patch_group` |
| GET | `/api/v1/groups/{group_id}/activities` | `get_activities` |
| POST | `/api/v1/groups/{group_id}/activities` | `post_activity` |
| GET | `/api/v1/groups/{group_id}/announcements` | `get_announcements` |
| POST | `/api/v1/groups/{group_id}/announcements` | `post_announcement` |
| POST | `/api/v1/groups/{group_id}/curate-units` | `post_curate_units` |
| GET | `/api/v1/groups/{group_id}/eligibility` | `get_eligibility` |
| GET | `/api/v1/groups/{group_id}/join-requests` | `get_join_requests` |
| GET | `/api/v1/groups/{group_id}/meetings` | `get_meetings` |
| POST | `/api/v1/groups/{group_id}/meetings` | `post_meeting` |
| GET | `/api/v1/groups/{group_id}/members` | `get_members` |
| POST | `/api/v1/groups/{group_id}/members/join` | `post_join_group` |
| DELETE | `/api/v1/groups/{group_id}/members/me` | `delete_my_membership` |
| PATCH | `/api/v1/groups/{group_id}/members/{target_user_id}` | `patch_member` |
| GET | `/api/v1/groups/{group_id}/officials` | `get_officials` |
| POST | `/api/v1/groups/{group_id}/officials` | `post_official` |
| POST | `/api/v1/groups/{group_id}/rotate-invite` | `post_rotate_invite` |
| POST | `/api/v1/groups/{group_id}/rotate-slug` | `post_rotate_slug` |
| GET | `/api/v1/groups/{group_id}/subscription` | `get_subscription` |
| GET | `/api/v1/groups/{group_id}/subscription/calculate` | `calculate_subscription` |
| POST | `/api/v1/groups/{group_id}/subscription/renew` | `renew_subscription` |
| GET | `/api/v1/groups/{group_id}/timetables` | `get_timetables` |
| POST | `/api/v1/groups/{group_id}/timetables` | `post_timetable` |
| GET | `/api/v1/groups/{group_id}/units` | `get_group_units` |
| POST | `/api/v1/groups/{group_id}/uploads` | `create_upload` |

### `hosting`

| Method | Path | Handler |
| --- | --- | --- |
| GET | `/api/v1/hosting/quote` | `hosting_quote` |

### `impeachments`

| Method | Path | Handler |
| --- | --- | --- |
| GET | `/api/v1/impeachments` | `get_cases` |
| POST | `/api/v1/impeachments` | `post_case` |
| GET | `/api/v1/impeachments/{case_id}` | `get_one_case` |
| GET | `/api/v1/impeachments/{case_id}/committee` | `get_committee` |
| POST | `/api/v1/impeachments/{case_id}/committee` | `post_committee` |
| POST | `/api/v1/impeachments/{case_id}/disclosure/start` | `post_start_disclosure` |
| POST | `/api/v1/impeachments/{case_id}/finalize-removal` | `post_finalize_removal` |
| POST | `/api/v1/impeachments/{case_id}/hearing/schedule` | `post_schedule_sessions` |
| GET | `/api/v1/impeachments/{case_id}/hearing/sessions` | `get_sessions` |
| POST | `/api/v1/impeachments/{case_id}/hearing/sessions/{number}/complete` | `post_complete_session` |
| POST | `/api/v1/impeachments/{case_id}/hearing/sessions/{number}/minutes` | `post_session_minutes` |
| POST | `/api/v1/impeachments/{case_id}/hearing/sessions/{number}/start` | `post_start_session` |
| GET | `/api/v1/impeachments/{case_id}/petition` | `get_petition_status` |
| POST | `/api/v1/impeachments/{case_id}/petition/sign` | `post_petition_sign` |
| POST | `/api/v1/impeachments/{case_id}/reconciliation` | `post_reconciliation` |
| POST | `/api/v1/impeachments/{case_id}/replacement-election` | `post_replacement_election` |
| GET | `/api/v1/impeachments/{case_id}/verdict` | `get_verdict` |
| POST | `/api/v1/impeachments/{case_id}/verdict/close` | `post_close_verdict_voting` |
| POST | `/api/v1/impeachments/{case_id}/verdict/open` | `post_open_verdict_voting` |
| POST | `/api/v1/impeachments/{case_id}/verdict/vote` | `post_verdict_vote` |
| GET | `/api/v1/impeachments/{case_id}/verdict/voting-status` | `get_verdict_voting_status` |

### `incubation`

| Method | Path | Handler |
| --- | --- | --- |
| POST | `/api/v1/incubation/{referral_id}/milestone` | `update_incubation_milestone` |

### `institutions`

| Method | Path | Handler |
| --- | --- | --- |
| GET | `/api/v1/institutions/me/entitlement` | `my_entitlement` |
| GET | `/api/v1/institutions/{institution_id}/assessment-analytics` | `institution_analytics_endpoint` |
| GET | `/api/v1/institutions/{institution_id}/entitlement` | `read_entitlement` |
| DELETE | `/api/v1/institutions/{institution_id}/subscription` | `delete_subscription` |
| GET | `/api/v1/institutions/{institution_id}/subscription` | `read_subscription` |
| POST | `/api/v1/institutions/{institution_id}/subscription` | `create_subscription` |
| GET | `/api/v1/institutions/{institution_id}/subscriptions` | `read_subscription_history` |

### `lecturers`

| Method | Path | Handler |
| --- | --- | --- |
| GET | `/api/v1/lecturers/affiliations/pending` | `list_pending_affiliations` |
| POST | `/api/v1/lecturers/affiliations/{affiliation_id}/verify` | `verify_affiliation` |
| GET | `/api/v1/lecturers/me/affiliations` | `list_my_affiliations` |
| POST | `/api/v1/lecturers/me/affiliations` | `add_affiliation` |
| DELETE | `/api/v1/lecturers/me/affiliations/{affiliation_id}` | `end_affiliation` |

### `me`

| Method | Path | Handler |
| --- | --- | --- |
| GET | `/api/v1/me/appeals` | `my_appeals_endpoint` |
| GET | `/api/v1/me/assessments` | `list_my_assessments` |
| GET | `/api/v1/me/assessments/{assessment_id}/deep-link` | `my_assessment_deep_link` |
| GET | `/api/v1/me/assessments/{assessment_id}/summary` | `my_assessment_summary` |
| GET | `/api/v1/me/results` | `my_results_endpoint` |

### `meetings`

| Method | Path | Handler |
| --- | --- | --- |
| POST | `/api/v1/meetings` | `create_meeting` |

### `mentor-candidates`

| Method | Path | Handler |
| --- | --- | --- |
| POST | `/api/v1/mentor-candidates/identify` | `identify_candidates` |
| POST | `/api/v1/mentor-candidates/{candidate_id}/certification` | `open_certification` |
| POST | `/api/v1/mentor-candidates/{candidate_id}/conduct` | `sign_conduct` |
| POST | `/api/v1/mentor-candidates/{candidate_id}/experience` | `log_experience` |
| POST | `/api/v1/mentor-candidates/{candidate_id}/grant` | `grant_certification` |
| POST | `/api/v1/mentor-candidates/{candidate_id}/invite` | `invite_candidate` |
| POST | `/api/v1/mentor-candidates/{candidate_id}/panel-review` | `submit_panel_review` |
| GET | `/api/v1/mentor-candidates/{candidate_id}/progress` | `certification_progress` |
| POST | `/api/v1/mentor-candidates/{candidate_id}/respond` | `respond_invitation` |
| POST | `/api/v1/mentor-candidates/{candidate_id}/stages` | `sign_off_stage` |
| POST | `/api/v1/mentor-candidates/{candidate_id}/training` | `complete_training` |

### `mentor-evaluation-appeals`

| Method | Path | Handler |
| --- | --- | --- |
| POST | `/api/v1/mentor-evaluation-appeals/{appeal_id}/decide` | `decide_appeal` |

### `mentor-evaluations`

| Method | Path | Handler |
| --- | --- | --- |
| GET | `/api/v1/mentor-evaluations` | `list_evaluations` |
| POST | `/api/v1/mentor-evaluations/system/schedule` | `schedule_evaluations` |
| POST | `/api/v1/mentor-evaluations/{evaluation_id}/appeal` | `appeal_evaluation` |
| POST | `/api/v1/mentor-evaluations/{evaluation_id}/finalize` | `finalize_evaluation` |
| POST | `/api/v1/mentor-evaluations/{evaluation_id}/record` | `record_evaluation` |
| POST | `/api/v1/mentor-evaluations/{evaluation_id}/respond` | `respond_evaluation` |

### `mentor-match-requests`

| Method | Path | Handler |
| --- | --- | --- |
| POST | `/api/v1/mentor-match-requests` | `create_match_request` |
| POST | `/api/v1/mentor-match-requests/{request_id}/decide` | `decide_match` |
| GET | `/api/v1/mentor-match-requests/{request_id}/suggestions` | `suggestions` |

### `mentors`

| Method | Path | Handler |
| --- | --- | --- |
| GET | `/api/v1/mentors` | `browse_directory` |
| POST | `/api/v1/mentors/external` | `create_external_profile` |
| POST | `/api/v1/mentors/internal` | `create_internal_profile` |
| GET | `/api/v1/mentors/me/profile` | `my_mentor_profile` |
| POST | `/api/v1/mentors/system/maintenance` | `certification_maintenance` |
| GET | `/api/v1/mentors/{mentor_profile_id}` | `get_mentor` |
| PATCH | `/api/v1/mentors/{mentor_profile_id}` | `update_profile` |
| GET | `/api/v1/mentors/{mentor_profile_id}/ai-economy` | `mentor_ai_economy` |
| POST | `/api/v1/mentors/{mentor_profile_id}/approve` | `approve_external` |
| PUT | `/api/v1/mentors/{mentor_profile_id}/availability` | `set_availability` |
| POST | `/api/v1/mentors/{mentor_profile_id}/competency` | `set_competency` |
| POST | `/api/v1/mentors/{mentor_profile_id}/evaluations` | `trigger_evaluation` |
| GET | `/api/v1/mentors/{mentor_profile_id}/feedback-summary` | `feedback_summary` |
| POST | `/api/v1/mentors/{mentor_profile_id}/renew` | `renew` |
| POST | `/api/v1/mentors/{mentor_profile_id}/revoke` | `revoke` |
| POST | `/api/v1/mentors/{mentor_profile_id}/suspend` | `suspend` |

### `mentorship`

| Method | Path | Handler |
| --- | --- | --- |
| GET | `/api/v1/mentorship/access` | `mentee_access` |
| GET | `/api/v1/mentorship/analytics` | `analytics` |
| POST | `/api/v1/mentorship/investigations` | `open_investigation` |
| POST | `/api/v1/mentorship/investigations/{investigation_id}/access` | `access_content` |
| POST | `/api/v1/mentorship/investigations/{investigation_id}/resolve` | `resolve_investigation` |
| POST | `/api/v1/mentorship/moderation/report` | `report_misconduct` |

### `mentorship-feedback`

| Method | Path | Handler |
| --- | --- | --- |
| POST | `/api/v1/mentorship-feedback` | `submit_feedback` |

### `mentorship-goals`

| Method | Path | Handler |
| --- | --- | --- |
| GET | `/api/v1/mentorship-goals` | `list_goals` |
| POST | `/api/v1/mentorship-goals` | `propose_goal` |
| POST | `/api/v1/mentorship-goals/system/flag-overdue` | `flag_overdue` |
| POST | `/api/v1/mentorship-goals/{goal_id}/achieve` | `achieve_goal` |
| POST | `/api/v1/mentorship-goals/{goal_id}/confirm` | `confirm_goal` |
| POST | `/api/v1/mentorship-goals/{goal_id}/progress` | `update_progress` |

### `mentorship-milestones`

| Method | Path | Handler |
| --- | --- | --- |
| POST | `/api/v1/mentorship-milestones/{milestone_id}/complete` | `complete_milestone` |

### `mentorship-sessions`

| Method | Path | Handler |
| --- | --- | --- |
| GET | `/api/v1/mentorship-sessions` | `list_sessions` |
| POST | `/api/v1/mentorship-sessions` | `propose_session` |
| POST | `/api/v1/mentorship-sessions/{session_id}/cancel` | `cancel_session` |
| POST | `/api/v1/mentorship-sessions/{session_id}/complete` | `complete_session` |
| POST | `/api/v1/mentorship-sessions/{session_id}/conduct` | `conduct_session` |
| POST | `/api/v1/mentorship-sessions/{session_id}/confirm` | `confirm_session` |
| POST | `/api/v1/mentorship-sessions/{session_id}/missed` | `miss_session` |
| GET | `/api/v1/mentorship-sessions/{session_id}/notes` | `session_notes` |
| POST | `/api/v1/mentorship-sessions/{session_id}/reschedule` | `reschedule_session` |

### `mentorships`

| Method | Path | Handler |
| --- | --- | --- |
| GET | `/api/v1/mentorships` | `list_mentorships` |
| POST | `/api/v1/mentorships` | `request_mentorship` |
| DELETE | `/api/v1/mentorships/{relationship_id}/close` | `end_mentorship` |
| GET | `/api/v1/mentorships/{relationship_id}/feedback` | `list_feedback` |
| POST | `/api/v1/mentorships/{relationship_id}/respond` | `respond_mentorship` |
| POST | `/api/v1/mentorships/{relationship_id}/resume` | `resume_relationship` |
| POST | `/api/v1/mentorships/{relationship_id}/scope` | `change_scope` |
| POST | `/api/v1/mentorships/{relationship_id}/suspend` | `suspend_relationship` |
| POST | `/api/v1/mentorships/{relationship_id}/terminate` | `terminate` |

### `messages`

| Method | Path | Handler |
| --- | --- | --- |
| GET | `/api/v1/messages/me` | `my_participant_messages` |
| DELETE | `/api/v1/messages/{message_id}` | `delete_message` |
| PATCH | `/api/v1/messages/{message_id}` | `edit_message` |

### `notifications`

| Method | Path | Handler |
| --- | --- | --- |
| GET | `/api/v1/notifications` | `list_notifications` |
| GET | `/api/v1/notifications/count` | `count_notifications` |
| POST | `/api/v1/notifications/expire-stale` | `expire_stale` |
| POST | `/api/v1/notifications/read` | `mark_notifications_read` |
| POST | `/api/v1/notifications/{notification_id}/acknowledge` | `acknowledge_notification` |
| POST | `/api/v1/notifications/{notification_id}/dismiss` | `dismiss_notification` |

### `opportunities`

| Method | Path | Handler |
| --- | --- | --- |
| GET | `/api/v1/opportunities` | `browse_opportunities` |
| GET | `/api/v1/opportunities/for-me` | `opportunities_for_me` |
| POST | `/api/v1/opportunities/system/expire` | `expire_opportunities` |
| POST | `/api/v1/opportunities/{opportunity_id}/close` | `close_opportunity` |
| GET | `/api/v1/opportunities/{opportunity_id}/matches` | `match_opportunity` |
| POST | `/api/v1/opportunities/{opportunity_id}/review` | `review_opportunity` |

### `opportunity-matches`

| Method | Path | Handler |
| --- | --- | --- |
| POST | `/api/v1/opportunity-matches/{match_id}/share` | `share_with_poster` |

### `polls`

| Method | Path | Handler |
| --- | --- | --- |
| POST | `/api/v1/polls/{poll_id}/close` | `close_poll` |
| GET | `/api/v1/polls/{poll_id}/results` | `poll_results` |
| POST | `/api/v1/polls/{poll_id}/vote` | `vote_in_poll` |

### `portfolio`

| Method | Path | Handler |
| --- | --- | --- |
| GET | `/api/v1/portfolio/items` | `list_portfolio_items` |
| POST | `/api/v1/portfolio/items` | `add_portfolio_item` |
| DELETE | `/api/v1/portfolio/items/{item_id}` | `delete_portfolio_item` |
| POST | `/api/v1/portfolio/items/{item_id}/share` | `share_portfolio_item` |
| POST | `/api/v1/portfolio/items/{item_id}/unshare` | `unshare_portfolio_item` |
| POST | `/api/v1/portfolio/items/{item_id}/verify` | `verify_portfolio_item` |
| POST | `/api/v1/portfolio/items/{item_id}/visibility` | `set_portfolio_visibility` |
| GET | `/api/v1/portfolio/verify/{code}` | `verify_portfolio_code` |

### `problems`

| Method | Path | Handler |
| --- | --- | --- |
| GET | `/api/v1/problems` | `browse_problems` |
| POST | `/api/v1/problems` | `register_problem` |
| POST | `/api/v1/problems/{problem_id}/addressed` | `mark_addressed` |
| POST | `/api/v1/problems/{problem_id}/claim` | `claim_problem` |
| POST | `/api/v1/problems/{problem_id}/link/{project_id}` | `link_problem` |
| POST | `/api/v1/problems/{problem_id}/validate` | `validate_problem` |

### `productivity`

| Method | Path | Handler |
| --- | --- | --- |
| GET | `/api/v1/productivity/access` | `access_state` |
| POST | `/api/v1/productivity/goal-milestones/{milestone_id}/complete` | `complete_goal_milestone` |
| POST | `/api/v1/productivity/goals` | `create_goal` |
| POST | `/api/v1/productivity/goals/system/flag-overdue` | `flag_overdue_goals` |
| PATCH | `/api/v1/productivity/goals/{goal_id}` | `update_goal` |
| GET | `/api/v1/productivity/insights` | `insights` |
| GET | `/api/v1/productivity/missed-classes` | `list_catchups` |
| POST | `/api/v1/productivity/missed-classes` | `mark_missed` |
| POST | `/api/v1/productivity/missed-classes/system/notify-overdue` | `notify_overdue` |
| POST | `/api/v1/productivity/missed-classes/{catchup_id}/ai-summary` | `ai_summary` |
| POST | `/api/v1/productivity/missed-classes/{catchup_id}/complete` | `complete_catchup` |
| POST | `/api/v1/productivity/missed-classes/{catchup_id}/discover` | `discover_resources` |
| POST | `/api/v1/productivity/missed-classes/{catchup_id}/task` | `create_catchup_task` |
| POST | `/api/v1/productivity/reminders` | `create_reminder` |
| POST | `/api/v1/productivity/reminders/dispatch` | `dispatch_reminders` |
| POST | `/api/v1/productivity/reminders/{reminder_id}/dismiss` | `dismiss_reminder` |
| POST | `/api/v1/productivity/reminders/{reminder_id}/snooze` | `snooze_reminder` |
| GET | `/api/v1/productivity/sessions` | `list_sessions` |
| POST | `/api/v1/productivity/sessions` | `log_retrospective` |
| POST | `/api/v1/productivity/sessions/start` | `start_session` |
| POST | `/api/v1/productivity/sessions/{session_id}/end` | `end_session` |
| POST | `/api/v1/productivity/study-plan-topics/{topic_id}/complete` | `complete_plan_topic` |
| POST | `/api/v1/productivity/study-plans` | `create_study_plan` |
| POST | `/api/v1/productivity/study-plans/{plan_id}/topics` | `add_plan_topic` |
| GET | `/api/v1/productivity/tasks` | `list_tasks` |
| POST | `/api/v1/productivity/tasks` | `create_task` |
| DELETE | `/api/v1/productivity/tasks/{task_id}` | `delete_task` |
| PATCH | `/api/v1/productivity/tasks/{task_id}` | `update_task` |
| GET | `/api/v1/productivity/time-blocks` | `list_time_blocks` |
| POST | `/api/v1/productivity/time-blocks` | `create_time_block` |
| DELETE | `/api/v1/productivity/time-blocks/{block_id}` | `delete_time_block` |
| PATCH | `/api/v1/productivity/time-blocks/{block_id}` | `update_time_block` |
| GET | `/api/v1/productivity/week` | `merged_week` |

### `project-documentation`

| Method | Path | Handler |
| --- | --- | --- |
| POST | `/api/v1/project-documentation/{documentation_id}/ai/review` | `ai_review` |
| POST | `/api/v1/project-documentation/{documentation_id}/review` | `review_documentation` |
| GET | `/api/v1/project-documentation/{documentation_id}/versions` | `documentation_versions` |

### `project-evaluations`

| Method | Path | Handler |
| --- | --- | --- |
| POST | `/api/v1/project-evaluations/{evaluation_id}/appeal` | `appeal_evaluation` |
| POST | `/api/v1/project-evaluations/{evaluation_id}/appeal/decide` | `decide_appeal` |
| POST | `/api/v1/project-evaluations/{evaluation_id}/contributions` | `set_contribution` |
| POST | `/api/v1/project-evaluations/{evaluation_id}/submit` | `submit_evaluation` |

### `project-files`

| Method | Path | Handler |
| --- | --- | --- |
| POST | `/api/v1/project-files/{file_id}/scan-result` | `record_scan` |

### `project-invitations`

| Method | Path | Handler |
| --- | --- | --- |
| POST | `/api/v1/project-invitations/{invitation_id}/respond` | `respond_invitation` |
| POST | `/api/v1/project-invitations/{invitation_id}/withdraw` | `withdraw_invitation` |

### `project-join-requests`

| Method | Path | Handler |
| --- | --- | --- |
| POST | `/api/v1/project-join-requests/{request_id}/decide` | `decide_join_request` |

### `project-milestones`

| Method | Path | Handler |
| --- | --- | --- |
| POST | `/api/v1/project-milestones/{milestone_id}/complete` | `complete_milestone` |
| POST | `/api/v1/project-milestones/{milestone_id}/review` | `review_milestone` |

### `project-submissions`

| Method | Path | Handler |
| --- | --- | --- |
| PATCH | `/api/v1/project-submissions/{submission_id}` | `update_submission` |
| POST | `/api/v1/project-submissions/{submission_id}/lock` | `lock_submission` |
| POST | `/api/v1/project-submissions/{submission_id}/mark` | `mark_submission` |

### `project-tasks`

| Method | Path | Handler |
| --- | --- | --- |
| PATCH | `/api/v1/project-tasks/{task_id}` | `update_task` |

### `projects`

| Method | Path | Handler |
| --- | --- | --- |
| GET | `/api/v1/projects` | `discover_projects` |
| POST | `/api/v1/projects` | `create_project` |
| POST | `/api/v1/projects/ai/ideas` | `ai_ideas` |
| POST | `/api/v1/projects/system/auto-archive` | `auto_archive` |
| GET | `/api/v1/projects/{project_id}` | `get_project` |
| PATCH | `/api/v1/projects/{project_id}` | `update_project` |
| POST | `/api/v1/projects/{project_id}/activate` | `activate` |
| POST | `/api/v1/projects/{project_id}/ai/code` | `ai_code` |
| POST | `/api/v1/projects/{project_id}/ai/plan` | `ai_plan` |
| POST | `/api/v1/projects/{project_id}/ai/presentation` | `ai_presentation` |
| POST | `/api/v1/projects/{project_id}/ai/summary` | `ai_summary` |
| POST | `/api/v1/projects/{project_id}/ai/tests` | `ai_tests` |
| POST | `/api/v1/projects/{project_id}/announcements` | `post_announcement` |
| POST | `/api/v1/projects/{project_id}/archive` | `archive` |
| POST | `/api/v1/projects/{project_id}/cancel` | `cancel` |
| POST | `/api/v1/projects/{project_id}/complete` | `complete` |
| GET | `/api/v1/projects/{project_id}/context` | `project_context` |
| GET | `/api/v1/projects/{project_id}/discussions` | `list_discussions` |
| POST | `/api/v1/projects/{project_id}/discussions` | `post_discussion` |
| GET | `/api/v1/projects/{project_id}/documentation` | `list_documentation` |
| PUT | `/api/v1/projects/{project_id}/documentation` | `upsert_documentation` |
| GET | `/api/v1/projects/{project_id}/evaluations` | `evaluation_records` |
| POST | `/api/v1/projects/{project_id}/evaluators` | `assign_evaluator` |
| GET | `/api/v1/projects/{project_id}/files` | `list_files` |
| POST | `/api/v1/projects/{project_id}/files` | `add_file` |
| POST | `/api/v1/projects/{project_id}/incubation` | `refer_incubation` |
| POST | `/api/v1/projects/{project_id}/invitations` | `invite_member` |
| POST | `/api/v1/projects/{project_id}/join-requests` | `request_join` |
| GET | `/api/v1/projects/{project_id}/members` | `list_members` |
| POST | `/api/v1/projects/{project_id}/members` | `add_member` |
| DELETE | `/api/v1/projects/{project_id}/members/{user_id}` | `remove_member` |
| GET | `/api/v1/projects/{project_id}/milestones` | `milestone_timeline` |
| POST | `/api/v1/projects/{project_id}/milestones` | `create_milestone` |
| POST | `/api/v1/projects/{project_id}/peer-ratings` | `peer_rate` |
| PUT | `/api/v1/projects/{project_id}/pitch-card` | `upsert_pitch_card` |
| GET | `/api/v1/projects/{project_id}/progress` | `progress_timeline` |
| POST | `/api/v1/projects/{project_id}/progress` | `post_progress` |
| POST | `/api/v1/projects/{project_id}/publication-requests` | `request_publication` |
| POST | `/api/v1/projects/{project_id}/reopen` | `reopen` |
| POST | `/api/v1/projects/{project_id}/resubmit` | `resubmit` |
| POST | `/api/v1/projects/{project_id}/roles` | `assign_roles` |
| POST | `/api/v1/projects/{project_id}/sponsorships` | `accept_sponsorship` |
| GET | `/api/v1/projects/{project_id}/submissions` | `submission_history` |
| POST | `/api/v1/projects/{project_id}/submissions` | `create_submission` |
| POST | `/api/v1/projects/{project_id}/submit` | `submit` |
| GET | `/api/v1/projects/{project_id}/tasks` | `list_tasks` |
| POST | `/api/v1/projects/{project_id}/tasks` | `create_task` |
| GET | `/api/v1/projects/{project_id}/team-history` | `team_history` |
| POST | `/api/v1/projects/{project_id}/team-status` | `set_team_status` |
| POST | `/api/v1/projects/{project_id}/test-plans` | `create_test_plan` |
| GET | `/api/v1/projects/{project_id}/test-runs` | `list_test_runs` |
| POST | `/api/v1/projects/{project_id}/test-runs` | `execute_test_run` |
| POST | `/api/v1/projects/{project_id}/unpublish` | `unpublish` |
| POST | `/api/v1/projects/{project_id}/visibility` | `change_visibility` |

### `publication-requests`

| Method | Path | Handler |
| --- | --- | --- |
| POST | `/api/v1/publication-requests/{request_id}/consent` | `team_consent` |
| POST | `/api/v1/publication-requests/{request_id}/institution-review` | `institution_review` |
| POST | `/api/v1/publication-requests/{request_id}/publish` | `platform_publish` |

### `question-banks`

| Method | Path | Handler |
| --- | --- | --- |
| POST | `/api/v1/question-banks` | `create_bank_endpoint` |
| GET | `/api/v1/question-banks/{bank_id}` | `get_bank_endpoint` |
| PATCH | `/api/v1/question-banks/{bank_id}` | `patch_bank_endpoint` |
| POST | `/api/v1/question-banks/{bank_id}/clone` | `clone_bank_endpoint` |
| GET | `/api/v1/question-banks/{bank_id}/questions` | `list_bank_questions_endpoint` |
| POST | `/api/v1/question-banks/{bank_id}/questions` | `add_bank_question_endpoint` |

### `questions`

| Method | Path | Handler |
| --- | --- | --- |
| POST | `/api/v1/questions/{question_id}/ai/validate` | `ai_validate_endpoint` |
| POST | `/api/v1/questions/{question_id}/answer` | `answer_question` |
| POST | `/api/v1/questions/{question_id}/upvote` | `upvote_question` |

### `recordings`

| Method | Path | Handler |
| --- | --- | --- |
| PATCH | `/api/v1/recordings/{recording_id}` | `update_recording_publication` |

### `replies`

| Method | Path | Handler |
| --- | --- | --- |
| DELETE | `/api/v1/replies/{reply_id}` | `delete_reply` |

### `reports`

| Method | Path | Handler |
| --- | --- | --- |
| POST | `/api/v1/reports` | `create_content_report` |
| GET | `/api/v1/reports/mine` | `my_content_reports` |

### `responses`

| Method | Path | Handler |
| --- | --- | --- |
| POST | `/api/v1/responses/{response_id}/ai/preliminary-grade` | `ai_preliminary_grade_endpoint` |
| POST | `/api/v1/responses/{response_id}/grade` | `grade_response_endpoint` |

### `results`

| Method | Path | Handler |
| --- | --- | --- |
| GET | `/api/v1/results/{result_id}` | `get_result_endpoint` |
| POST | `/api/v1/results/{result_id}/appeals` | `submit_appeal_endpoint` |
| POST | `/api/v1/results/{result_id}/correct` | `correct_result_endpoint` |
| POST | `/api/v1/results/{result_id}/finalise` | `mark_result_official_endpoint` |

### `search`

| Method | Path | Handler |
| --- | --- | --- |
| GET | `/api/v1/search` | `universal_search` |

### `showcase`

| Method | Path | Handler |
| --- | --- | --- |
| GET | `/api/v1/showcase` | `browse_showcase` |

### `solo`

| Method | Path | Handler |
| --- | --- | --- |
| GET | `/api/v1/solo/discover` | `get_discover` |
| GET | `/api/v1/solo/sessions` | `get_my_sessions` |
| POST | `/api/v1/solo/sessions` | `post_session` |
| POST | `/api/v1/solo/sessions/{session_id}/cancel` | `post_session_cancel` |
| POST | `/api/v1/solo/sessions/{session_id}/complete` | `post_session_complete` |
| POST | `/api/v1/solo/sessions/{session_id}/respond` | `post_session_respond` |
| POST | `/api/v1/solo/subscribe` | `post_subscribe` |
| GET | `/api/v1/solo/subscription` | `get_my_subscription` |
| POST | `/api/v1/solo/subscription/cancel` | `post_cancel_subscription` |

### `sponsorship-seatings`

| Method | Path | Handler |
| --- | --- | --- |
| POST | `/api/v1/sponsorship-seatings/{seating_id}/outcome` | `seating_outcome` |

### `sponsorships`

| Method | Path | Handler |
| --- | --- | --- |
| POST | `/api/v1/sponsorships/{sponsorship_id}/acknowledge` | `acknowledge_sponsorship` |
| POST | `/api/v1/sponsorships/{sponsorship_id}/agreement` | `create_agreement` |
| GET | `/api/v1/sponsorships/{sponsorship_id}/dashboard` | `sponsor_dashboard` |
| POST | `/api/v1/sponsorships/{sponsorship_id}/seating` | `convene_seating` |
| POST | `/api/v1/sponsorships/{sponsorship_id}/terminate` | `terminate_sponsorship` |
| POST | `/api/v1/sponsorships/{sponsorship_id}/witness` | `witness_agreement` |

### `topics`

| Method | Path | Handler |
| --- | --- | --- |
| DELETE | `/api/v1/topics/{topic_id}` | `delete_topic` |
| PATCH | `/api/v1/topics/{topic_id}` | `update_topic` |
| GET | `/api/v1/topics/{topic_id}/replies` | `list_replies` |
| POST | `/api/v1/topics/{topic_id}/replies` | `create_reply` |

### `unit-networks`

| Method | Path | Handler |
| --- | --- | --- |
| GET | `/api/v1/unit-networks/by-offering/{unit_offering_id}` | `get_network_for_offering` |
| GET | `/api/v1/unit-networks/{network_id}` | `get_one_network` |
| GET | `/api/v1/unit-networks/{network_id}/analytics/activity` | `get_network_analytics` |
| GET | `/api/v1/unit-networks/{network_id}/messages` | `get_network_messages` |
| POST | `/api/v1/unit-networks/{network_id}/messages` | `post_network_message` |
| DELETE | `/api/v1/unit-networks/{network_id}/messages/{message_id}` | `delete_network_message` |
| POST | `/api/v1/unit-networks/{network_id}/messages/{message_id}/hide` | `hide_network_message` |

### `unit-offerings`

| Method | Path | Handler |
| --- | --- | --- |
| GET | `/api/v1/unit-offerings` | `get_unit_offerings` |
| POST | `/api/v1/unit-offerings` | `post_unit_offering` |
| GET | `/api/v1/unit-offerings/{offering_id}` | `get_one_unit_offering` |
| PATCH | `/api/v1/unit-offerings/{offering_id}` | `patch_unit_offering` |
| POST | `/api/v1/unit-offerings/{offering_id}/activate` | `post_unit_offering_activate` |
| POST | `/api/v1/unit-offerings/{offering_id}/archive` | `post_unit_offering_archive` |
| POST | `/api/v1/unit-offerings/{offering_id}/complete` | `post_unit_offering_complete` |
| GET | `/api/v1/unit-offerings/{unit_offering_id}/analytics/coverage` | `get_offering_coverage` |
| GET | `/api/v1/unit-offerings/{unit_offering_id}/announcements` | `get_unit_announcements` |
| POST | `/api/v1/unit-offerings/{unit_offering_id}/announcements` | `post_unit_announcement` |
| DELETE | `/api/v1/unit-offerings/{unit_offering_id}/announcements/{announcement_id}` | `delete_unit_announcement` |
| PATCH | `/api/v1/unit-offerings/{unit_offering_id}/announcements/{announcement_id}` | `patch_unit_announcement` |
| GET | `/api/v1/unit-offerings/{unit_offering_id}/assessment-analytics` | `unit_analytics_endpoint` |
| GET | `/api/v1/unit-offerings/{unit_offering_id}/discussions` | `get_unit_discussions` |
| POST | `/api/v1/unit-offerings/{unit_offering_id}/discussions` | `post_unit_discussion` |
| DELETE | `/api/v1/unit-offerings/{unit_offering_id}/discussions/{discussion_id}` | `delete_unit_discussion` |
| PATCH | `/api/v1/unit-offerings/{unit_offering_id}/discussions/{discussion_id}` | `patch_unit_discussion` |
| GET | `/api/v1/unit-offerings/{unit_offering_id}/discussions/{discussion_id}/replies` | `get_discussion_replies` |
| POST | `/api/v1/unit-offerings/{unit_offering_id}/discussions/{discussion_id}/replies` | `post_discussion_reply` |
| GET | `/api/v1/unit-offerings/{unit_offering_id}/issues` | `get_unit_issues` |
| POST | `/api/v1/unit-offerings/{unit_offering_id}/issues` | `post_unit_issue` |
| GET | `/api/v1/unit-offerings/{unit_offering_id}/issues/public` | `get_public_issues` |
| GET | `/api/v1/unit-offerings/{unit_offering_id}/issues/{issue_id}` | `get_one_issue` |
| POST | `/api/v1/unit-offerings/{unit_offering_id}/issues/{issue_id}/dismiss` | `post_dismiss_issue` |
| POST | `/api/v1/unit-offerings/{unit_offering_id}/issues/{issue_id}/escalate` | `post_escalate_issue` |
| GET | `/api/v1/unit-offerings/{unit_offering_id}/issues/{issue_id}/escalations` | `get_issue_escalations` |
| POST | `/api/v1/unit-offerings/{unit_offering_id}/issues/{issue_id}/resolve` | `post_resolve_issue` |
| POST | `/api/v1/unit-offerings/{unit_offering_id}/issues/{issue_id}/withdraw` | `post_withdraw_issue` |
| GET | `/api/v1/unit-offerings/{unit_offering_id}/questions` | `get_unit_questions` |
| POST | `/api/v1/unit-offerings/{unit_offering_id}/questions` | `post_unit_question` |
| GET | `/api/v1/unit-offerings/{unit_offering_id}/questions/{question_id}` | `get_one_question` |
| POST | `/api/v1/unit-offerings/{unit_offering_id}/questions/{question_id}/dismiss` | `post_dismiss_question` |
| POST | `/api/v1/unit-offerings/{unit_offering_id}/questions/{question_id}/resolve` | `post_resolve_question` |
| POST | `/api/v1/unit-offerings/{unit_offering_id}/questions/{question_id}/supervisor-response` | `post_supervisor_response` |
| GET | `/api/v1/unit-offerings/{unit_offering_id}/resources` | `get_unit_resources` |
| POST | `/api/v1/unit-offerings/{unit_offering_id}/resources` | `post_unit_resource` |
| GET | `/api/v1/unit-offerings/{unit_offering_id}/resources/public` | `get_public_resources` |
| GET | `/api/v1/unit-offerings/{unit_offering_id}/resources/{resource_id}` | `get_one_resource` |
| POST | `/api/v1/unit-offerings/{unit_offering_id}/resources/{resource_id}/flag` | `post_flag_resource` |
| POST | `/api/v1/unit-offerings/{unit_offering_id}/resources/{resource_id}/rescan` | `post_rescan_resource` |

### `unit-proposals`

| Method | Path | Handler |
| --- | --- | --- |
| GET | `/api/v1/unit-proposals` | `get_unit_proposals` |
| POST | `/api/v1/unit-proposals` | `post_unit_proposal` |
| POST | `/api/v1/unit-proposals/escalate-sweep` | `post_escalate_sweep` |
| GET | `/api/v1/unit-proposals/{proposal_id}` | `get_one_unit_proposal` |
| POST | `/api/v1/unit-proposals/{proposal_id}/approve` | `post_unit_proposal_approve` |
| PATCH | `/api/v1/unit-proposals/{proposal_id}/items/{item_id}` | `patch_proposal_item` |
| POST | `/api/v1/unit-proposals/{proposal_id}/reject` | `post_unit_proposal_reject` |
| POST | `/api/v1/unit-proposals/{proposal_id}/withdraw` | `post_unit_proposal_withdraw` |

### `unit-representatives`

| Method | Path | Handler |
| --- | --- | --- |
| GET | `/api/v1/unit-representatives` | `get_representatives` |
| POST | `/api/v1/unit-representatives` | `post_appoint_representative` |
| GET | `/api/v1/unit-representatives/by-group-offering` | `get_rep_for_group_and_offering` |
| GET | `/api/v1/unit-representatives/by-offering/{unit_offering_id}` | `get_active_reps_for_offering` |
| POST | `/api/v1/unit-representatives/replace` | `post_replace_representative` |
| GET | `/api/v1/unit-representatives/{representative_id}` | `get_one_representative` |
| GET | `/api/v1/unit-representatives/{representative_id}/analytics/activity` | `get_rep_analytics` |
| POST | `/api/v1/unit-representatives/{representative_id}/end` | `post_end_representative` |
| POST | `/api/v1/unit-representatives/{representative_id}/reactivate` | `post_reactivate_representative` |
| POST | `/api/v1/unit-representatives/{representative_id}/resign` | `post_resign_representative` |
| POST | `/api/v1/unit-representatives/{representative_id}/suspend` | `post_suspend_representative` |

### `units`

| Method | Path | Handler |
| --- | --- | --- |
| POST | `/api/v1/units/{unit_id}/instructors` | `assign_unit_instructor` |
| GET | `/api/v1/units/{unit_id}/question-banks` | `list_banks_endpoint` |

### `uploads`

| Method | Path | Handler |
| --- | --- | --- |
| DELETE | `/api/v1/uploads/{upload_id}` | `delete_upload` |
| GET | `/api/v1/uploads/{upload_id}` | `get_upload` |
| GET | `/api/v1/uploads/{upload_id}/extracted` | `get_extracted_units` |
| GET | `/api/v1/uploads/{upload_id}/files` | `list_files` |
| POST | `/api/v1/uploads/{upload_id}/files` | `upload_file` |
| GET | `/api/v1/uploads/{upload_id}/files/{file_id}/pages` | `list_pages` |
| GET | `/api/v1/uploads/{upload_id}/files/{file_id}/pages/{page_number}` | `get_page_image` |
| POST | `/api/v1/uploads/{upload_id}/scan` | `scan_selected_pages` |

### `verification`

| Method | Path | Handler |
| --- | --- | --- |
| GET | `/api/v1/verification/periods` | `get_verification_periods` |
| POST | `/api/v1/verification/periods` | `post_verification_period` |
| GET | `/api/v1/verification/periods/{period_id}` | `get_one_verification_period` |
| POST | `/api/v1/verification/periods/{period_id}/complete` | `post_verification_period_complete` |
| POST | `/api/v1/verification/periods/{period_id}/extend` | `post_verification_period_extend` |
| GET | `/api/v1/verification/periods/{period_id}/roster` | `get_roster` |
| POST | `/api/v1/verification/periods/{period_id}/roster` | `post_roster_upload` |
| POST | `/api/v1/verification/periods/{period_id}/roster/manual` | `post_manual_roster_entry` |
| POST | `/api/v1/verification/verify-pair` | `post_verify_pair` |

### `webhooks`

| Method | Path | Handler |
| --- | --- | --- |
| POST | `/api/v1/webhooks/bank` | `bank_webhook` |
| POST | `/api/v1/webhooks/card` | `card_webhook` |
| POST | `/api/v1/webhooks/manual` | `manual_webhook` |
| POST | `/api/v1/webhooks/meetings/google_meet` | `google_meet_meeting_webhook` |
| POST | `/api/v1/webhooks/meetings/jitsi` | `jitsi_meeting_webhook` |
| POST | `/api/v1/webhooks/meetings/zoom` | `zoom_meeting_webhook` |
| POST | `/api/v1/webhooks/mpesa` | `mpesa_webhook` |
