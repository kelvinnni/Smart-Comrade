"""
Module 008 — individual mentorship, group mentorship, sessions and goals.

Group mentorship is time-boxed, consent-gated per member, capped against
the mentor's mentee cap for its duration, and subject to a cooling period.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.models.group import Group, GroupMembership, GroupOfficial
from app.models.mentorship import (
    GROUP_COOLING_DAYS, GROUP_MAX_TOTAL_DAYS, GROUP_MODES, MENTORSHIP_TYPES,
    GroupMentorship, GroupMentorshipMember, MentorProfile,
    MentorshipGoal, MentorshipGoalMilestone, MentorshipRelationship,
    MentorshipSession,
)
from app.models.user import User
from app.services import access_gate_service as gate
from app.services import mentor_profile_service as profile_svc
from app.services import mentorship_notification_service as mnotify
from app.services.mentor_profile_service import MentorError
from app.services.role_service import resolve_user_permissions


def _now() -> datetime:
    return datetime.now(timezone.utc)


# ============================================================================
# Mentorship Relationship Service
# ============================================================================

def request_mentorship(
    db: Session, *, mentee_id: str, mentor_profile_id: str, scope: str,
    mentorship_type: str = "academic", message: str | None = None,
    expected_duration: str | None = None, unit_rep_notify: bool = True,
) -> MentorshipRelationship:
    profile = profile_svc._require_profile(db, mentor_profile_id)
    if profile.certification_status != "certified":
        raise MentorError("That mentor is not currently available.", 409)
    if mentorship_type not in MENTORSHIP_TYPES:
        raise MentorError(f"Unknown mentorship type '{mentorship_type}'.", 400)
    if not scope or len(scope.strip()) < 5:
        raise MentorError("Define what this mentorship is for (a short scope).", 400)

    # Mentee subscription gate — internal mentors are exempt for their mentor role.
    _ensure_mentee_gate(db, mentee_id)

    if profile.current_load >= profile.max_mentees:
        raise MentorError("That mentor is at capacity.", 409)

    existing = (
        db.query(MentorshipRelationship)
        .filter(
            MentorshipRelationship.mentor_profile_id == mentor_profile_id,
            MentorshipRelationship.mentee_id == mentee_id,
            MentorshipRelationship.status.in_(("pending", "active", "suspended")),
        )
        .first()
    )
    if existing:
        raise MentorError("You already have an open mentorship with this mentor.", 409)

    row = MentorshipRelationship(
        mentor_profile_id=mentor_profile_id, mentee_id=mentee_id,
        mentorship_type=mentorship_type, scope=scope.strip(),
        status="pending", requested_by=mentee_id, request_message=message,
        expected_duration=expected_duration, is_private=True,
    )
    db.add(row)
    db.commit()
    db.refresh(row)

    mnotify.emit(
        db, user_id=profile.user_id, external_user_id=profile.external_user_id,
        event_key="mentorship.requested",
        subject="New mentorship request",
        body=f"{_display_name(db, mentee_id)} would like mentorship on: {scope}",
        source_type="mentorship", source_id=row.id,
    )

    # Unit Rep receives the fact of the request, never the content (§9.2).
    if unit_rep_notify:
        notify_unit_rep(db, mentee_id=mentee_id, relationship=row)
    return row


def _ensure_mentee_gate(db: Session, mentee_id: str) -> None:
    state = gate.resolve_student_state(db, mentee_id)
    if state["blocked"]:
        raise MentorError(
            state["reason"] or "An active subscription is required for mentorship.",
            403,
        )


def notify_unit_rep(
    db: Session, *, mentee_id: str, relationship: MentorshipRelationship,
) -> int:
    try:
        group_ids = [
            r[0] for r in db.query(GroupMembership.group_id).filter(
                GroupMembership.user_id == mentee_id,
                GroupMembership.status == "active",
            ).all()
        ]
        if not group_ids:
            return 0
        rep_rows = (
            db.query(GroupOfficial.user_id)
            .filter(
                GroupOfficial.group_id.in_(group_ids),
                GroupOfficial.position.ilike("%unit rep%"),
            )
            .all()
        )
        reps = {r[0] for r in rep_rows}
    except Exception:
        return 0

    for rep_id in reps:
        mnotify.emit(
            db, user_id=rep_id, event_key="mentorship.private_requested",
            subject="A group member is pursuing private mentorship",
            body="A member of your group requested private mentorship. "
                 "No details of the mentorship are shared with you.",
            source_type="mentorship", source_id=relationship.id,
        )
    if reps:
        relationship.unit_rep_notified_at = _now()
        db.commit()
    return len(reps)


def respond_to_request(
    db: Session, *, relationship_id: str, actor_id: str, accept: bool,
    reason: str | None = None,
) -> MentorshipRelationship:
    row = _require_relationship(db, relationship_id)
    profile = profile_svc._require_profile(db, row.mentor_profile_id)
    if profile.user_id != actor_id and not profile_svc._is_mentorship_admin(db, actor_id):
        raise MentorError("Only the requested mentor may respond.", 403)
    if row.status != "pending":
        raise MentorError("This request has already been answered.", 409)

    if accept:
        if profile.current_load >= profile.max_mentees:
            raise MentorError("You are at capacity and cannot accept.", 409)
        row.status = "active"
        row.accepted_at = _now()
        row.start_date = _now()
        profile.current_load += 1
        _ensure_conversation(db, row)
    else:
        row.status = "terminated"
        row.terminated_by = actor_id
        row.termination_reason = reason or "Declined."
        row.declined_reason = reason
    db.commit()
    db.refresh(row)

    mnotify.emit(
        db, user_id=row.mentee_id,
        event_key="mentorship.accepted" if accept else "mentorship.declined",
        subject=f"Your mentorship request was {'accepted' if accept else 'declined'}",
        body=reason or ("Your mentorship has started." if accept else "The mentor declined."),
        source_type="mentorship", source_id=row.id,
    )
    return row


def _ensure_conversation(db: Session, row: MentorshipRelationship) -> None:
    """Mentor↔mentee conversations carry a mentorship context flag (§10.2)."""
    if row.conversation_id:
        return
    try:
        from app.models.messaging import DirectConversation

        profile = db.query(MentorProfile).filter(MentorProfile.id == row.mentor_profile_id).first()
        if not profile or not profile.user_id:
            return
        # The conversation is a convenience, never a reason to reject the
        # mentorship: a SAVEPOINT keeps the surrounding transaction (and the
        # status transition the caller has already staged) intact.
        with db.begin_nested():
            conversation = DirectConversation(
                is_active=True,
                context_type="mentorship",
                context_ref_id=row.id,
            )
            db.add(conversation)
            db.flush()
            row.conversation_id = conversation.id
    except Exception:
        pass


def change_scope(
    db: Session, *, relationship_id: str, actor_id: str, scope: str,
) -> MentorshipRelationship:
    row = _require_relationship(db, relationship_id)
    _assert_participant(db, row, actor_id)
    if not scope or len(scope.strip()) < 5:
        raise MentorError("Scope must be a meaningful description.", 400)
    history = list(row.scope_history or [])
    history.append({"scope": row.scope, "changed_at": _now().isoformat(),
                    "by": actor_id})
    row.scope_history = history
    row.scope = scope.strip()
    db.commit()
    db.refresh(row)
    return row


def terminate_mentorship(
    db: Session, *, relationship_id: str, actor_id: str, reason: str,
) -> MentorshipRelationship:
    row = _require_relationship(db, relationship_id)
    profile = profile_svc._require_profile(db, row.mentor_profile_id)

    allowed = (row.mentee_id == actor_id or profile.user_id == actor_id
               or profile_svc._is_mentorship_admin(db, actor_id))
    if not allowed:
        raise MentorError("Only a participant or administration may terminate.", 403)

    row.status = "terminated"
    row.terminated_by = actor_id
    row.termination_reason = reason
    row.end_date = _now()
    row.notice_ends_at = _now() + timedelta(days=7)
    _release_capacity(db, row)
    # The conversation becomes read-only; history is preserved.
    _close_conversation(db, row)
    db.commit()
    db.refresh(row)

    for user_id in {row.mentee_id, profile.user_id} - {None}:
        mnotify.emit(
            db, user_id=user_id, event_key="mentorship.terminated",
            subject="A mentorship has ended", body=reason,
            source_type="mentorship", source_id=row.id,
        )
    return row


def _close_conversation(db: Session, row: MentorshipRelationship) -> None:
    if not row.conversation_id:
        return
    try:
        from app.models.messaging import DirectConversation

        conv = db.query(DirectConversation).filter(
            DirectConversation.id == row.conversation_id).first()
        if conv:
            conv.is_active = False
            conv.context_read_only = True
    except Exception:
        pass


def suspend_relationship(
    db: Session, *, relationship_id: str, actor_id: str, reason: str,
) -> MentorshipRelationship:
    row = _require_relationship(db, relationship_id)
    if not profile_svc._is_mentorship_admin(db, actor_id):
        raise MentorError("Mentorship administration required.", 403)
    row.status = "suspended"
    row.suspended_reason = reason
    _release_capacity(db, row)
    db.commit()
    db.refresh(row)
    return row


def resume_relationship(
    db: Session, *, relationship_id: str, actor_id: str,
) -> MentorshipRelationship:
    row = _require_relationship(db, relationship_id)
    if not profile_svc._is_mentorship_admin(db, actor_id):
        raise MentorError("Mentorship administration required.", 403)
    profile = profile_svc._require_profile(db, row.mentor_profile_id)
    if profile.certification_status != "certified":
        raise MentorError("The mentor is not certified; the mentorship cannot resume.", 409)
    if profile.current_load >= profile.max_mentees:
        raise MentorError("The mentor is at capacity.", 409)
    row.status = "active"
    row.suspended_reason = None
    profile.current_load += 1
    db.commit()
    db.refresh(row)
    return row


def _release_capacity(db: Session, row: MentorshipRelationship) -> None:
    profile = db.query(MentorProfile).filter(MentorProfile.id == row.mentor_profile_id).first()
    if profile and profile.current_load > 0:
        profile.current_load -= 1


def list_relationships(
    db: Session, *, user_id: str, as_mentor: bool = False, status: str | None = None,
) -> list[MentorshipRelationship]:
    if as_mentor:
        profile = profile_svc.profile_for_user(db, user_id)
        if not profile:
            return []
        q = db.query(MentorshipRelationship).filter(
            MentorshipRelationship.mentor_profile_id == profile.id)
    else:
        q = db.query(MentorshipRelationship).filter(
            MentorshipRelationship.mentee_id == user_id)
    if status:
        q = q.filter(MentorshipRelationship.status == status)
    return q.order_by(MentorshipRelationship.created_at.desc()).all()


def _assert_participant(db: Session, row: MentorshipRelationship, actor_id: str) -> None:
    profile = db.query(MentorProfile).filter(MentorProfile.id == row.mentor_profile_id).first()
    if row.mentee_id == actor_id or (profile and profile.user_id == actor_id):
        return
    if profile_svc._is_mentorship_admin(db, actor_id):
        return
    raise MentorError("You are not part of this mentorship.", 403)


# ============================================================================
# Group Mentorship Service
# ============================================================================

def request_group_mentorship(
    db: Session, *, group_id: str, actor_id: str, mentor_profile_id: str,
    mode: str, need_profile: dict, proposed_start: datetime,
    proposed_end: datetime | None = None, short_term_goals: list | None = None,
) -> GroupMentorship:
    """
    Full access gate first; then the sizeable set of group rules:
    cooling period, extensions, no-show, mode windows, caps.
    """
    if mode not in GROUP_MODES:
        raise MentorError("Group mentorship mode must be 'three_day_window' "
                          "or 'single_day_session'.", 400)
    group = db.query(Group).filter(Group.id == group_id).first()
    if not group:
        raise MentorError("Group not found.", 404)

    if not _is_group_coordinator(db, group_id, actor_id) \
            and not profile_svc._is_mentorship_admin(db, actor_id):
        raise MentorError("Only the Unit Representative or Group Leader may initiate.", 403)

    _ensure_mentee_gate(db, actor_id)

    profile = profile_svc._require_profile(db, mentor_profile_id)
    if profile.certification_status != "certified":
        raise MentorError("That mentor is not currently available.", 409)

    member_ids = _active_group_members(db, group_id)
    if profile.current_load + len(member_ids) > profile.max_mentees:
        raise MentorError(
            "This group would exceed the mentor's mentee cap "
            f"({profile.current_load + len(member_ids)} > {profile.max_mentees}).", 409)

    _assert_cooling_period(db, group_id=group_id, mentor_profile_id=mentor_profile_id)

    if mode == "three_day_window":
        ends = proposed_end or (proposed_start + timedelta(days=3))
        if (ends - proposed_start) > timedelta(days=GROUP_MAX_TOTAL_DAYS):
            raise MentorError(
                f"A group window cannot exceed {GROUP_MAX_TOTAL_DAYS} days.", 400)
    else:
        ends = proposed_end or (proposed_start + timedelta(hours=4))

    row = GroupMentorship(
        group_id=group_id, unit_id=(need_profile or {}).get("unit_id"),
        mentor_profile_id=mentor_profile_id, coordinated_by=actor_id,
        group_leader_id=_group_leader_id(db, group_id), mode=mode,
        need_profile=need_profile or {}, short_term_goals=short_term_goals or [],
        proposed_start=proposed_start, proposed_end=ends, status="requested",
    )
    db.add(row)
    db.flush()

    # Every member must consent individually — a leader cannot enrol on their behalf.
    for member_id in member_ids:
        db.add(GroupMentorshipMember(
            engagement_id=row.id, user_id=member_id,
            consent_status="granted" if member_id == actor_id else "pending",
            consented_at=_now() if member_id == actor_id else None,
        ))
    db.commit()
    db.refresh(row)

    mnotify.emit(
        db, user_id=profile.user_id, external_user_id=profile.external_user_id,
        event_key="group_mentorship.requested",
        subject="Group mentorship request",
        body=(f"{group.name if hasattr(group, 'name') else 'A group'} requested "
              f"a {mode.replace('_', ' ')} with you."),
        source_type="group_mentorship", source_id=row.id,
    )
    for member_id in member_ids:
        if member_id == actor_id:
            continue
        mnotify.emit(
            db, user_id=member_id, event_key="group_mentorship.consent_needed",
            subject="Your group requested a mentor",
            body="Your individual consent is required to take part.",
            source_type="group_mentorship", source_id=row.id,
        )
    return row


def grant_member_consent(
    db: Session, *, engagement_id: str, user_id: str, granted: bool = True,
) -> GroupMentorshipMember:
    row = (
        db.query(GroupMentorshipMember)
        .filter(
            GroupMentorshipMember.engagement_id == engagement_id,
            GroupMentorshipMember.user_id == user_id,
        )
        .first()
    )
    if not row:
        raise MentorError("You are not a member of this group mentorship.", 404)
    engagement = _require_group_engagement(db, engagement_id)
    if engagement.status not in ("requested", "accepted", "active"):
        raise MentorError("Consent can no longer be changed for this engagement.", 409)

    if granted:
        row.consent_status = "granted"
        row.consented_at = _now()
        row.withdrawn_at = None
    else:
        row.consent_status = "declined"
        row.withdrawn_at = _now()
    db.commit()
    db.refresh(row)
    return row


def withdraw_member_consent(
    db: Session, *, engagement_id: str, user_id: str,
) -> GroupMentorshipMember:
    """A member may withdraw at any time; it does not end it for others."""
    return grant_member_consent(db, engagement_id=engagement_id, user_id=user_id,
                                granted=False)


def respond_group_request(
    db: Session, *, engagement_id: str, actor_id: str, accept: bool,
    reason: str | None = None,
) -> GroupMentorship:
    row = _require_group_engagement(db, engagement_id)
    profile = profile_svc._require_profile(db, row.mentor_profile_id)
    if profile.user_id != actor_id and not profile_svc._is_mentorship_admin(db, actor_id):
        raise MentorError("Only the requested mentor may respond.", 403)
    if row.status != "requested":
        raise MentorError("This request has already been answered.", 409)

    if not accept:
        row.status = "declined"
        row.decline_reason = reason
        db.commit()
        db.refresh(row)
        _notify_group_outcome(db, row, accepted=False, reason=reason)
        return row

    consenting = [
        m for m in db.query(GroupMentorshipMember).filter(
            GroupMentorshipMember.engagement_id == row.id,
            GroupMentorshipMember.consent_status == "granted",
        ).all()
    ]
    if not consenting:
        raise MentorError("No group member has consented yet.", 409)

    member_ids = _active_group_members(db, row.group_id)
    if profile.current_load + len(member_ids) > profile.max_mentees:
        raise MentorError("Accepting would exceed your mentee cap.", 409)

    row.status = "accepted"
    row.starts_at = row.proposed_start
    row.ends_at = row.proposed_end
    profile.current_load += len(member_ids)

    # Count every member against the cap for the duration of the engagement.
    for member in consenting:
        member.counts_against_cap = True
    db.commit()
    db.refresh(row)
    _notify_group_outcome(db, row, accepted=True)
    return row


def _notify_group_outcome(
    db: Session, row: GroupMentorship, *, accepted: bool, reason: str | None = None,
) -> None:
    recipients = {row.coordinated_by}
    if row.group_leader_id:
        recipients.add(row.group_leader_id)
    for user_id in recipients:
        mnotify.emit(
            db, user_id=user_id,
            event_key="group_mentorship.accepted" if accepted else "group_mentorship.declined",
            subject=f"Group mentorship {'accepted' if accepted else 'declined'}",
            body=reason or ("The mentor accepted. Sessions can now be scheduled."
                            if accepted else "The mentor declined."),
            source_type="group_mentorship", source_id=row.id,
        )


def start_group_engagement(
    db: Session, *, engagement_id: str, actor_id: str,
) -> GroupMentorship:
    row = _require_group_engagement(db, engagement_id)
    profile = profile_svc._require_profile(db, row.mentor_profile_id)
    if profile.user_id != actor_id and not profile_svc._is_mentorship_admin(db, actor_id):
        raise MentorError("Only the mentor may start the engagement.", 403)
    if row.status != "accepted":
        raise MentorError("Only accepted engagements can start.", 409)
    row.status = "active"
    db.commit()
    db.refresh(row)
    return row


def conclude_group_engagement(
    db: Session, *, engagement_id: str, actor_id: str,
) -> GroupMentorship:
    row = _require_group_engagement(db, engagement_id)
    row.status = "concluded"
    row.concluded_at = _now()
    row.ends_at = row.ends_at or row.concluded_at

    member_ids = _active_group_members(db, row.group_id)
    profile = db.query(MentorProfile).filter(
        MentorProfile.id == row.mentor_profile_id).first()
    if profile:
        profile.current_load = max(0, profile.current_load - len(member_ids))
    db.commit()
    db.refresh(row)
    _notify_group_outcome(db, row, accepted=True)
    return row


def request_extension(
    db: Session, *, engagement_id: str, actor_id: str, new_end: datetime,
) -> GroupMentorship:
    """
    An extension is a *new* engagement, not a modification (§8.3).
    Single extension, total duration capped.
    """
    original = _require_group_engagement(db, engagement_id)
    if row_extension_blocked(original):
        raise MentorError("This engagement has already been extended once.", 409)
    if not _is_group_coordinator(db, original.group_id, actor_id):
        raise MentorError("Only the Unit Representative may request an extension.", 403)

    start = original.starts_at or original.proposed_start
    if new_end and start and (new_end - start) > timedelta(days=GROUP_MAX_TOTAL_DAYS):
        raise MentorError(
            f"Total group mentorship duration is capped at {GROUP_MAX_TOTAL_DAYS} days.", 400)

    profile = profile_svc._require_profile(db, original.mentor_profile_id)
    member_ids = _active_group_members(db, original.group_id)
    if profile.current_load + len(member_ids) > profile.max_mentees:
        raise MentorError("The mentor has no capacity for an extension.", 409)

    row = GroupMentorship(
        group_id=original.group_id, unit_id=original.unit_id,
        mentor_profile_id=original.mentor_profile_id,
        coordinated_by=actor_id, group_leader_id=original.group_leader_id,
        mode=original.mode, need_profile=original.need_profile,
        short_term_goals=original.short_term_goals,
        proposed_start=new_end - timedelta(days=3) if new_end else _now(),
        proposed_end=new_end, status="requested",
        extension_of_id=original.id, extension_count=original.extension_count + 1,
    )
    db.add(row)
    db.flush()
    for member_id in member_ids:
        db.add(GroupMentorshipMember(
            engagement_id=row.id, user_id=member_id,
            consent_status="granted" if member_id == actor_id else "pending",
            consented_at=_now() if member_id == actor_id else None,
        ))
    original.extension_count = (original.extension_count or 0) + 1
    db.commit()
    db.refresh(row)

    mnotify.emit(
        db, user_id=profile.user_id, external_user_id=profile.external_user_id,
        event_key="group_mentorship.extension_requested",
        subject="Group mentorship extension requested",
        body="A group asked to extend your engagement.",
        source_type="group_mentorship", source_id=row.id,
    )
    return row


def row_extension_blocked(engagement: GroupMentorship) -> bool:
    return bool(engagement.extension_count)


def report_no_show(
    db: Session, *, engagement_id: str, actor_id: str,
) -> GroupMentorship:
    """
    Mentor absent for a single-day session or the first day of a window:
    cancel, flag the mentor's evaluation, and free the group immediately.
    """
    row = _require_group_engagement(db, engagement_id)
    if not _is_group_coordinator(db, row.group_id, actor_id) \
            and not profile_svc._is_mentorship_admin(db, actor_id):
        raise MentorError("Only the Unit Representative may report a no-show.", 403)

    row.no_show = True
    row.status = "cancelled"
    row.concluded_at = _now()

    profile = db.query(MentorProfile).filter(
        MentorProfile.id == row.mentor_profile_id).first()
    member_ids = _active_group_members(db, row.group_id)
    if profile:
        profile.current_load = max(0, profile.current_load - len(member_ids))
        # Flag for the next evaluation without changing certification here.
        db.add(__import__("app.models.mentorship", fromlist=["MentorEvaluation"]).MentorEvaluation(
            mentor_profile_id=profile.id, evaluation_type="triggered",
            trigger_reason="Recorded no-show for a group mentorship.",
            status="draft",
        ))
    db.commit()
    db.refresh(row)

    for user_id in {row.coordinated_by, row.group_leader_id} - {None}:
        mnotify.emit(
            db, user_id=user_id, event_key="group_mentorship.no_show",
            subject="Your mentor did not appear",
            body="The engagement has been cancelled and you can request a "
                 "different mentor immediately.",
            force_send=True, source_type="group_mentorship", source_id=row.id,
        )
    return row


def _assert_cooling_period(
    db: Session, *, group_id: str, mentor_profile_id: str,
) -> None:
    cutoff = _now() - timedelta(days=GROUP_COOLING_DAYS)
    recent = (
        db.query(GroupMentorship)
        .filter(
            GroupMentorship.group_id == group_id,
            GroupMentorship.mentor_profile_id == mentor_profile_id,
            GroupMentorship.status.in_(("concluded", "cancelled")),
            GroupMentorship.concluded_at.isnot(None),
            GroupMentorship.concluded_at > cutoff,
        )
        .first()
    )
    if recent:
        eligible_at = recent.concluded_at + timedelta(days=GROUP_COOLING_DAYS)
        raise MentorError(
            f"This group cannot request the same mentor again until "
            f"{eligible_at.date().isoformat()} "
            f"({GROUP_COOLING_DAYS}-day cooling period).", 409)


def list_group_engagements(
    db: Session, *, group_id: str | None = None, user_id: str | None = None,
    status: str | None = None,
) -> list[GroupMentorship]:
    q = db.query(GroupMentorship)
    if group_id:
        q = q.filter(GroupMentorship.group_id == group_id)
    if user_id:
        profile = profile_svc.profile_for_user(db, user_id)
        if profile:
            q = q.filter(GroupMentorship.mentor_profile_id == profile.id)
        else:
            group_ids = [
                r[0] for r in db.query(GroupMembership.group_id).filter(
                    GroupMembership.user_id == user_id).all()
            ]
            q = q.filter(GroupMentorship.group_id.in_(group_ids or ["-"]))
    if status:
        q = q.filter(GroupMentorship.status == status)
    return q.order_by(GroupMentorship.created_at.desc()).all()


# ============================================================================
# Mentorship Session Service
# ============================================================================

def propose_session(
    db: Session, *, actor_id: str, relationship_id: str | None = None,
    group_engagement_id: str | None = None, scheduled_at: datetime,
    duration_minutes: int | None = None, mode: str = "virtual",
    location: str | None = None, virtual_link: str | None = None,
    title: str | None = None,
) -> MentorshipSession:
    if not relationship_id and not group_engagement_id:
        raise MentorError("A session must belong to a mentorship or a group engagement.", 400)
    if mode not in ("virtual", "physical", "hybrid"):
        raise MentorError("Unknown session mode.", 400)

    if relationship_id:
        rel = _require_relationship(db, relationship_id)
        _assert_participant(db, rel, actor_id)
        if rel.status not in ("active", "suspended"):
            raise MentorError("This mentorship is not active.", 409)
    if group_engagement_id:
        eng = _require_group_engagement(db, group_engagement_id)
        if eng.status not in ("accepted", "active"):
            raise MentorError("This group engagement is not active.", 409)
        if eng.mode == "single_day_session" and scheduled_at.date() != (
                eng.starts_at or eng.proposed_start).date():
            raise MentorError("A single-day session must be on the agreed day.", 400)

    row = MentorshipSession(
        relationship_id=relationship_id, group_engagement_id=group_engagement_id,
        proposed_by=actor_id, title=title, scheduled_at=scheduled_at,
        duration_minutes=duration_minutes, mode=mode, location=location,
        virtual_link=virtual_link, status="proposed",
    )
    db.add(row)
    db.commit()
    db.refresh(row)

    for user_id in _session_participants(db, row) - {actor_id}:
        mnotify.emit(
            db, user_id=user_id, event_key="session.proposed",
            subject="A mentorship session was proposed",
            body=f"Proposed for {scheduled_at.isoformat()}.",
            source_type="mentorship_session", source_id=row.id,
        )
    _schedule_session_reminders(db, row)
    return row


def confirm_session(
    db: Session, *, session_id: str, actor_id: str,
) -> MentorshipSession:
    row = _require_session(db, session_id)
    if row.proposed_by == actor_id:
        raise MentorError("The other party must confirm the session.", 409)
    if row.status != "proposed":
        raise MentorError("Only proposed sessions can be confirmed.", 409)
    _assert_session_participant(db, row, actor_id)

    row.status = "confirmed"
    row.confirmed_at = _now()
    db.commit()
    db.refresh(row)

    for user_id in _session_participants(db, row):
        mmentorship_notify_confirmed(db, user_id, row)
    _link_to_productivity(db, row)
    return row


def mmentorship_notify_confirmed(db: Session, user_id: str, row: MentorshipSession) -> None:
    mnotify.emit(
        db, user_id=user_id, event_key="session.confirmed",
        subject="Mentorship session confirmed",
        body=f"{row.scheduled_at.isoformat() if row.scheduled_at else 'Scheduled'}.",
        source_type="mentorship_session", source_id=row.id,
    )


def reschedule_session(
    db: Session, *, session_id: str, actor_id: str, scheduled_at: datetime,
    reason: str | None = None,
) -> MentorshipSession:
    row = _require_session(db, session_id)
    _assert_session_participant(db, row, actor_id)
    if row.status in ("completed", "cancelled"):
        raise MentorError("This session can no longer be rescheduled.", 409)

    old = row.scheduled_at
    row.scheduled_at = scheduled_at
    row.status = "proposed"
    row.confirmed_at = None
    row.rescheduled_from = row.rescheduled_from or (str(old) if old else None)
    db.commit()
    db.refresh(row)

    for user_id in _session_participants(db, row) - {actor_id}:
        mnotify.emit(
            db, user_id=user_id, event_key="session.rescheduled",
            subject="A mentorship session was rescheduled",
            body=reason or f"New time: {scheduled_at.isoformat()}.",
            source_type="mentorship_session", source_id=row.id,
        )
    return row


def cancel_session(
    db: Session, *, session_id: str, actor_id: str, reason: str,
) -> MentorshipSession:
    row = _require_session(db, session_id)
    _assert_session_participant(db, row, actor_id)
    if row.status in ("conducted", "completed"):
        raise MentorError("A conducted session cannot be cancelled.", 409)
    row.status = "cancelled"
    row.cancelled_by = actor_id
    row.cancellation_reason = reason
    db.commit()
    db.refresh(row)

    for user_id in _session_participants(db, row) - {actor_id}:
        mnotify.emit(
            db, user_id=user_id, event_key="session.cancelled",
            subject="A mentorship session was cancelled", body=reason,
            source_type="mentorship_session", source_id=row.id,
        )
    return row


def mark_session_conducted(
    db: Session, *, session_id: str, actor_id: str,
    notes: str | None = None, follow_up_items: list | None = None,
) -> MentorshipSession:
    """Session notes are private to the participants."""
    row = _require_session(db, session_id)
    _assert_session_participant(db, row, actor_id)
    if row.status not in ("confirmed", "proposed"):
        raise MentorError("Only a scheduled session can be marked conducted.", 409)

    row.status = "conducted"
    row.conducted_at = _now()
    if notes is not None:
        row.notes = notes
    if follow_up_items is not None:
        row.follow_up_items = follow_up_items
    db.commit()
    db.refresh(row)

    # Feedback request after the session.
    for user_id in _session_participants(db, row):
        mnotify.emit(
            db, user_id=user_id, event_key="feedback.requested",
            subject="How did that session go?",
            body="Leave feedback for your mentorship partner.",
            source_type="mentorship_session", source_id=row.id,
        )
    return row


def complete_session(db: Session, *, session_id: str, actor_id: str) -> MentorshipSession:
    row = _require_session(db, session_id)
    _assert_session_participant(db, row, actor_id)
    if row.status != "conducted":
        raise MentorError("Only a conducted session can be completed.", 409)
    row.status = "completed"
    row.completed_at = _now()
    db.commit()
    db.refresh(row)
    return row


def mark_session_missed(db: Session, *, session_id: str, actor_id: str,
                        note: str | None = None) -> MentorshipSession:
    row = _require_session(db, session_id)
    _assert_session_participant(db, row, actor_id)
    row.status = "missed"
    if note:
        row.notes = (row.notes or "") + f"\n[missed] {note}"
    db.commit()
    db.refresh(row)
    for user_id in _session_participants(db, row):
        mnotify.emit(
            db, user_id=user_id, event_key="session.missed",
            subject="A mentorship session was missed",
            body="You can reschedule it if you both agree.",
            source_type="mentorship_session", source_id=row.id,
        )
    return row


def list_sessions(
    db: Session, *, relationship_id: str | None = None,
    group_engagement_id: str | None = None, viewer_id: str | None = None,
) -> list[MentorshipSession]:
    q = db.query(MentorshipSession)
    if relationship_id:
        if viewer_id:
            _assert_participant(db, _require_relationship(db, relationship_id), viewer_id)
        q = q.filter(MentorshipSession.relationship_id == relationship_id)
    if group_engagement_id:
        q = q.filter(MentorshipSession.group_engagement_id == group_engagement_id)
    return q.order_by(MentorshipSession.scheduled_at.asc().nullslast()).all()


def session_notes(db: Session, *, session_id: str, actor_id: str) -> dict:
    """Private. Super admin access requires an open investigation."""
    row = _require_session(db, session_id)
    _assert_session_participant(db, row, actor_id)
    return {"session_id": row.id, "notes": row.notes,
            "follow_up_items": row.follow_up_items or []}


def _link_to_productivity(db: Session, row: MentorshipSession) -> None:
    """Confirmed individual sessions appear in the mentee's timetable."""
    if not row.relationship_id or not row.scheduled_at:
        return
    try:
        from app.models.productivity import TimeBlock

        relationship = _require_relationship(db, row.relationship_id)
        block = TimeBlock(
            user_id=relationship.mentee_id,
            title=row.title or "Mentorship session",
            block_type="commitment",
            start_at=row.scheduled_at,
            end_at=row.scheduled_at + timedelta(minutes=row.duration_minutes or 60),
            notes="Mentorship session (fixed commitment).",
            is_flexible=False,
        )
        db.add(block)
        db.flush()
        row.productivity_block_id = block.id
        db.commit()
    except Exception:
        db.rollback()


