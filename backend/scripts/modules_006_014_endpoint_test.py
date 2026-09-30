"""
Modules 006 / 008 / 010 / 013 / 014 — endpoint test.

Two passes over the live development database:

  1. *Scenario* pass — walks the happy path of each module in dependency
     order, carrying ids forward, so real business rules are exercised.
  2. *Sweep* pass — calls every remaining route mounted by those five
     routers with a minimal body and requires that the route is reachable
     (not 405, not a router-level 404, not 500).

Auth is bypassed with a dependency override, so no /auth endpoint is hit.
Super-administrator step-up tokens are minted directly with the same
helper the auth router uses.

AI credentials are blanked for the run so the AI endpoints are proven to
degrade to a clean error instead of depending on network access.

Run from `backend/`:
    venv/Scripts/python.exe scripts/modules_006_014_endpoint_test.py
Set KEEP_TEST_DATA=1 to leave the seeded rows behind.
"""
from __future__ import annotations

import os
import sys
import traceback
import uuid
from datetime import date, datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Force the "no provider configured" path for every AI call, and keep
# notifications on the console so the test never touches SMTP/SMS.
os.environ["GROQ_API_KEY"] = ""
os.environ["AI_API_KEY"] = ""
os.environ["OPENAI_API_KEY"] = ""
os.environ["EMAIL_PROVIDER"] = "console"
os.environ["SMS_ENABLED"] = "false"
os.environ["SMS_PROVIDER"] = "console"

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.api.deps import get_current_user
from app.core.config import settings
from app.core.security import create_step_up_token
from app.main import app
from app.models.academic import (
    AcademicYear, Course, County, Institution, Region, School, Semester,
    StudentEnrollment, Unit, UnitMembership,
)
from app.models.financial import Subscription
from app.models.group import Group, GroupMembership, GroupOfficial
from app.models.lecturer_affiliation import LecturerAffiliation
from app.models.mentorship import MentorProfile
from app.models.pwa_external import ExternalUser
from app.models.role import Role, UserRole
from app.models.user import User

engine = create_engine(settings.DATABASE_URL, future=True)
Seed = sessionmaker(bind=engine, expire_on_commit=False, future=True)

STATE: dict = {"user": None}
RESULTS: list[tuple[str, str, int, str, bool]] = []


def _fake_user():
    return STATE["user"]


app.dependency_overrides[get_current_user] = _fake_user
client = TestClient(app, raise_server_exceptions=False)


def as_user(u: User) -> None:
    STATE["user"] = u


def auth_headers() -> dict:
    """Step-up tokens live for 10 minutes, so mint one per request."""
    user = STATE["user"]
    if user is None:
        return {}
    return {"x-step-up-token": create_step_up_token(user.id, "*")}


def check(label: str, method: str, url: str, *,
          expected: tuple[int, ...] = (200,), **kw) -> tuple[int, dict | list]:
    headers = kw.pop("headers", {})
    headers = {**auth_headers(), **headers}
    try:
        r = client.request(method, url, headers=headers, **kw)
    except Exception:
        RESULTS.append((label, f"{method} {url}", 0, traceback.format_exc()[-300:], False))
        return 0, {}
    try:
        body = r.json()
    except Exception:
        body = {}
    ok = r.status_code in expected
    detail = "" if ok else str(body)[:220]
    RESULTS.append((label, f"{method} {url}", r.status_code, detail, ok))
    return r.status_code, body


def now() -> datetime:
    return datetime.now(timezone.utc)


def iso(delta: timedelta) -> str:
    return (now() + delta).isoformat()


# ============================================================================
# Seed
# ============================================================================

def seed(db) -> dict:
    tag = f"m6test-{int(now().timestamp())}"
    region = Region(code=f"R{tag[-6:]}", name=f"Region {tag}")
    db.add(region); db.flush()
    county = County(region_id=region.id, code=f"C{tag[-6:]}", name=f"County {tag}")
    db.add(county); db.flush()
    inst = Institution(name=f"Inst {tag}", code=f"I{tag[-8:]}", type="UNIVERSITY",
                       county_id=county.id, status="active")
    db.add(inst); db.flush()
    school = School(institution_id=inst.id, name=f"School {tag}", code=f"S{tag[-8:]}")
    db.add(school); db.flush()
    course = Course(school_id=school.id, name=f"Course {tag}", code=f"CO{tag[-8:]}")
    db.add(course); db.flush()
    unit = Unit(course_id=course.id, name=f"Unit {tag}", code=f"U{tag[-8:]}")
    db.add(unit); db.flush()
    year = AcademicYear(institution_id=inst.id, name=f"Y{tag[-6:]}",
                        start_date=date(2026, 1, 1), end_date=date(2026, 12, 31),
                        status="active")
    db.add(year); db.flush()
    sem = Semester(academic_year_id=year.id, number=1, name=f"Sem {tag[-6:]}",
                   start_date=date(2026, 1, 1), end_date=date(2026, 6, 30),
                   status="active")
    db.add(sem); db.flush()

    def mk(email, utype, **kw):
        u = User(first_name="Test", last_name=utype.title()[:8], email=email,
                 password_hash="x", user_type=utype, account_status="active",
                 email_verified=True, institution_id=inst.id, **kw)
        db.add(u); db.flush()
        return u

    admin = mk(f"admin-{tag}@t.io", "admin")
    # An appeal must be decided by a *different* administrator than the one
    # who decided the original case.
    admin2 = mk(f"admin2-{tag}@t.io", "admin")
    lecturer = mk(f"lect-{tag}@t.io", "lecturer",
                  institutional_email=f"lect-{tag}@inst.io")
    student = mk(f"stud-{tag}@t.io", "student", registration_number=f"REG{tag[-6:]}")
    mentor_user = mk(f"mentor-{tag}@t.io", "student",
                     registration_number=f"MREG{tag[-5:]}")
    candidate_user = mk(f"cand-{tag}@t.io", "student",
                        registration_number=f"CREG{tag[-5:]}")
    external = mk(f"ext-{tag}@t.io", "external")

    for code, name, klass in (("super_admin", "Super Admin", "platform"),
                              ("platform_admin", "Platform Admin", "platform"),
                              ("mentorship_admin", "Mentorship Admin", "platform")):
        role = db.query(Role).filter(Role.code == code).first()
        if not role:
            role = Role(code=code, name=name, role_class=klass)
            db.add(role); db.flush()
        db.add(UserRole(user_id=admin.id, role_id=role.id, status="active",
                        jurisdiction_type="platform"))
        if code == "super_admin":
            db.add(UserRole(user_id=admin2.id, role_id=role.id, status="active",
                            jurisdiction_type="platform"))

    db.add(LecturerAffiliation(
        user_id=lecturer.id, institution_id=inst.id,
        institutional_email=f"lect-{tag}@inst.io", title="Dr",
        referee_name="Ref", referee_phone="0700000000",
        referee_relationship="HOD", verification_status="verified"))

    for u in (student, mentor_user, candidate_user):
        db.add(StudentEnrollment(user_id=u.id, institution_id=inst.id,
                                 course_id=course.id, academic_year_id=year.id,
                                 semester_id=sem.id, status="active",
                                 start_date=date(2026, 1, 1)))
        db.add(UnitMembership(user_id=u.id, unit_id=unit.id, semester_id=sem.id,
                              status="active", confirmation_status="confirmed"))
        # The access gate needs a live subscription for write access.
        db.add(Subscription(subscriber_type="solo", user_id=u.id,
                            plan_type="monthly", status="trial",
                            period_start=now() - timedelta(days=1),
                            period_end=now() + timedelta(days=30),
                            base_amount=0, total_amount=0, currency="KES",
                            preferred_provider="manual"))
    db.commit()

    group = Group(name=f"Study Group {tag}", slug=f"study-group-{tag}",
                  group_type="academic", status="active", visibility="private",
                  institution_id=inst.id, school_id=school.id,
                  course_id=course.id, academic_year_id=year.id,
                  semester_id=sem.id, subscription_status="trial",
                  creator_id=student.id, is_provisional=False,
                  member_count=2, max_members=60)
    db.add(group); db.flush()
    db.add(GroupMembership(group_id=group.id, user_id=student.id,
                           status="active", joined_at=now()))
    db.add(GroupMembership(group_id=group.id, user_id=mentor_user.id,
                           status="active", joined_at=now()))
    db.add(GroupOfficial(group_id=group.id, user_id=student.id, position="leader",
                        status="active", term_start=now()))

    external_row = ExternalUser(user_id=external.id, external_user_type="alumni",
                                email=f"ext-{tag}@t.io", full_name="External Test",
                                verification_status="unverified",
                                profile_visibility="public")
    db.add(external_row)
    db.commit()
    return {
        "tag": tag, "region": region, "county": county, "inst": inst,
        "school": school, "course": course, "unit": unit, "year": year,
        "sem": sem, "admin": admin, "admin2": admin2,
        "lecturer": lecturer, "student": student,
        "mentor_user": mentor_user, "candidate_user": candidate_user,
        "group": group, "external": external, "external_row": external_row,
    }


