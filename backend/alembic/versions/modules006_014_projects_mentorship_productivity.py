"""Modules 006/008/010/013/014 — Projects & Innovation, Mentorship,
Student Productivity, PWA & External Engagement and the System
Administration extensions.

Creates the tables introduced by those modules. The DDL is taken straight
from the ORM metadata so the schema can never drift from the models.

Revision ID: modules006_014
Revises: events003
"""
from alembic import op

revision = "modules006_014"
down_revision = "events003"
branch_labels = None
depends_on = None


# Tables added by this migration, in dependency (parents-first) order.
NEW_TABLES = [
    "encryption_events",
    "external_abuse_signals",
    "processed_webhooks",
    "relay_audit_logs",
    "ai_daily_passes",
    "content_moderation_cases",
    "data_export_jobs",
    "encryption_keys",
    "environment_configs",
    "external_users",
    "fee_schedules",
    "idempotency_keys",
    "innovation_challenges",
    "kill_switches",
    "mentor_match_requests",
    "mentor_misconduct_investigations",
    "mentor_profiles",
    "platform_reports",
    "problem_statements",
    "productivity_goals",
    "productivity_reminders",
    "productivity_tasks",
    "productivity_time_blocks",
    "project_consents",
    "rollout_change_logs",
    "rollout_configs",
    "security_incidents",
    "ai_request_logs",
    "challenge_experts",
    "challenge_registrations",
    "encrypted_secrets",
    "external_consent_records",
    "external_moderation_actions",
    "external_opportunities",
    "external_verification_documents",
    "external_verification_reviews",
    "mentor_availability_slots",
    "mentor_candidates",
    "mentor_certification_events",
    "mentor_evaluations",
    "mentorship_relationships",
    "productivity_goal_milestones",
    "external_moderation_appeals",
    "external_opportunity_matches",
    "mentor_certification_stages",
    "mentor_conduct_signatures",
    "mentor_evaluation_appeals",
    "mentor_panel_reviews",
    "mentor_supervised_experience",
    "mentor_training_modules",
    "study_plans",
    "study_sessions",
    "group_mentorships",
    "missed_class_catchups",
    "study_plan_topics",
    "group_mentorship_members",
    "mentorship_goals",
    "mentorship_sessions",
    "projects",
    "challenge_teams",
    "incubation_referrals",
    "mentorship_feedback",
    "mentorship_goal_milestones",
    "pitch_cards",
    "portfolio_items",
    "project_announcements",
    "project_awards",
    "project_discussions",
    "project_documentation",
    "project_files",
    "project_invitations",
    "project_join_requests",
    "project_members",
    "project_milestones",
    "project_peer_ratings",
    "project_progress_updates",
    "project_role_history",
    "project_submissions",
    "project_tasks",
    "project_test_plans",
    "sponsorships",
    "award_verification_records",
    "challenge_submissions",
    "challenge_team_members",
    "external_engagement_requests",
    "letters_of_agreement",
    "project_documentation_versions",
    "project_evaluations",
    "project_test_runs",
    "publication_requests",
    "sponsorship_seatings",
    "challenge_expert_reviews",
    "external_relationships",
    "project_contribution_scores",
    "sponsorship_witnesses",
    "relay_messages",
]

# Reverse creation order for teardown, so children drop before parents.
DROP_ORDER = list(reversed(NEW_TABLES))


def _metadata():
    """Import every model module so all tables are registered."""
    from app.models.base import Base
    import app.models  # noqa: F401  (side-effect: registers mappers)

    return Base.metadata


def upgrade() -> None:
    metadata = _metadata()
    bind = op.get_bind()
    for name in NEW_TABLES:
        table = metadata.tables.get(name)
        if table is None:  # pragma: no cover - guards against renames
            raise RuntimeError(f"Model table {name!r} is not registered")
        table.create(bind, checkfirst=True)


def downgrade() -> None:
    metadata = _metadata()
    bind = op.get_bind()
    for name in DROP_ORDER:
        table = metadata.tables.get(name)
        if table is not None:
            table.drop(bind, checkfirst=True)