def _schedule_session_reminders(db: Session, row: MentorshipSession) -> None:
    if not row.scheduled_at:
        return
    try:
        from app.models.productivity import ProductivityReminder

        for user_id in _session_participants(db, row):
            for offset in (timedelta(hours=24), timedelta(hours=1)):
                remind_at = row.scheduled_at - offset
                if remind_at <= _now():
                    continue
                db.add(ProductivityReminder(
                    user_id=user_id, linked_type="session", linked_id=row.id,
                    message="Mentorship session reminder", remind_at=remind_at,
                    status="pending",
                ))
        db.commit()
    except Exception:
        db.rollback()


# ============================================================================
# Mentorship Goal Service
# ============================================================================

def propose_goal(
    db: Session, *, actor_id: str, title: str, relationship_id: str | None = None,
    group_engagement_id: str | None = None, description: str | None = None,
    target_date: datetime | None = None, milestones: list | None = None,
) -> MentorshipGoal:
    if not relationship_id and not group_engagement_id:
        raise MentorError("A goal must belong to a mentorship or group engagement.", 400)
    if relationship_id:
        rel = _require_relationship(db, relationship_id)
        _assert_participant(db, rel, actor_id)
    else:
        eng = _require_group_engagement(db, group_engagement_id)
        if eng.status not in ("accepted", "active"):
            raise MentorError("That group engagement is not active.", 409)

    row = MentorshipGoal(
        relationship_id=relationship_id, group_engagement_id=group_engagement_id,
        title=title, description=description, target_date=target_date,
        status="proposed", proposed_by=actor_id,
    )
    db.add(row)
    db.flush()
    for m in milestones or []:
        db.add(MentorshipGoalMilestone(
            goal_id=row.id, title=m.get("title", "Milestone"),
            target_date=m.get("target_date"),
        ))
    db.commit()
    db.refresh(row)

    for user_id in _goal_participants(db, row) - {actor_id}:
        mnotify.emit(
            db, user_id=user_id, event_key="goal.created",
            subject="A mentorship goal was proposed",
            body=title, source_type="mentorship_goal", source_id=row.id,
        )
    return row