def cleanup(db, ctx) -> None:
    try:
        for key in ("student", "mentor_user", "candidate_user", "lecturer",
                    "admin", "admin2", "external"):
            u = ctx.get(key)
            if u:
                db.delete(u)
        db.commit()
        db.delete(ctx["inst"]); db.commit()
        db.delete(ctx["county"]); db.commit()
        db.delete(ctx["region"]); db.commit()
    except Exception:
        db.rollback()


# ============================================================================
# Scenario — Projects & Innovation (006)
# ============================================================================

def scenario_projects(db, ctx, ids: dict) -> None:
    admin, student, lecturer = ctx["admin"], ctx["student"], ctx["lecturer"]
    mentor_user = ctx["mentor_user"]
    unit, sem = ctx["unit"], ctx["sem"]
    as_user(student)

    code, p = check("projects: create", "POST", "/projects", expected=(201,), json={
        "title": f"Capstone {ctx['tag']}", "description": "A test project.",
        "project_type": "academic", "visibility": "institution",
        "unit_id": unit.id, "semester_id": sem.id, "domain": "computing",
        "tags": ["ai"], "recruitment_modes": ["open"],
        "origin": "student_initiated", "supervisor_id": lecturer.id,
    })
    pid = p.get("id") if isinstance(p, dict) else None
    ids["project_id"] = pid
    check("projects: list", "GET", "/projects")
    check("projects: get", "GET", f"/projects/{pid}")
    check("projects: context", "GET", f"/projects/{pid}/context")
    check("projects: update", "PATCH", f"/projects/{pid}", json={
        "description": "Updated.", "tags": ["ai", "ml"]})
    check("projects: visibility", "POST", f"/projects/{pid}/visibility",
          json={"visibility": "institution"})
    check("projects: activate", "POST", f"/projects/{pid}/activate")

    # Team
    check("projects: members", "GET", f"/projects/{pid}/members")
    code, inv = check("projects: invite", "POST", f"/projects/{pid}/invitations",
                      expected=(201,), json={"invitee_id": mentor_user.id,
                                             "proposed_role": "developer"})
    inv_id = inv.get("id") if isinstance(inv, dict) else None
    ids["invitation_id"] = inv_id
    if inv_id:
        as_user(mentor_user)
        check("projects: respond invitation", "POST",
              f"/project-invitations/{inv_id}/respond", json={"accept": True})
        as_user(student)
    code, inv2 = check("projects: invite #2", "POST", f"/projects/{pid}/invitations",
                       expected=(201,), json={"invitee_id": ctx["candidate_user"].id,
                                              "proposed_role": "tester"})
    if isinstance(inv2, dict) and inv2.get("id"):
        check("projects: withdraw invitation", "POST",
              f"/project-invitations/{inv2['id']}/withdraw")
    check("projects: add member", "POST", f"/projects/{pid}/members",
          expected=(201, 409), json={"user_id": lecturer.id,
                                     "roles": ["researcher"]})
    check("projects: roles", "POST", f"/projects/{pid}/roles",
          json={"user_id": mentor_user.id, "roles": ["designer"],
                "replace": True})
    check("projects: team history", "GET", f"/projects/{pid}/team-history")
    check("projects: team status", "POST", f"/projects/{pid}/team-status?status=open")

    # Workspace
    check("projects: discussion", "POST", f"/projects/{pid}/discussions",
          expected=(201,), json={"topic": "Kick-off", "content": "Hello team."})
    check("projects: discussions", "GET", f"/projects/{pid}/discussions")
    code, f = check("projects: file", "POST", f"/projects/{pid}/files",
                    expected=(201,), json={"original_name": "design.pdf",
                                           "content_type": "application/pdf",
                                           "size_bytes": 1024})
    file_id = f.get("id") if isinstance(f, dict) else None
    ids["file_id"] = file_id
    check("projects: files", "GET", f"/projects/{pid}/files")
    check("projects: scan result", "POST",
          f"/project-files/{file_id}/scan-result?status=clean")
    code, t = check("projects: task", "POST", f"/projects/{pid}/tasks",
                    expected=(201,), json={"title": "Draft outline",
                                           "assignee_id": student.id,
                                           "priority": "high"})
    task_id = t.get("id") if isinstance(t, dict) else None
    ids["project_task_id"] = task_id
    check("projects: tasks", "GET", f"/projects/{pid}/tasks")
    check("projects: update task", "PATCH", f"/project-tasks/{task_id}",
          json={"status": "in_progress"})
    check("projects: announcement", "POST", f"/projects/{pid}/announcements",
          expected=(201,), json={"title": "Meeting", "content": "Tomorrow 10am."})
    check("projects: progress", "POST", f"/projects/{pid}/progress",
          expected=(201,), json={"content": "First draft complete."})
    check("projects: progress timeline", "GET", f"/projects/{pid}/progress")

    # Milestones
    code, m = check("projects: milestone", "POST", f"/projects/{pid}/milestones",
                    expected=(201,), json={"title": "Prototype",
                                           "deadline": iso(timedelta(days=30))})
    mid = m.get("id") if isinstance(m, dict) else None
    ids["project_milestone_id"] = mid
    check("projects: milestones", "GET", f"/projects/{pid}/milestones")
    check("projects: complete milestone", "POST",
          f"/project-milestones/{mid}/complete", json={"evidence": {"note": "done"}})
    as_user(admin)
    check("projects: review milestone", "POST",
          f"/project-milestones/{mid}/review", json={"accepted": True})
    as_user(student)

    # Documentation
    code, d = check("projects: doc upsert", "PUT", f"/projects/{pid}/documentation",
                    json={"doc_kind": "structured", "section": "proposal",
                          "content": "Project proposal."})
    doc_id = d.get("id") if isinstance(d, dict) else None
    ids["doc_id"] = doc_id
    check("projects: docs", "GET", f"/projects/{pid}/documentation")
    check("projects: doc versions", "GET",
          f"/project-documentation/{doc_id}/versions")
    as_user(admin)
    check("projects: doc review", "POST", f"/project-documentation/{doc_id}/review",
          json={"accepted": True, "notes": "fine"})
    as_user(student)

    # Submissions + evaluation
    code, sub = check("projects: submission", "POST", f"/projects/{pid}/submissions",
                      expected=(201,), json={"files": [{"name": "final.pdf"}],
                                             "notes": "First draft."})
    sub_id = sub.get("id") if isinstance(sub, dict) else None
    ids["submission_id"] = sub_id
    check("projects: submissions", "GET", f"/projects/{pid}/submissions")
    check("projects: update submission", "PATCH", f"/project-submissions/{sub_id}",
          json={"notes": "Revised."})
    check("projects: mark submission", "POST",
          f"/project-submissions/{sub_id}/mark", json={"reason": "Ready to grade."})
    check("projects: lock submission", "POST",
          f"/project-submissions/{sub_id}/lock")

    as_user(admin)
    code, ev = check("projects: evaluator", "POST", f"/projects/{pid}/evaluators",
                     expected=(201,), json={"evaluator_id": lecturer.id,
                                            "submission_id": sub_id,
                                            "rubric": [{"name": "quality",
                                                        "max": 10}]})
    eval_id = ev.get("id") if isinstance(ev, dict) else None
    ids["project_evaluation_id"] = eval_id

    as_user(lecturer)
    check("projects: evaluation submit", "POST",
          f"/project-evaluations/{eval_id}/submit", json={
              "criteria": [{"name": "quality", "score": 7, "max": 10}],
              "feedback": "Good.", "decision": "pass"})

    as_user(student)
    check("projects: evaluation appeal", "POST",
          f"/project-evaluations/{eval_id}/appeal",
          json={"reason": "Score seems low for the work delivered."})
    as_user(admin)
    check("projects: appeal decide", "POST",
          f"/project-evaluations/{eval_id}/appeal/decide",
          json={"outcome": "confirmed"})
    check("projects: contribution", "POST",
          f"/project-evaluations/{eval_id}/contributions", expected=(201,),
          json={"member_id": student.id, "score": 8.0, "max_score": 10.0,
                "justification": "Strong contribution."})
    check("projects: evaluation records", "GET", f"/projects/{pid}/evaluations")

    # Peer rating + portfolio. A portfolio entry may only reference a
    # completed project, so drive the project to completion first.
    as_user(student)
    check("projects: peer rating", "POST", f"/projects/{pid}/peer-ratings",
          expected=(201, 400, 403, 409), json={"ratee_id": mentor_user.id,
                                               "rating": 4.5})
    check("projects: submit to complete", "POST", f"/projects/{pid}/submit",
          expected=(200, 409))
    check("projects: complete", "POST", f"/projects/{pid}/complete",
          expected=(200, 409))
    code, item = check("portfolio: add", "POST", "/portfolio/items",
                       expected=(201, 409), json={"project_id": pid,
                                                  "title": "Capstone entry",
                                                  "visibility": "public"})
    item_id = item.get("id") if isinstance(item, dict) else None
    ids["portfolio_item_id"] = item_id
    check("portfolio: list", "GET", "/portfolio/items")
    if item_id:
        check("portfolio: visibility", "POST",
              f"/portfolio/items/{item_id}/visibility", json={"visibility": "public"})
        check("portfolio: share", "POST", f"/portfolio/items/{item_id}/share",
              json={"share_with": [ctx["inst"].id]})
        check("portfolio: unshare", "POST", f"/portfolio/items/{item_id}/unshare")
        # Verification is a supervisor/administrator duty, not the owner's.
        as_user(lecturer)
        code, v = check("portfolio: verify", "POST",
                        f"/portfolio/items/{item_id}/verify?method=supervisor",
                        expected=(200, 400))
        vcode = v.get("verification_code") if isinstance(v, dict) else None
        if vcode:
            check("portfolio: verify by code", "GET", f"/portfolio/verify/{vcode}")
        as_user(student)

    # Innovation — problems
    code, prob = check("problems: create", "POST", "/problems", expected=(201,),
                       json={"title": "Water access", "description": "Rural water.",
                             "domain": "environment", "origin_type": "student"})
    prob_id = prob.get("id") if isinstance(prob, dict) else None
    ids["problem_id"] = prob_id
    check("problems: browse", "GET", "/problems")
    as_user(admin)
    check("problems: validate", "POST", f"/problems/{prob_id}/validate",
          json={"approved": True, "make_public": True})
    as_user(student)
    check("problems: claim", "POST", f"/problems/{prob_id}/claim")
    check("problems: link", "POST", f"/problems/{prob_id}/link/{pid}")
    as_user(admin)
    check("problems: addressed", "POST", f"/problems/{prob_id}/addressed")

    # Innovation — challenges
    code, ch = check("challenges: create", "POST", "/challenges", expected=(201,),
                     json={"title": "Hack 2026", "description": "Build something.",
                           "domain": "computing", "institution_id": ctx["inst"].id})
    ch_id = ch.get("id") if isinstance(ch, dict) else None
    ids["challenge_id"] = ch_id
    check("challenges: configure", "PATCH", f"/challenges/{ch_id}", json={
        "rules": "Be nice.", "max_team_size": 4,
        "rubric": [{"name": "innovation", "max": 10}],
        "registration_opens_at": iso(timedelta(days=-1)),
        "registration_closes_at": iso(timedelta(days=10))})
    check("challenges: publish", "POST", f"/challenges/{ch_id}/publish")

    as_user(student)
    check("challenges: register", "POST", f"/challenges/{ch_id}/register")
    code, cteam = check("challenges: team", "POST", f"/challenges/{ch_id}/teams",
                        expected=(201,), json={"name": "Team Alpha",
                                               "project_id": pid})
    cteam_id = cteam.get("id") if isinstance(cteam, dict) else None
    ids["challenge_team_id"] = cteam_id
    as_user(mentor_user)
    check("challenges: team join", "POST", f"/challenge-teams/{cteam_id}/join",
          json={"role": "developer"})

    as_user(student)
    code, csub = check("challenges: submit", "POST",
                       f"/challenges/{ch_id}/submissions", expected=(201,),
                       json={"team_id": cteam_id, "title": "Submission",
                             "summary": "Our entry."})
    csub_id = csub.get("id") if isinstance(csub, dict) else None
    ids["challenge_submission_id"] = csub_id

    as_user(admin)
    code, expert = check("challenges: expert", "POST",
                         f"/challenges/{ch_id}/experts", expected=(201,),
                         json={"expert_user_id": lecturer.id,
                               "panel_role": "expert"})
    expert_id = expert.get("id") if isinstance(expert, dict) else None
    ids["challenge_expert_id"] = expert_id

    as_user(lecturer)
    check("challenges: expert respond", "POST",
          f"/challenge-experts/{expert_id}/respond?accept=true")
    check("challenges: expert review", "POST",
          f"/challenge-submissions/{csub_id}/reviews", expected=(201,),
          json={"criteria": [{"name": "innovation", "score": 8, "max": 10}]})
    as_user(admin)
    check("challenges: aggregate", "POST", f"/challenges/{ch_id}/aggregate")

    # Testing, awards, incubation
    as_user(student)
    code, tp = check("projects: test plan", "POST", f"/projects/{pid}/test-plans",
                     expected=(201,), json={"title": "Smoke tests",
                                            "test_cases": [{"name": "t1"}]})
    tp_id = tp.get("id") if isinstance(tp, dict) else None
    ids["test_plan_id"] = tp_id
    check("projects: test run", "POST", f"/projects/{pid}/test-runs",
          expected=(201,), json={"test_plan_id": tp_id,
                                 "results": [{"name": "t1", "status": "passed"}]})
    check("projects: test runs", "GET", f"/projects/{pid}/test-runs")

    as_user(admin)
    code, award = check("awards: issue", "POST", "/awards", expected=(201,),
                        json={"title": "Best Project", "award_type": "recognition",
                              "project_id": pid, "recipient_user_id": student.id})
    award_id = award.get("id") if isinstance(award, dict) else None
    acode = award.get("verification_code") if isinstance(award, dict) else None
    ids["award_id"] = award_id
    if acode:
        check("awards: verify", "GET", f"/awards/verify/{acode}")
    check("awards: history", "GET", "/awards")

    code, ref = check("projects: incubation", "POST", f"/projects/{pid}/incubation",
                      expected=(201,), json={"program_name": "Incubator 2026",
                                             "milestones": [{"name": "m1"}]})
    ref_id = ref.get("id") if isinstance(ref, dict) else None
    ids["incubation_id"] = ref_id
    check("projects: incubation milestone", "POST",
          f"/incubation/{ref_id}/milestone",
          json={"milestone_index": 0, "status": "in_progress"})

    # Showcase + sponsorship
    as_user(student)
    code, pc = check("showcase: pitch card", "PUT", f"/projects/{pid}/pitch-card",
                     json={"public_title": "Capstone 2026",
                           "public_summary": "An AI capstone.",
                           "seeking": ["funding"]})
    ids["pitch_card_id"] = pc.get("id") if isinstance(pc, dict) else None
    check("showcase: browse", "GET", "/showcase")
    code, pub = check("showcase: request publication", "POST",
                      f"/projects/{pid}/publication-requests", expected=(201,))
    pub_id = pub.get("id") if isinstance(pub, dict) else None
    if pub_id:
        check("showcase: team consent", "POST",
              f"/publication-requests/{pub_id}/consent", json={"granted": True})
        as_user(admin)
        check("showcase: institution review", "POST",
              f"/publication-requests/{pub_id}/institution-review",
              json={"approved": True, "notes": "ok"})
        check("showcase: platform publish", "POST",
              f"/publication-requests/{pub_id}/publish",
              json={"approved": True, "notes": "ok"})
        as_user(student)
        check("showcase: unpublish", "POST", f"/projects/{pid}/unpublish",
              json={"reason": "Needs a final polish.", "forced": False})

    as_user(admin)
    code, sp = check("showcase: sponsorship", "POST", f"/projects/{pid}/sponsorships",
                     expected=(201,), json={
                         "sponsor_external_user_id": ctx["external_row"].id,
                         "support_type": "financial", "amount": 50000.0,
                         "currency": "KES", "description": "Seed funding"})
    sp_id = sp.get("id") if isinstance(sp, dict) else None
    ids["sponsorship_id"] = sp_id
    check("showcase: acknowledge", "POST", f"/sponsorships/{sp_id}/acknowledge")
    code, seat = check("showcase: convene seating", "POST",
                       f"/sponsorships/{sp_id}/seating", expected=(201,),
                       json={"scheduled_at": iso(timedelta(days=3)),
                             "participants": [{"name": "Sponsor"}]})
    seat_id = seat.get("id") if isinstance(seat, dict) else None
    if seat_id:
        check("showcase: seating outcome", "POST",
              f"/sponsorship-seatings/{seat_id}/outcome",
              json={"outcomes": "Agreed to fund."})
    code, letter = check("showcase: agreement", "POST",
                         f"/sponsorships/{sp_id}/agreement", expected=(201,),
                         json={"contents": {"clauses": ["a"]}})
    letter_id = letter.get("id") if isinstance(letter, dict) else None
    ids["letter_id"] = letter_id
    if letter_id:
        as_user(student)
        check("showcase: forward agreement", "POST",
              f"/agreements/{letter_id}/forward")
        as_user(admin)
    check("showcase: witness", "POST", f"/sponsorships/{sp_id}/witness",
          json={"letter_id": letter_id})
    check("showcase: dashboard", "GET", f"/sponsorships/{sp_id}/dashboard")
    check("showcase: terminate", "POST", f"/sponsorships/{sp_id}/terminate",
          json={"reason": "Sponsorship concluded."})

    # AI helpers — need a pass first; without a provider they must degrade
    # to a clean error, never a 500.
    as_user(student)
    check("productivity: ai pass (project scenario)", "POST", "/ai/passes",
          expected=(201,), json={"tier": "student_daily"})
    ai_ok = (200, 201, 402, 403, 502, 503)
    check("projects: ai ideas", "POST", "/projects/ai/ideas",
          json={"domain": "computing", "count": 2}, expected=ai_ok)
    check("projects: ai plan", "POST", f"/projects/{pid}/ai/plan", expected=ai_ok)
    check("projects: ai code", "POST", f"/projects/{pid}/ai/code",
          json={"question": "How to sort?", "language": "python"}, expected=ai_ok)
    check("projects: ai tests", "POST", f"/projects/{pid}/ai/tests",
          json={"description": "Sorting function."}, expected=ai_ok)
    check("projects: ai presentation", "POST", f"/projects/{pid}/ai/presentation",
          expected=ai_ok)
    check("projects: ai summary", "POST", f"/projects/{pid}/ai/summary",
          expected=ai_ok)
    check("projects: ai doc review", "POST",
          f"/project-documentation/{doc_id}/ai/review", expected=ai_ok)

    # Lifecycle tail
    code, p2 = check("projects: create #2", "POST", "/projects", expected=(201,),
                     json={"title": f"Second {ctx['tag']}",
                           "project_type": "research", "visibility": "private"})
    pid2 = p2.get("id") if isinstance(p2, dict) else None
    ids["project_id_2"] = pid2
    if pid2:
        check("projects: submit #2", "POST", f"/projects/{pid2}/submit",
              expected=(200, 409))
        check("projects: complete #2", "POST", f"/projects/{pid2}/complete",
              expected=(200, 409))
        check("projects: archive #2", "POST", f"/projects/{pid2}/archive",
              expected=(200, 409), json={"reason": "Wrapping up the project."})
        check("projects: reopen #2", "POST", f"/projects/{pid2}/reopen",
              expected=(200, 409), json={"reason": "Continuing the work."})
        check("projects: cancel #2", "POST", f"/projects/{pid2}/cancel",
              expected=(200, 409), json={"reason": "Not needed any more."})
    as_user(admin)
    check("projects: auto archive", "POST", "/projects/system/auto-archive")