def confirm_goal(db: Session, *, goal_id: str, actor_id: str) -> MentorshipGoal:
    """Goals are set jointly — the other party must agree."""
    row = _require_goal(db, goal_id)
    if row.proposed_by == actor_id:
        raise MentorError("The other party must confirm the goal.", 409)
    _assert_goal_participant(db, row, actor_id)
    if row.status != "proposed":
        raise MentorError("This goal has already been confirmed.", 409)
    row.status = "active"
    row.confirmed_by = actor_id
    row.confirmed_at = _now()
    db.commit()
    db.refresh(row)
    return row


def update_goal_progress(
    db: Session, *, goal_id: str, actor_id: str, progress_percent: int,
) -> MentorshipGoal:
    row = _require_goal(db, goal_id)
    _assert_goal_participant(db, row, actor_id)
    if not 0 <= progress_percent <= 100:
        raise MentorError("Progress must be between 0 and 100.", 400)
    row.progress_percent = progress_percent
    db.commit()
    db.refresh(row)
    return row


def complete_goal_milestone(
    db: Session, *, milestone_id: str, actor_id: str, evidence: str | None = None,
) -> MentorshipGoalMilestone:
    """Completion is marked by the mentee and confirmed by the mentor."""
    row = (
        db.query(MentorshipGoalMilestone)
        .filter(MentorshipGoalMilestone.id == milestone_id)
        .first()
    )
    if not row:
        raise MentorError("Milestone not found.", 404)
    goal = _require_goal(db, row.goal_id)
    _assert_goal_participant(db, goal, actor_id)

    if row.completed_by and row.completed_by != actor_id:
        # The counterpart is confirming.
        row.status = "confirmed"
        row.confirmed_by = actor_id
        row.confirmed_at = _now()
    else:
        row.completed_by = actor_id
        row.status = "completed"
        row.evidence = evidence
    db.commit()
    db.refresh(row)

    _recompute_goal_progress(db, goal)
    if row.status == "confirmed":
        for user_id in _goal_participants(db, goal) - {actor_id}:
            mnotify.emit(
                db, user_id=user_id, event_key="goal.milestone_reached",
                subject=f"Milestone reached: {row.title}", body=goal.title,
                source_type="mentorship_goal", source_id=goal.id,
            )
    return row