# ============================================================================
# Scenario — Mentorship (008)
# ============================================================================

def scenario_mentorship(db, ctx, ids: dict) -> None:
    admin, student = ctx["admin"], ctx["student"]
    mentor_user = ctx["mentor_user"]

    as_user(admin)
    code, prof = check("mentors: internal profile", "POST", "/mentors/internal",
                       expected=(201,), json={
                           "user_id": mentor_user.id,
                           "display_name": "Peer Mentor",
                           "headline": "Peer mentor",
                           "expertise_fields": ["algorithms"],
                           "domains": ["computing"],
                           "mentorship_types": ["academic"]})
    mp_id = prof.get("id") if isinstance(prof, dict) else None
    ids["mentor_profile_id"] = mp_id
    if mp_id:
        check("mentors: get", "GET", f"/mentors/{mp_id}")
    check("mentors: directory", "GET", "/mentors")

    code, extprof = check("mentors: external profile", "POST", "/mentors/external",
                          expected=(201,), json={
                              "external_user_id": ctx["external_row"].id,
                              "display_name": "External Mentor",
                              "headline": "Industry mentor",
                              "expertise_fields": ["finance"]})
    if isinstance(extprof, dict) and extprof.get("id"):
        check("mentors: approve external", "POST",
              f"/mentors/{extprof['id']}/approve", json={"approved": True})

    check("mentors: update", "PATCH", f"/mentors/{mp_id}",
          json={"headline": "Peer mentor (updated)"})
    check("mentors: competency", "POST", f"/mentors/{mp_id}/competency",
          json={"theory": "advanced", "practical": "competent"})
    check("mentors: availability", "PUT", f"/mentors/{mp_id}/availability",
          json={"slots": [{"day_of_week": 1, "start_time": "09:00",
                           "end_time": "11:00", "slot_type": "open"}]})

    # Certification pipeline (candidate discovery depends on seeded data,
    # so the chained steps are tolerant when no candidate is surfaced).
    check("mentors: identify candidates", "POST",
          "/mentor-candidates/identify?limit=10")
    loose = (200, 201, 400, 403, 404, 409, 422)
    check("mentors: invite candidate", "POST",
          f"/mentor-candidates/{uuid.uuid4()}/invite", expected=loose)
    check("mentors: candidate progress", "GET",
          f"/mentor-candidates/{uuid.uuid4()}/progress", expected=loose)
    check("mentors: maintenance", "POST", "/mentors/system/maintenance")

    # The seeded mentor is normally reached via the certification pathway;
    # promote it directly so the runtime flows below can be exercised.
    row = db.query(MentorProfile).filter(MentorProfile.id == mp_id).first()
    if row:
        row.certification_status = "certified"
        row.certification_granted_at = now()
        row.certification_expires_at = now() + timedelta(days=365)
        row.is_directory_listed = True
        db.commit()

    as_user(mentor_user)
    check("mentors: my profile", "GET", "/mentors/me/profile", expected=(200, 404))

    # Matching
    as_user(student)
    code, mr = check("mentors: match request", "POST", "/mentor-match-requests",
                     expected=(201,), json={
                         "mentorship_type": "academic",
                         "need_profile": "Need help with algorithms",
                         "expertise_needed": ["algorithms"]})
    mr_id = mr.get("id") if isinstance(mr, dict) else None
    ids["match_request_id"] = mr_id
    check("mentors: suggestions", "GET",
          f"/mentor-match-requests/{mr_id}/suggestions")
    check("mentors: decide match", "POST", f"/mentor-match-requests/{mr_id}/decide",
          expected=(200, 400, 409), json={"mentor_profile_id": mp_id})

    # Individual mentorship
    code, rel = check("mentorships: request", "POST", "/mentorships", expected=(201,),
                      json={"mentor_profile_id": mp_id,
                            "scope": "Weekly algorithm coaching",
                            "mentorship_type": "academic"})
    rel_id = rel.get("id") if isinstance(rel, dict) else None
    ids["relationship_id"] = rel_id
    if rel_id:
        as_user(mentor_user)
        check("mentorships: respond", "POST", f"/mentorships/{rel_id}/respond",
              json={"accept": True})
        as_user(student)
        check("mentorships: list", "GET", "/mentorships")
        check("mentorships: list as mentor", "GET", "/mentorships?as_mentor=true")
        check("mentorships: change scope", "POST", f"/mentorships/{rel_id}/scope",
              json={"scope": "Weekly algorithm and data-structure coaching"})

        # Sessions
        code, sess = check("mentorships: propose session", "POST",
                           "/mentorship-sessions", expected=(201,), json={
                               "relationship_id": rel_id,
                               "scheduled_at": iso(timedelta(days=2)),
                               "mode": "virtual", "title": "Session 1"})
        sess_id = sess.get("id") if isinstance(sess, dict) else None
        ids["session_id"] = sess_id
        if sess_id:
            check("mentorships: sessions", "GET",
                  f"/mentorship-sessions?relationship_id={rel_id}")
            as_user(mentor_user)
            check("mentorships: confirm session", "POST",
                  f"/mentorship-sessions/{sess_id}/confirm")
            check("mentorships: reschedule session", "POST",
                  f"/mentorship-sessions/{sess_id}/reschedule",
                  json={"scheduled_at": iso(timedelta(days=3)),
                        "reason": "Conflict"})
            check("mentorships: conduct session", "POST",
                  f"/mentorship-sessions/{sess_id}/conduct",
                  json={"notes": "Covered sorting.", "follow_up_items": []})
            check("mentorships: session notes", "GET",
                  f"/mentorship-sessions/{sess_id}/notes")
            check("mentorships: complete session", "POST",
                  f"/mentorship-sessions/{sess_id}/complete")
        as_user(student)

        # Goals
        code, goal = check("mentorships: propose goal", "POST",
                           "/mentorship-goals", expected=(201,), json={
                               "title": "Solve 50 problems",
                               "relationship_id": rel_id,
                               "milestones": [{"title": "First 10"}]})
        goal_id = goal.get("id") if isinstance(goal, dict) else None
        ids["goal_id"] = goal_id
        if goal_id:
            check("mentorships: goals", "GET",
                  f"/mentorship-goals?relationship_id={rel_id}")
            as_user(mentor_user)
            check("mentorships: confirm goal", "POST",
                  f"/mentorship-goals/{goal_id}/confirm")
            as_user(student)
            check("mentorships: goal progress", "POST",
                  f"/mentorship-goals/{goal_id}/progress",
                  json={"progress_percent": 40})
            check("mentorships: achieve goal", "POST",
                  f"/mentorship-goals/{goal_id}/achieve")

        # Feedback
        check("mentorships: feedback", "POST", "/mentorship-feedback",
              expected=(201,), json={"direction": "student_on_mentor",
                                     "relationship_id": rel_id,
                                     "helpfulness": 5, "relevance": 5,
                                     "comment": "Great sessions."})
        check("mentorships: feedback list", "GET",
              f"/mentorships/{rel_id}/feedback")

        as_user(admin)
        check("mentorships: suspend", "POST", f"/mentorships/{rel_id}/suspend",
              json={"reason": "Pausing for exams."})
        check("mentorships: resume", "POST", f"/mentorships/{rel_id}/resume")
        check("mentorships: close", "DELETE", f"/mentorships/{rel_id}/close",
              expected=(200, 400, 403, 409))
        check("mentorships: overdue goals", "POST",
              "/mentorship-goals/system/flag-overdue")

    # Group mentorship
    as_user(student)
    code, gm = check("mentorships: group request", "POST", "/group-mentorships",
                     expected=(201,), json={
                         "group_id": ctx["group"].id,
                         "mentor_profile_id": mp_id, "mode": "three_day_window",
                         "proposed_start": iso(timedelta(days=5)),
                         "short_term_goals": [{"title": "Exam prep"}]})
    gm_id = gm.get("id") if isinstance(gm, dict) else None
    ids["group_engagement_id"] = gm_id
    if gm_id:
        as_user(mentor_user)
        check("mentorships: group respond", "POST",
              f"/group-mentorships/{gm_id}/respond", json={"accept": True})
        as_user(student)
        check("mentorships: group consent", "POST",
              f"/group-mentorships/{gm_id}/consent", json={"granted": True})
        as_user(mentor_user)
        check("mentorships: group start", "POST",
              f"/group-mentorships/{gm_id}/start")
        # Extensions and no-show reports belong to the group coordinator.
        as_user(student)
        check("mentorships: group extension", "POST",
              f"/group-mentorships/{gm_id}/extension", expected=(201, 400, 409),
              json={"new_end": iso(timedelta(days=120))})
        check("mentorships: group no-show", "POST",
              f"/group-mentorships/{gm_id}/no-show", expected=(200, 400, 409))
        as_user(mentor_user)
        check("mentorships: group list", "GET", "/group-mentorships")
        check("mentorships: group conclude", "POST",
              f"/group-mentorships/{gm_id}/conclude", expected=(200, 400, 403, 409))

    # Evaluation programme
    as_user(admin)
    check("mentors: schedule evaluations", "POST", "/mentor-evaluations/system/schedule")
    code, ev = check("mentors: trigger evaluation", "POST",
                     f"/mentors/{mp_id}/evaluations", expected=(201,),
                     json={"reason": "Scheduled programme review."})
    ev_id = ev.get("id") if isinstance(ev, dict) else None
    ids["mentor_evaluation_id"] = ev_id
    if ev_id:
        check("mentors: record evaluation", "POST",
              f"/mentor-evaluations/{ev_id}/record",
              json={"area_scores": {"relevance": 4}, "outcome": "suspend",
                    "feedback_summary": "Solid, with gaps."})
        as_user(mentor_user)
        check("mentors: respond evaluation", "POST",
              f"/mentor-evaluations/{ev_id}/respond",
              json={"response": "Acknowledged."})
        check("mentors: appeal evaluation", "POST",
              f"/mentor-evaluations/{ev_id}/appeal", expected=(201,),
              json={"reason": "The outcome is disproportionate to the review."})
        as_user(admin)
        check("mentors: evaluations", "GET", "/mentor-evaluations")
        check("mentors: finalize evaluation", "POST",
              f"/mentor-evaluations/{ev_id}/finalize", expected=(200, 409))
        check("mentors: evaluations mine", "GET", "/mentor-evaluations?mine=true")
        check("mentors: feedback summary", "GET",
              f"/mentors/{mp_id}/feedback-summary")
        check("mentors: ai economy", "GET", f"/mentors/{mp_id}/ai-economy")

    # Analytics + moderation
    check("mentors: analytics", "GET", "/mentorship/analytics")
    as_user(student)
    check("mentors: access", "GET", "/mentorship/access")
    if ids.get("relationship_id"):
        check("mentors: misconduct report", "POST", "/mentorship/moderation/report",
              expected=(200, 400, 403),
              json={"relationship_id": ids["relationship_id"],
                    "summary": "Test report."})
    as_user(admin)
    code, inv = check("mentors: open investigation", "POST",
                      "/mentorship/investigations", expected=(201,),
                      json={"reported_against_user_id": mentor_user.id,
                            "summary": "Test investigation.",
                            "mentor_profile_id": mp_id})
    if isinstance(inv, dict) and inv.get("id"):
        check("mentors: investigation access", "POST",
              f"/mentorship/investigations/{inv['id']}/access",
              json={"justification": "Needed to complete the review of evidence."})
        check("mentors: investigation resolve", "POST",
              f"/mentorship/investigations/{inv['id']}/resolve",
              json={"outcome": "no_action", "notes": "Insufficient evidence."})

    # Certification lifecycle tails
    check("mentors: renew", "POST", f"/mentors/{mp_id}/renew",
          expected=(200, 400, 409), json={"training_updated": True})
    check("mentors: suspend", "POST", f"/mentors/{mp_id}/suspend",
          expected=(200, 400, 409), json={"reason": "Under review."})
    check("mentors: revoke", "POST", f"/mentors/{mp_id}/revoke",
          expected=(200, 400, 409), json={"reason": "Policy breach."})