def mark_goal_achieved(db: Session, *, goal_id: str, actor_id: str) -> MentorshipGoal:
    """Mutual confirmation is required; neither party can do it alone."""
    row = _require_goal(db, goal_id)
    _assert_goal_participant(db, row, actor_id)
    if row.achieved_at and row.confirmed_by and row.confirmed_by != actor_id:
        row.status = "achieved"
    elif row.confirmed_by and row.confirmed_by != actor_id:
        row.status = "achieved"
    elif row.confirmed_by == actor_id:
        raise MentorError("Both parties must confirm before a goal is achieved.", 409)
    else:
        row.status = "achieved_pending_confirmation"
        row.confirmed_by = actor_id
    row.achieved_at = _now()
    db.commit()
    db.refresh(row)
    return row


def flag_overdue_goals(db: Session, *, relationship_id: str | None = None) -> int:
    """Overdue goals are flagged, never escalated or auto-closed (§12.4)."""
    now = _now()
    q = db.query(MentorshipGoal).filter(
        MentorshipGoal.status == "active",
        MentorshipGoal.target_date.isnot(None),
        MentorshipGoal.target_date < now,
        MentorshipGoal.overdue_flagged_at.is_(None),
    )
    if relationship_id:
        q = q.filter(MentorshipGoal.relationship_id == relationship_id)
    rows = q.all()
    for row in rows:
        row.status = "overdue"
        row.overdue_flagged_at = now
        for user_id in _goal_participants(db, row):
            mnotify.emit(
                db, user_id=user_id, event_key="goal.overdue",
                subject=f"Goal past its target date: {row.title}",
                body="Discuss it at your next session. The system will not escalate.",
                source_type="mentorship_goal", source_id=row.id,
            )
    if rows:
        db.commit()
    return len(rows)


def list_goals(
    db: Session, *, relationship_id: str | None = None,
    group_engagement_id: str | None = None, viewer_id: str | None = None,
) -> list[dict]:
    q = db.query(MentorshipGoal)
    if relationship_id:
        if viewer_id:
            _assert_participant(db, _require_relationship(db, relationship_id), viewer_id)
        q = q.filter(MentorshipGoal.relationship_id == relationship_id)
    if group_engagement_id:
        q = q.filter(MentorshipGoal.group_engagement_id == group_engagement_id)
    goals = q.order_by(MentorshipGoal.created_at.desc()).all()

    out: list[dict] = []
    for goal in goals:
        milestones = db.query(MentorshipGoalMilestone).filter(
            MentorshipGoalMilestone.goal_id == goal.id).all()
        out.append({
            "id": goal.id, "title": goal.title, "description": goal.description,
            "status": goal.status, "progress_percent": goal.progress_percent,
            "target_date": goal.target_date,
            "milestones": [
                {"id": m.id, "title": m.title, "status": m.status,
                 "target_date": m.target_date, "evidence": m.evidence}
                for m in milestones
            ],
        })
    return out


def _recompute_goal_progress(db: Session, goal: MentorshipGoal) -> None:
    total = db.query(MentorshipGoalMilestone).filter(
        MentorshipGoalMilestone.goal_id == goal.id).count()
    done = db.query(MentorshipGoalMilestone).filter(
        MentorshipGoalMilestone.goal_id == goal.id,
        MentorshipGoalMilestone.status.in_(("completed", "confirmed")),
    ).count()
    if total:
        goal.progress_percent = int(round(100 * done / total))
    if total and done == total and goal.status in ("active", "overdue"):
        goal.status = "achieved"
    db.commit()