# ============================================================================
# Scenario — Student Productivity (010)
# ============================================================================

def scenario_productivity(db, ctx, ids: dict) -> None:
    student, unit = ctx["student"], ctx["unit"]
    as_user(student)

    check("productivity: week", "GET", "/productivity/week")
    code, blk = check("productivity: time block", "POST",
                      "/productivity/time-blocks", expected=(201,), json={
                          "title": "Deep work", "block_type": "study",
                          "start_at": iso(timedelta(hours=1)),
                          "end_at": iso(timedelta(hours=3))})
    blk_id = blk.get("id") if isinstance(blk, dict) else None
    ids["time_block_id"] = blk_id
    check("productivity: time blocks", "GET", "/productivity/time-blocks")
    check("productivity: update block", "PATCH",
          f"/productivity/time-blocks/{blk_id}", json={"title": "Deep work v2"})

    code, plan = check("productivity: study plan", "POST",
                       "/productivity/study-plans", expected=(201,), json={
                           "title": "Exam revision", "unit_id": unit.id,
                           "objectives": "Cover all topics."})
    plan_id = plan.get("id") if isinstance(plan, dict) else None
    ids["study_plan_id"] = plan_id
    code, topic = check("productivity: plan topic", "POST",
                        f"/productivity/study-plans/{plan_id}/topics",
                        expected=(201,), json={"title": "Sorting"})
    topic_id = topic.get("id") if isinstance(topic, dict) else None
    ids["study_topic_id"] = topic_id
    check("productivity: complete topic", "POST",
          f"/productivity/study-plan-topics/{topic_id}/complete")

    code, task = check("productivity: task", "POST", "/productivity/tasks",
                       expected=(201,), json={"title": "Read chapter 3",
                                              "priority": "high"})
    ptask_id = task.get("id") if isinstance(task, dict) else None
    ids["productivity_task_id"] = ptask_id
    check("productivity: tasks", "GET", "/productivity/tasks")
    check("productivity: update task", "PATCH",
          f"/productivity/tasks/{ptask_id}", json={"status": "completed"})

    code, goal = check("productivity: goal", "POST", "/productivity/goals",
                       expected=(201,), json={
                           "title": "Finish revision",
                           "milestones": [{"title": "Unit 1"}]})
    pgoal_id = goal.get("id") if isinstance(goal, dict) else None
    ids["productivity_goal_id"] = pgoal_id
    check("productivity: update goal", "PATCH",
          f"/productivity/goals/{pgoal_id}", json={"category": "academic"})
    check("productivity: flag overdue", "POST",
          "/productivity/goals/system/flag-overdue")

    code, sess = check("productivity: start session", "POST",
                       "/productivity/sessions/start", expected=(201,),
                       json={"unit_id": unit.id, "topic": "Sorting"})
    psess_id = sess.get("id") if isinstance(sess, dict) else None
    ids["productivity_session_id"] = psess_id
    check("productivity: end session", "POST",
          f"/productivity/sessions/{psess_id}/end",
          json={"notes": "Good session.", "effectiveness_rating": 4})
    check("productivity: log retro session", "POST", "/productivity/sessions",
          expected=(201,), json={
              "started_at": iso(timedelta(hours=-4)),
              "ended_at": iso(timedelta(hours=-3)),
              "topic": "Retro study"})
    check("productivity: sessions", "GET", "/productivity/sessions")

    code, rem = check("productivity: reminder", "POST", "/productivity/reminders",
                      expected=(201,), json={"linked_type": "task",
                                             "linked_id": ptask_id,
                                             "remind_at": iso(timedelta(hours=1))})
    rem_id = rem.get("id") if isinstance(rem, dict) else None
    ids["reminder_id"] = rem_id
    check("productivity: snooze reminder", "POST",
          f"/productivity/reminders/{rem_id}/snooze", json={"option": "1h"})
    check("productivity: dismiss reminder", "POST",
          f"/productivity/reminders/{rem_id}/dismiss")
    check("productivity: dispatch reminders", "POST", "/productivity/reminders/dispatch")

    code, mc = check("productivity: missed class", "POST",
                     "/productivity/missed-classes", expected=(201,), json={
                         "topic_overview": "Covered binary trees in detail.",
                         "unit_id": unit.id, "class_title": "Trees"})
    mc_id = mc.get("id") if isinstance(mc, dict) else None
    ids["catchup_id"] = mc_id
    check("productivity: missed classes", "GET", "/productivity/missed-classes")
    check("productivity: discover resources", "POST",
          f"/productivity/missed-classes/{mc_id}/discover",
          expected=(200, 402, 502, 503))
    check("productivity: catch-up task", "POST",
          f"/productivity/missed-classes/{mc_id}/task", expected=(201,),
          json={"due_date": iso(timedelta(days=3))})
    check("productivity: catch-up ai summary", "POST",
          f"/productivity/missed-classes/{mc_id}/ai-summary",
          expected=(200, 402, 502, 503))
    check("productivity: complete catch-up", "POST",
          f"/productivity/missed-classes/{mc_id}/complete")
    check("productivity: notify overdue", "POST",
          "/productivity/missed-classes/system/notify-overdue")

    check("productivity: ai catalogue", "GET", "/ai/catalogue")
    check("productivity: ai allowance", "GET", "/ai/allowance")
    code, apass = check("productivity: ai pass", "POST", "/ai/passes", expected=(201,),
                        json={"tier": "student_daily"})
    ids["ai_pass_id"] = apass.get("id") if isinstance(apass, dict) else None
    check("productivity: ai expire stale", "POST", "/ai/allowance/expire-stale")
    check("productivity: insights", "GET", "/productivity/insights")
    check("productivity: access", "GET", "/productivity/access")

    check("productivity: delete task", "DELETE", f"/productivity/tasks/{ptask_id}")
    check("productivity: delete block", "DELETE",
          f"/productivity/time-blocks/{blk_id}")