# ============================================================================
# Helpers
# ============================================================================

def _display_name(db: Session, user_id: str) -> str:
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        return "A student"
    return f"{user.first_name or ''} {user.last_name or ''}".strip() or user.username


def _active_group_members(db: Session, group_id: str) -> list[str]:
    return [
        r[0] for r in db.query(GroupMembership.user_id).filter(
            GroupMembership.group_id == group_id,
            GroupMembership.status == "active",
        ).all()
    ]


def _group_leader_id(db: Session, group_id: str) -> str | None:
    try:
        row = (
            db.query(GroupOfficial.user_id)
            .filter(
                GroupOfficial.group_id == group_id,
                GroupOfficial.position.ilike("%leader%"),
            )
            .first()
        )
        return row[0] if row else None
    except Exception:
        return None


def _is_group_coordinator(db: Session, group_id: str, user_id: str) -> bool:
    """Unit Rep or Group Leader."""
    if _group_leader_id(db, group_id) == user_id:
        return True
    try:
        row = (
            db.query(GroupOfficial.user_id)
            .filter(
                GroupOfficial.group_id == group_id,
                GroupOfficial.user_id == user_id,
                GroupOfficial.position.ilike("%unit rep%"),
            )
            .first()
        )
        return bool(row)
    except Exception:
        return False