# ============================================================================
# Scenario — PWA & External Engagement (013)
# ============================================================================

def scenario_pwa_external(db, ctx, ids: dict) -> None:
    admin, student, project_id = ctx["admin"], ctx["student"], ids.get("project_id")
    ext_user = ctx["external"]
    ext_row = ctx["external_row"]

    # Public onboarding is exercised with a throwaway address.
    code, reg = check("external: register", "POST", "/external/register",
                      expected=(201,), json={
                          "external_user_type": "alumni",
                          "email": f"pwa-{ctx['tag']}@t.io",
                          "full_name": "PWA Registrant"})
    if isinstance(reg, dict) and reg.get("id"):
        ids["external_user_id_public"] = reg["id"]
        check("external: email verified", "POST",
              f"/external/{reg['id']}/email-verified")

    as_user(ext_user)
    check("external: me", "GET", "/external/me")
    check("external: update me", "PATCH", "/external/me",
          json={"organization_name": "Test Org", "location": "Nairobi"})
    check("external: dashboard", "GET", "/external/me/dashboard")
    check("external: submit verification", "POST", "/external/me/verification",
          json={"documents": [{"doc_type": "alumni_record",
                               "file_url": "https://example.com/a.pdf"},
                              {"doc_type": "id",
                               "reference_value": "ID-123"}]})
    check("external: capabilities", "GET", f"/external/{ext_row.id}/capabilities")

    as_user(admin)
    check("external: review verification", "POST",
          f"/external/{ext_row.id}/review",
          json={"decision": "approve", "reviewer_role": "platform"})
    check("external: request reverification", "POST",
          f"/external/{ext_row.id}/request-reverification",
          expected=(200, 400, 409), json={"reason": "Annual re-check."})
    check("external: review registrant", "POST",
          f"/external/{ids.get('external_user_id_public', uuid.uuid4())}/review",
          expected=(200, 400, 409),
          json={"decision": "approve", "reviewer_role": "platform"})
    check("external: expire reverifications", "POST",
          "/external/system/expire-reverifications")

    # Engagement requests (external side)
    as_user(ext_user)
    code, req = check("external: engagement requests", "POST",
                      "/external/engagement-requests",
                      expected=(201, 400, 403), json={
                          "request_type": "contributor", "project_id": project_id,
                          "expertise": ["ml"], "background": "ML engineer",
                          "why_contribute": "I want to help.",
                          "commitment_level": "part-time"})
    req_id = req.get("id") if isinstance(req, dict) else None
    ids["engagement_request_id"] = req_id
    if req_id:
        check("external: withdraw request", "POST",
              f"/external/engagement-requests/{req_id}/withdraw")

    # A second request that an administrator reviews into a relationship.
    code, req2 = check("external: engagement request #2", "POST",
                       "/external/engagement-requests", expected=(201, 400, 403),
                       json={"request_type": "sponsor", "project_id": project_id,
                             "organization_name": "Test Org",
                             "support_type": "financial",
                             "proposed_amount": 20000.0})
    req2_id = req2.get("id") if isinstance(req2, dict) else None
    as_user(admin)
    check("external: review request", "POST",
          f"/engagement-requests/{req2_id}/review", expected=(200, 400, 403, 404),
          json={"accept": True, "reason": "Welcome aboard."})
    code, relrow = check("external: create relationship", "POST",
                         f"/engagement-requests/{req2_id}/relationship",
                         expected=(201, 400, 404, 409), json={
                             "relationship_type": "sponsor",
                             "scope": "Financial support",
                             "duration_days": 180})
    rel_id = relrow.get("id") if isinstance(relrow, dict) else None
    ids["external_relationship_id"] = rel_id
    check("external: expire requests", "POST", "/engagement-requests/system/expire")
    check("external: relationships", "GET", "/external-relationships")
    if rel_id:
        check("external: relay message", "POST",
              f"/external-relationships/{rel_id}/messages", expected=(201, 400, 409),
              json={"content": "Hello from the relay."})
        check("external: relay messages", "GET",
              f"/external-relationships/{rel_id}/messages")
        check("external: relay audit", "GET",
              f"/external-relationships/{rel_id}/audit")
        check("external: renew relationship", "POST",
              f"/external-relationships/{rel_id}/renew",
              expected=(200, 400, 409), json={"duration_days": 90})
        check("external: suspend relationship", "POST",
              f"/external-relationships/{rel_id}/suspend",
              expected=(200, 400, 409), json={"reason": "Paused."})
        check("external: terminate relationship", "POST",
              f"/external-relationships/{rel_id}/terminate",
              expected=(200, 400, 409), json={"reason": "Concluded."})

    # Consent
    as_user(ext_user)
    check("external: record consent", "POST", "/external/consent",
          expected=(201, 400, 403), json={
              "consent_type": "share_contact", "object_type": "project",
              "object_id": project_id or "none"})
    check("external: list consent", "GET", "/external/consent")
    check("external: withdraw consent", "POST", "/external/consent/withdraw",
          expected=(200, 400, 404), json={
              "consent_type": "share_contact", "object_type": "project",
              "object_id": project_id or "none"})

    # Opportunities
    check("external: create opportunity", "POST", "/external/opportunities",
          expected=(201, 400, 403), json={
              "opportunity_type": "internship", "title": "ML Intern",
              "organization_name": "Test Org", "is_remote": True,
              "deadline": iso(timedelta(days=30))})
    check("external: browse opportunities", "GET", "/opportunities")
    check("external: expire opportunities", "POST", "/opportunities/system/expire")

    as_user(student)
    check("external: opportunities for me", "GET", "/opportunities/for-me")

    # The platform-side opportunity review path uses an existing row.
    as_user(admin)
    listing = client.get("/opportunities", headers=auth_headers()).json()
    if isinstance(listing, list) and listing:
        opp_id = listing[0]["id"]
        ids["opportunity_id"] = opp_id
        check("opportunities: review", "POST", f"/opportunities/{opp_id}/review",
              json={"approve": True, "notes": "Looks good."})
        check("opportunities: close", "POST", f"/opportunities/{opp_id}/close",
              json={"reason": "Filled."})

    # Moderation
    code, mod = check("external: moderation", "POST", "/external-moderation",
                      expected=(201,), json={
                          "external_user_id": ext_row.id,
                          "action_type": "warning",
                          "reason": "Test moderation action."})
    mod_id = mod.get("id") if isinstance(mod, dict) else None
    ids["moderation_action_id"] = mod_id
    check("external: moderation queue", "GET", "/external-moderation")
    as_user(ext_user)
    code, app = check("external: moderation appeal", "POST",
                      f"/external-moderation/{mod_id}/appeal",
                      expected=(201, 400, 403, 404), json={"reason": "Unfair."})
    as_user(admin)
    if isinstance(app, dict) and app.get("id"):
        check("external: decide moderation appeal", "POST",
              f"/external-moderation-appeals/{app['id']}/decide",
              json={"outcome": "upheld"})