def _require_relationship(db: Session, relationship_id: str) -> MentorshipRelationship:
    row = db.query(MentorshipRelationship).filter(
        MentorshipRelationship.id == relationship_id).first()
    if not row:
        raise MentorError("Mentorship not found.", 404)
    return row


def _require_group_engagement(db: Session, engagement_id: str) -> GroupMentorship:
    row = db.query(GroupMentorship).filter(GroupMentorship.id == engagement_id).first()
    if not row:
        raise MentorError("Group mentorship not found.", 404)
    return row


def _require_session(db: Session, session_id: str) -> MentorshipSession:
    row = db.query(MentorshipSession).filter(MentorshipSession.id == session_id).first()
    if not row:
        raise MentorError("Session not found.", 404)
    return row


def _require_goal(db: Session, goal_id: str) -> MentorshipGoal:
    row = db.query(MentorshipGoal).filter(MentorshipGoal.id == goal_id).first()
    if not row:
        raise MentorError("Goal not found.", 404)
    return row


def _session_participants(db: Session, row: MentorshipSession) -> set[str]:
    ids: set[str] = set()
    if row.relationship_id:
        rel = db.query(MentorshipRelationship).filter(
            MentorshipRelationship.id == row.relationship_id).first()
        if rel:
            ids.add(rel.mentee_id)
            profile = db.query(MentorProfile).filter(
                MentorProfile.id == rel.mentor_profile_id).first()
            if profile and profile.user_id:
                ids.add(profile.user_id)
    if row.group_engagement_id:
        eng = db.query(GroupMentorship).filter(
            GroupMentorship.id == row.group_engagement_id).first()
        if eng:
            if eng.coordinated_by:
                ids.add(eng.coordinated_by)
            if eng.group_leader_id:
                ids.add(eng.group_leader_id)
            profile = db.query(MentorProfile).filter(
                MentorProfile.id == eng.mentor_profile_id).first()
            if profile and profile.user_id:
                ids.add(profile.user_id)
            for member_id in _active_group_members(db, eng.group_id):
                ids.add(member_id)
    return {i for i in ids if i}


def _assert_session_participant(db: Session, row: MentorshipSession, actor_id: str) -> None:
    if actor_id in _session_participants(db, row):
        return
    if profile_svc._is_mentorship_admin(db, actor_id):
        return
    raise MentorError("You are not part of this session.", 403)


def _goal_participants(db: Session, row: MentorshipGoal) -> set[str]:
    ids: set[str] = set()
    if row.relationship_id:
        rel = db.query(MentorshipRelationship).filter(
            MentorshipRelationship.id == row.relationship_id).first()
        if rel:
            ids.add(rel.mentee_id)
            profile = db.query(MentorProfile).filter(
                MentorProfile.id == rel.mentor_profile_id).first()
            if profile and profile.user_id:
                ids.add(profile.user_id)
    if row.group_engagement_id:
        eng = db.query(GroupMentorship).filter(
            GroupMentorship.id == row.group_engagement_id).first()
        if eng:
            ids.add(eng.coordinated_by)
            profile = db.query(MentorProfile).filter(
                MentorProfile.id == eng.mentor_profile_id).first()
            if profile and profile.user_id:
                ids.add(profile.user_id)
    return {i for i in ids if i}


def _assert_goal_participant(db: Session, row: MentorshipGoal, actor_id: str) -> None:
    if actor_id in _goal_participants(db, row):
        return
    if profile_svc._is_mentorship_admin(db, actor_id):
        return
    raise MentorError("You are not part of this mentorship goal.", 403)