# ============================================================================
# Scenario — System Administration (014)
# ============================================================================

def scenario_admin_platform(db, ctx, ids: dict) -> None:
    admin = ctx["admin"]
    as_user(admin)

    # Pricing
    check("admin: list fees", "GET", "/admin/financial/fees")
    code, fee = check("admin: set fee", "POST", "/admin/financial/fees", json={
        "fee_name": "extra_member_fee", "amount": 25.0,
        "environment": "staging", "reason": "Cost review adjustment."})
    fee_id = fee.get("id") if isinstance(fee, dict) else None
    ids["fee_schedule_id"] = fee_id
    check("admin: fee history", "GET",
          "/admin/financial/fees/extra_member_fee/history?environment=staging")
    check("admin: active fee", "GET",
          "/admin/financial/fees/extra_member_fee/active?environment=staging")
    check("admin: verify amount", "POST", "/admin/financial/fees/verify-amount",
          json={"fee_name": "extra_member_fee", "amount": 25.0,
                "environment": "staging"})
    if fee_id:
        check("admin: review fee", "POST",
              f"/admin/financial/fees/{fee_id}/review")
    check("admin: activate due fees", "POST",
          "/admin/financial/fees/system/activate-due")
    check("admin: review due fees", "POST",
          "/admin/financial/fees/system/review-due")
    if fee_id:
        check("admin: delete fee", "DELETE", f"/admin/financial/fees/{fee_id}",
              json={"reason": "Superseded by a new schedule."})

    # Environment configuration
    check("admin: list environments", "GET", "/admin/financial/environments")
    code, env = check("admin: set environment", "POST",
                      "/admin/financial/environments", json={
                          "config_key": "MPESA_CALLBACK_URL",
                          "value": "https://example.com/cb",
                          "environment": "staging", "provider": "mpesa"})
    env_id = env.get("id") if isinstance(env, dict) else None
    ids["environment_config_id"] = env_id
    check("admin: get environment", "GET",
          "/admin/financial/environments/MPESA_CALLBACK_URL?environment=staging")
    check("admin: due review", "GET", "/admin/financial/environments/due-review")
    if env_id:
        check("admin: rotate environment", "POST",
              f"/admin/financial/environments/{env_id}/rotate",
              json={"new_value": "https://example.com/cb2", "reason": "Rotation."})
        check("admin: review environment", "POST",
              f"/admin/financial/environments/{env_id}/review")
    check("admin: review cycle", "POST",
          "/admin/financial/environments/system/review-cycle")
    check("admin: check sandbox", "POST",
          "/admin/financial/environments/system/check-sandbox?environment=staging")
    if env_id:
        check("admin: delete environment", "DELETE",
              f"/admin/financial/environments/{env_id}",
              json={"reason": "No longer required for tests."})

    # Idempotency
    check("admin: idempotency stats", "GET", "/admin/financial/idempotency")
    check("admin: idempotency ttl", "POST", "/admin/financial/idempotency/ttl",
          json={"hours": 48})
    check("admin: idempotency cleanup", "POST",
          "/admin/financial/idempotency/system/cleanup")

    # Rollout + kill switches
    check("admin: list rollout", "GET", "/admin/rollout")
    check("admin: effective rollout", "GET", "/admin/rollout/effective")
    check("admin: region view", "GET", "/admin/rollout/region-view")
    check("admin: rollout history", "GET", "/admin/rollout/history")
    code, ro = check("admin: upsert rollout", "POST", "/admin/rollout", json={
        "state": "pilot", "scope_type": "global",
        "enabled_modules": ["projects", "mentorship"],
        "reason": "Enable the new modules for evaluation."})
    ro_id = ro.get("id") if isinstance(ro, dict) else None
    ids["rollout_id"] = ro_id
    if ro_id:
        check("admin: review rollout", "POST", f"/admin/rollout/{ro_id}/review")
    check("admin: rollout review cycle", "POST", "/admin/rollout/system/review-cycle")
    if ro_id:
        check("admin: delete rollout", "DELETE", f"/admin/rollout/{ro_id}",
              json={"reason": "Evaluation finished."})

    check("admin: list kill switches", "GET", "/admin/kill-switches")
    code, ks = check("admin: activate kill switch", "POST", "/admin/kill-switches",
                     json={"target_type": "module", "target_id": "events",
                           "reason": "Emergency maintenance window.",
                           "severity": "critical"})
    if isinstance(ks, dict) and ks.get("id"):
        check("admin: release kill switch", "POST",
              f"/admin/kill-switches/{ks['id']}/release", json={"note": "Done."})

    # Encryption + secrets
    check("admin: encryption keys", "GET", "/admin/encryption/keys")
    check("admin: rotate keys", "POST", "/admin/encryption/rotate")
    check("admin: rotation job", "POST", "/admin/encryption/system/rotation-job")
    code, sec = check("admin: store secret", "POST", "/admin/encryption/secrets",
                      expected=(201,), json={
                          "owner_type": "environment_config",
                          "owner_id": str(uuid.uuid4()),
                          "field_name": "MPESA_CONSUMER_SECRET",
                          "plaintext": "super-secret-value"})
    sec_id = sec.get("secret_id") if isinstance(sec, dict) else None
    ids["secret_id"] = sec_id
    if sec_id:
        check("admin: secret status", "GET", f"/admin/encryption/secrets/{sec_id}")
        check("admin: reveal secret", "POST",
              f"/admin/encryption/secrets/{sec_id}/reveal?purpose=test")
        check("admin: revoke secret", "DELETE",
              f"/admin/encryption/secrets/{sec_id}",
              json={"reason": "Rotation completed for tests."})

    # Reports + exports
    check("admin: analytics", "GET", "/admin/analytics")
    check("admin: list reports", "GET", "/admin/reports")
    code, rep = check("admin: generate report", "POST", "/admin/reports",
                      expected=(201,), json={"report_type": "users",
                                             "fmt": "json"})
    ids["report_id"] = rep.get("id") if isinstance(rep, dict) else None
    check("admin: run scheduled reports", "POST",
          "/admin/reports/system/run-scheduled")
    code, exp = check("admin: create export", "POST", "/admin/exports",
                      expected=(201,), json={"export_type": "user", "fmt": "csv"})
    if isinstance(exp, dict) and exp.get("id"):
        ids["export_job_id"] = exp["id"]
        check("admin: export payload", "GET", f"/admin/exports/{exp['id']}")

    # Content moderation
    check("admin: moderation queue", "GET", "/admin/moderation")
    code, mc = check("admin: open moderation case", "POST", "/admin/moderation",
                     expected=(201,), json={
                         "content_type": "project",
                         "content_id": ids.get("project_id") or "none",
                         "reason": "Reported by a peer."})
    case_id = mc.get("id") if isinstance(mc, dict) else None
    ids["moderation_case_id"] = case_id
    if case_id:
        check("admin: decide moderation case", "POST",
              f"/admin/moderation/{case_id}/decide",
              json={"action": "no_action", "action_reason": "Not a violation."})
        check("admin: appeal moderation case", "POST",
              f"/admin/moderation/{case_id}/appeal",
              json={"reason": "Please review this decision."})
        as_user(ctx["admin2"])
        check("admin: decide moderation appeal", "POST",
              f"/admin/moderation/{case_id}/appeal/decide",
              json={"outcome": "upheld", "notes": "Reviewed independently."})
        as_user(ctx["admin"])

    # Incidents
    check("admin: list incidents", "GET", "/admin/incidents")
    code, inc = check("admin: open incident", "POST", "/admin/incidents",
                      expected=(201,), json={
                          "incident_type": "availability",
                          "title": "Elevated API latency",
                          "description": "p95 latency above target.",
                          "severity": "medium"})
    inc_id = inc.get("id") if isinstance(inc, dict) else None
    ids["incident_id"] = inc_id
    if inc_id:
        check("admin: advance incident", "POST",
              f"/admin/incidents/{inc_id}/advance",
              json={"status": "investigating", "note": "Scaling the pool."})
        check("admin: incident lessons", "POST",
              f"/admin/incidents/{inc_id}/lessons",
              json={"lessons": "Add capacity alerts."})
        check("admin: list incidents filtered", "GET",
              "/admin/incidents?severity=medium")


# ============================================================================
# Sweep — every route of the five routers
# ============================================================================

SWEEP_TAGS = ("Projects", "Mentorship", "Productivity", "PWA & External",
              "Admin-Platform")

# Query parameters that are required (declared with Query(...) and no default).
REQUIRED_QUERY = {
    "/projects/{project_id}/team-status": {"status": "forming"},
    "/project-files/{file_id}/scan-result": {"status": "clean"},
    "/challenge-experts/{expert_id}/respond": {"accept": "true"},
}

PATH_PARAM_IDS = {
    "project_id": "project_id",
    "mentor_profile_id": "mentor_profile_id",
    "relationship_id": "relationship_id",
    "session_id": "session_id",
    "goal_id": "goal_id",
    "milestone_id": "project_milestone_id",
    "engagement_id": "group_engagement_id",
    "candidate_id": "candidate_id",
    "evaluation_id": "project_evaluation_id",
    "appeal_id": "appeal_id",
    "investigation_id": "investigation_id",
    "task_id": "project_task_id",
    "block_id": "time_block_id",
    "plan_id": "study_plan_id",
    "topic_id": "study_topic_id",
    "reminder_id": "reminder_id",
    "catchup_id": "catchup_id",
    "request_id": "match_request_id",
    "invitation_id": "invitation_id",
    "submission_id": "submission_id",
    "file_id": "file_id",
    "documentation_id": "doc_id",
    "challenge_id": "challenge_id",
    "team_id": "challenge_team_id",
    "expert_id": "challenge_expert_id",
    "award_id": "award_id",
    "referral_id": "incubation_id",
    "sponsorship_id": "sponsorship_id",
    "seating_id": "seating_id",
    "letter_id": "letter_id",
    "item_id": "portfolio_item_id",
    "problem_id": "problem_id",
    "code": "verification_code",
    "external_user_id": "external_user_id_public",
    "opportunity_id": "opportunity_id",
    "match_id": "opportunity_match_id",
    "action_id": "moderation_action_id",
    "signal_id": "abuse_signal_id",
    "secret_id": "secret_id",
    "config_id": "environment_config_id",
    "schedule_id": "fee_schedule_id",
    "rollout_id": "rollout_id",
    "kill_switch_id": "kill_switch_id",
    "case_id": "moderation_case_id",
    "incident_id": "incident_id",
    "key_id": "idempotency_key_id",
    "job_id": "export_job_id",
    "config_key": "config_key",
    "fee_name": "fee_name",
    "user_id": "student_user_id",
}


def _registry_defaults(ctx, ids) -> dict:
    ids.setdefault("student_user_id", ctx["student"].id)
    ids.setdefault("mentor_user_id", ctx["mentor_user"].id)
    ids.setdefault("fee_name", "extra_member_fee")
    ids.setdefault("config_key", "MPESA_CALLBACK_URL")
    ids.setdefault("verification_code", "NOPE")
    return ids


def _sweep_body(path: str, method: str) -> dict | None:
    """Minimal bodies for the write routes that need more than {}."""
    if method not in ("POST", "PUT", "PATCH"):
        return None
    if path.startswith("/problems"):
        return {"title": "Sweep problem"}
    if path.startswith("/challenges") and path.endswith("/teams"):
        return {"name": "Sweep team"}
    if path.startswith("/awards"):
        return {"title": "Sweep award", "award_type": "recognition"}
    if path.startswith("/mentors/internal"):
        return {"user_id": "x", "display_name": "Sweep"}
    if path.startswith("/mentors/external"):
        return {"external_user_id": "x", "display_name": "Sweep"}
    if path.startswith("/portfolio/items"):
        return {"title": "Sweep item"}
    if "/documentation" in path:
        return {"doc_kind": "structured", "section": "proposal", "content": "x"}
    if path.endswith("/pitch-card"):
        return {"public_title": "Sweep"}
    if "/time-blocks" in path:
        return {"title": "Sweep", "start_at": iso(timedelta(hours=1)),
                "end_at": iso(timedelta(hours=2))}
    if path.startswith("/productivity/study-plans"):
        return {"title": "Sweep plan"}
    if path.startswith("/productivity/tasks"):
        return {"title": "Sweep task"}
    if path.startswith("/productivity/goals"):
        return {"title": "Sweep goal"}
    if path.startswith("/productivity/reminders"):
        return {"linked_type": "task", "linked_id": "x",
                "remind_at": iso(timedelta(hours=1))}
    if path.startswith("/productivity/missed-classes"):
        return {"topic_overview": "Sweep catch-up overview."}
    if path.startswith("/ai/passes"):
        return {"tier": "student_daily"}
    return {}


def sweep(ctx, ids: dict) -> None:
    _registry_defaults(ctx, ids)
    for route in app.routes:
        tags = getattr(route, "tags", None) or []
        if not any(t in SWEEP_TAGS for t in tags):
            continue
        for method in sorted(route.methods - {"HEAD", "OPTIONS"}):
            path = route.path
            url = path
            for param, key in PATH_PARAM_IDS.items():
                token = "{" + param + "}"
                if token in url:
                    value = ids.get(key) or str(uuid.uuid4())
                    url = url.replace(token, str(value))
            query = REQUIRED_QUERY.get(path)
            if query:
                url += "?" + "&".join(f"{k}={v}" for k, v in query.items())
            body = _sweep_body(path, method)
            kw = {"json": body} if body is not None else {}
            try:
                r = client.request(method, url, headers=auth_headers(), **kw)
            except Exception:
                RESULTS.append((f"sweep {method} {path}", f"{method} {url}", 0,
                                traceback.format_exc()[-200:], False))
                continue
            detail = ""
            try:
                detail = str(r.json())[:160]
            except Exception:
                pass
            router_404 = r.status_code == 404 and '"Not Found"' in detail
            ok = r.status_code not in (405, 500) and not router_404
            RESULTS.append((f"sweep {method} {path}", f"{method} {url}",
                            r.status_code, "" if ok else detail, ok))


# ============================================================================
# Main
# ============================================================================

def main() -> int:
    db = Seed()
    ctx = None
    ids: dict = {}
    try:
        ctx = seed(db)
        as_user(ctx["admin"])
        scenario_projects(db, ctx, ids)
        scenario_mentorship(db, ctx, ids)
        scenario_productivity(db, ctx, ids)
        scenario_pwa_external(db, ctx, ids)
        scenario_admin_platform(db, ctx, ids)
        sweep(ctx, ids)
    except Exception:
        traceback.print_exc()
    finally:
        if ctx and not os.environ.get("KEEP_TEST_DATA"):
            cleanup(db, ctx)
        db.close()

    passed = sum(1 for r in RESULTS if r[4])
    failed = [r for r in RESULTS if not r[4]]
    width = max((len(r[0]) for r in RESULTS), default=10)
    print("\n" + "=" * 78)
    print(f"MODULES 006/008/010/013/014 — {passed}/{len(RESULTS)} passed")
    print("=" * 78)
    for label, req, status, detail, ok in RESULTS:
        mark = "PASS" if ok else "FAIL"
        line = f"[{mark}] {label:<{width}}  {req}  -> {status}"
        if not ok:
            line += f"  :: {detail}"
        print(line)
    if failed:
        print(f"\n{len(failed)} FAILED:")
        for label, req, status, detail, _ in failed:
            print(f"  - {label} ({req}) -> {status}: {detail}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
