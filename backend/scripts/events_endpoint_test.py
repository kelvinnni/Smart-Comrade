"""
Events module — endpoint smoke test.

Exercises every Events endpoint (listing, approval, participation, class
face, governance, conference, analytics, provider, webhooks) against the
live development database.

Auth is bypassed with a dependency override so no /auth endpoint is hit;
the test pretends to be a seeded user and switches identity for the
lecturer and student scenarios.

Run from `backend/`:
    venv/Scripts/python.exe scripts/events_endpoint_test.py
Set KEEP_TEST_DATA=1 to leave the seeded rows behind.
"""
from __future__ import annotations

import os
import sys
import traceback
from datetime import date, datetime, timedelta, timezone

# Allow running as `python scripts/events_endpoint_test.py`.
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.api.deps import get_current_user
from app.core.config import settings
from app.main import app
from app.models.academic import (
    AcademicYear, Course, County, Institution, Region, School, Semester, Unit,
    StudentEnrollment, UnitMembership,
)
from app.models.event import Event, EventAttendance
from app.models.event_class import EventClass
from app.models.lecturer_affiliation import LecturerAffiliation
from app.models.role import Role, UserRole
from app.models.user import User


engine = create_engine(settings.DATABASE_URL, future=True)
Seed = sessionmaker(bind=engine, expire_on_commit=False, future=True)

STATE = {"user": None}
RESULTS: list[tuple[str, str, int, str, bool]] = []


# ============================================================================
# Test harness
# ============================================================================

def _fake_user():
    return STATE["user"]

app.dependency_overrides[get_current_user] = _fake_user
client = TestClient(app)


def as_user(u: User) -> None:
    STATE["user"] = u


def check(label: str, method: str, url: str, *,
          expected: tuple[int, ...] = (200,), **kw) -> tuple[int, dict | list]:
    try:
        r = client.request(method, url, **kw)
    except Exception:
        RESULTS.append((label, f"{method} {url}", 0, traceback.format_exc()[-300:], False))
        return 0, {}
    body = None
    try:
        body = r.json()
    except Exception:
        body = {}
    ok = r.status_code in expected
    detail = ""
    if not ok:
        detail = str(body)[:200] if isinstance(body, (dict, list)) else str(body)[:200]
    RESULTS.append((label, f"{method} {url}", r.status_code, detail, ok))
    return r.status_code, body


# ============================================================================
# Seed
# ============================================================================

def now() -> datetime:
    return datetime.now(timezone.utc)


def seed(db) -> dict:
    tag = f"evtest-{int(now().timestamp())}"
    region = Region(code=f"R{tag[-6:]}", name=f"Region {tag}")
    db.add(region); db.flush()
    county = County(region_id=region.id, code=f"C{tag[-6:]}", name=f"County {tag}")
    db.add(county); db.flush()
    inst = Institution(
        name=f"Inst {tag}", code=f"I{tag[-8:]}", type="UNIVERSITY",
        county_id=county.id, status="active",
    )
    db.add(inst); db.flush()
    school = School(institution_id=inst.id, name=f"School {tag}", code=f"S{tag[-8:]}")
    db.add(school); db.flush()
    course = Course(school_id=school.id, name=f"Course {tag}", code=f"CO{tag[-8:]}")
    db.add(course); db.flush()
    unit = Unit(course_id=course.id, name=f"Unit {tag}", code=f"U{tag[-8:]}")
    db.add(unit); db.flush()
    year = AcademicYear(
        institution_id=inst.id, name=f"Y{tag[-6:]}",
        start_date=date(2026, 1, 1), end_date=date(2026, 12, 31), status="active",
    )
    db.add(year); db.flush()
    sem = Semester(
        academic_year_id=year.id, number=1, name=f"Sem {tag[-6:]}",
        start_date=date(2026, 1, 1), end_date=date(2026, 6, 30), status="active",
    )
    db.add(sem); db.flush()

    def mk(email, utype, **kw):
        u = User(
            first_name="Test", last_name=utype.title(), email=email,
            password_hash="x", user_type=utype, account_status="active",
            email_verified=True, institution_id=inst.id, **kw,
        )
        db.add(u); db.flush()
        return u

    admin = mk(f"admin-{tag}@t.io", "admin")
    lecturer = mk(f"lect-{tag}@t.io", "lecturer",
                  institutional_email=f"lect-{tag}@inst.io")
    student = mk(f"stud-{tag}@t.io", "student", registration_number=f"REG{tag[-6:]}")

    for code, name in (("super_admin", "Super Admin"),
                       ("institution_admin", "Institution Admin")):
        role = db.query(Role).filter(Role.code == code).first()
        if not role:
            role = Role(code=code, name=name, role_class="platform")
            db.add(role); db.flush()
        db.add(UserRole(
            user_id=admin.id, role_id=role.id, status="active",
            jurisdiction_type="platform",
        ))

    db.add(LecturerAffiliation(
        user_id=lecturer.id, institution_id=inst.id,
        institutional_email=f"lect-{tag}@inst.io", title="Dr",
        referee_name="Ref", referee_phone="0700000000",
        referee_relationship="HOD", verification_status="verified",
    ))
    db.add(StudentEnrollment(
        user_id=student.id, institution_id=inst.id, course_id=course.id,
        academic_year_id=year.id, semester_id=sem.id, status="active",
        start_date=date(2026, 1, 1),
    ))
    db.add(UnitMembership(
        user_id=student.id, unit_id=unit.id, semester_id=sem.id,
        status="active", confirmation_status="confirmed",
    ))
    db.commit()
    return {
        "tag": tag, "region": region, "county": county, "inst": inst,
        "school": school, "course": course, "unit": unit, "year": year,
        "sem": sem, "admin": admin, "lecturer": lecturer, "student": student,
    }


def cleanup(db, ctx) -> None:
    try:
        for u in (ctx["student"], ctx["lecturer"], ctx["admin"]):
            db.delete(u)
        db.commit()
        db.delete(ctx["inst"]); db.commit()
        db.delete(ctx["county"]); db.commit()
        db.delete(ctx["region"]); db.commit()
    except Exception:
        db.rollback()


# ============================================================================
# Scenarios
# ============================================================================

def run(db, ctx) -> None:
    admin, lecturer, student = ctx["admin"], ctx["lecturer"], ctx["student"]
    inst, unit, region = ctx["inst"], ctx["unit"], ctx["region"]
    future = (now() + timedelta(days=2)).replace(minute=0, second=0, microsecond=0)

    # ---- public ----
    as_user(admin)
    check("health", "GET", "/health")

    # ---- event create / list / read / update ----
    code, ev = check("create free event", "POST", "/events", expected=(201,), json={
        "listing_type": "free", "event_type": "seminar",
        "title": f"Seminar {ctx['tag']}", "description": "A test seminar.",
        "starts_at": future.isoformat(), "ends_at": (future + timedelta(hours=2)).isoformat(),
        "scope_type": "institution", "scope_ref_id": inst.id,
        "meeting_provider": "jitsi", "virtual_link": "https://meet.example/evt",
    })
    event_id = ev.get("id")
    check("list events", "GET", "/events")
    check("my events", "GET", "/events/mine")
    check("get event", "GET", f"/events/{event_id}")
    check("update event", "PATCH", f"/events/{event_id}", json={
        "location": "Main Hall",
    }, expected=(200,))
    check("get approval", "GET", f"/events/{event_id}/approval")
    check("history", "GET", f"/events/{event_id}/history")
    check("pending approvals", "GET", "/events/pending-approval")
    check("approve event", "POST", f"/events/{event_id}/approval",
          json={"approve": True, "reason": "ok"})

    # ---- join / attendance ----
    check("join event", "POST", f"/events/{event_id}/join")
    check("event attendance", "GET", f"/events/{event_id}/attendance")
    check("my attendance", "GET", f"/events/{event_id}/attendance/me")

    # ---- Q&A ----
    _, q = check("ask question", "POST", f"/events/{event_id}/questions",
                 expected=(201,), json={"body": "What is the topic?"})
    qid = q.get("id")
    check("list questions", "GET", f"/events/{event_id}/questions")
    check("upvote question", "POST", f"/questions/{qid}/upvote")
    check("answer question", "POST", f"/questions/{qid}/answer",
          json={"body": "It is X."})

    # ---- polls ----
    _, p = check("create poll", "POST", f"/events/{event_id}/polls",
                 expected=(201,), json={
                     "question": "Preferred slot?", "options": ["A", "B"]})
    poll_id = p.get("id")
    check("list polls", "GET", f"/events/{event_id}/polls")
    _, pr = check("poll results", "GET", f"/polls/{poll_id}/results")
    opts = (pr or {}).get("options") or []
    if opts:
        check("vote poll", "POST", f"/polls/{poll_id}/vote",
              json={"option_id": opts[0]["option_id"]})
    check("close poll", "POST", f"/polls/{poll_id}/close")

    # ---- recordings + recording consent ----
    check("list recordings", "GET", f"/events/{event_id}/recordings")
    check("grant recording consent", "POST",
          f"/events/{event_id}/recording-consent", json={"retention_days": 30})
    check("recording governance", "GET", f"/events/{event_id}/recording-governance")
    check("revoke recording consent", "POST",
          f"/events/{event_id}/recording-consent/revoke")

    # ---- eligibility ----
    _, rule = check("create eligibility rule", "POST",
                    f"/events/{event_id}/eligibility-rules", expected=(201,),
                    json={"rule_type": "institution", "rule_ref_id": inst.id})
    rule_id = rule.get("id")
    check("list eligibility rules", "GET", f"/events/{event_id}/eligibility-rules")
    check("evaluate my eligibility", "GET", f"/events/{event_id}/eligibility/me")
    check("eligibility audience", "GET", f"/events/{event_id}/eligibility/audience")
    check("delete eligibility rule", "DELETE", f"/eligibility-rules/{rule_id}")

    # ---- messages ----
    check("send message", "POST", f"/events/{event_id}/messages", expected=(201,),
          json={"subject": "Hello", "body": "Body", "audience": "attendees"})
    check("list messages", "GET", f"/events/{event_id}/messages")
    check("my messages", "GET", "/messages/me")

    # ---- reminders ----
    check("schedule reminders", "POST", f"/events/{event_id}/reminders/schedule")
    check("list reminders", "GET", f"/events/{event_id}/reminders")
    check("deliver reminders", "POST", "/admin/deliver-reminders")

    # ---- analytics ----
    check("event analytics", "GET", f"/events/{event_id}/analytics")
    check("analytics dashboard", "GET", "/analytics/dashboard")

    # ---- hosting quote ----
    check("hosting quote", "GET", "/hosting/quote?provider=jitsi&duration_minutes=60")

    # ---- conference ----
    check("mark conference", "POST", f"/events/{event_id}/conference")
    check("add session", "POST", f"/events/{event_id}/sessions", expected=(201,),
          json={"title": "Session 1", "starts_at": future.isoformat(),
                "ends_at": (future + timedelta(hours=1)).isoformat(),
                "track_name": "Track A"})
    check("programme", "GET", f"/events/{event_id}/programme")

    # ---- classes ----
    as_user(admin)
    check("assign unit instructor", "POST",
          f"/units/{unit.id}/instructors?lecturer_id={lecturer.id}",
          expected=(201,))
    as_user(lecturer)
    class_start = (now() + timedelta(days=2)).replace(
        hour=10, minute=0, second=0, microsecond=0)
    code, cls = check("create class", "POST", "/classes", expected=(201,), json={
        "unit_id": unit.id, "title": "Intro to X", "description": "Class.",
        "starts_at": class_start.isoformat(),
        "ends_at": (class_start + timedelta(minutes=120)).isoformat(),
        "semester_id": ctx["sem"].id, "meeting_provider": "jitsi",
    })
    class_id = cls.get("id")
    check("list classes", "GET", "/classes")
    check("get class", "GET", f"/classes/{class_id}")
    check("class conflicts", "GET", f"/classes/{class_id}/conflicts")

    # A class whose join window is currently open, inserted directly so
    # the join/consent/attendance flow can be exercised. The scheduling
    # envelope is not re-validated on a direct insert.
    live_start = now() - timedelta(minutes=5)
    live = EventClass(
        lecturer_id=lecturer.id, unit_id=unit.id, institution_id=inst.id,
        semester_id=ctx["sem"].id, title="Live class",
        starts_at=live_start, ends_at=live_start + timedelta(minutes=60),
        virtual_link="https://meet.example/live", meeting_provider="jitsi",
        status="scheduled", consent_mode="seminar",
    )
    db.add(live); db.commit()
    live_id = live.id

    as_user(student)
    check("join class", "POST", f"/classes/{live_id}/join")
    check("share consent", "POST", f"/classes/{live_id}/consent",
          json={"share_name": True, "share_email": True})
    check("my consents", "GET", "/classes/consents/me")
    check("revoke consent", "POST", f"/classes/{live_id}/consent/revoke")
    check("leave class", "POST", f"/classes/{live_id}/leave")

    as_user(lecturer)
    check("class attendance", "GET", f"/classes/{live_id}/attendance")
    check("lecturer attendance view", "GET", f"/classes/{live_id}/attendance/view")
    check("reschedule class", "PATCH", f"/classes/{class_id}/reschedule", json={
        "starts_at": (class_start + timedelta(hours=1)).isoformat(),
        "ends_at": (class_start + timedelta(hours=3)).isoformat(),
        "reason": "Room change",
    })

    # ---- provider meeting creation (bound to class) ----
    _, mtg = check("create meeting", "POST", "/meetings", expected=(201,), json={
        "provider": "jitsi", "topic": "Intro to X",
        "starts_at": (class_start + timedelta(hours=1)).isoformat(),
        "duration_minutes": 120, "class_id": class_id, "charge_hosting": True,
    })
    meeting_id = ((mtg or {}).get("meeting") or {}).get("provider_meeting_id")
    check("hosting charges", "GET", f"/events/{event_id}/hosting-charges")

    # ---- class cancel ----
    check("cancel class", "POST", f"/classes/{class_id}/cancel",
          json={"reason": "Lecturer unavailable"})

    # ---- webhooks (public, signature verified; secrets unset) ----
    if meeting_id:
        check("jitsi join webhook", "POST", "/webhooks/meetings/jitsi", json={
            "event_type": "participant_joined", "meeting_id": meeting_id,
            "participant_user_id": student.id,
            "timestamp": now().isoformat(),
        })
        check("jitsi leave webhook", "POST", "/webhooks/meetings/jitsi", json={
            "event_type": "participant_left", "meeting_id": meeting_id,
            "participant_user_id": student.id,
            "timestamp": now().isoformat(),
        })
        check("jitsi recording webhook", "POST", "/webhooks/meetings/jitsi", json={
            "event_type": "recording_ready", "meeting_id": meeting_id,
            "recording_url": "https://example.com/rec.mp4",
        })
    check("zoom webhook", "POST", "/webhooks/meetings/zoom", json={
        "event_type": "participant_joined", "meeting_id": "nope",
    })
    check("google webhook", "POST", "/webhooks/meetings/google_meet",
          headers={"Authorization": "Bearer dummy.jwt.token"}, json={
              "event_type": "participant_joined", "meeting_id": "nope",
          })

    # ---- national event + per-region approval ----
    as_user(admin)
    _, ne = check("create national event", "POST", "/events", expected=(201,), json={
        "listing_type": "paid", "event_type": "forum",
        "title": f"National {ctx['tag']}", "description": "National forum.",
        "starts_at": (now() + timedelta(days=5)).isoformat(),
        "scope_type": "national",
    })
    nat_id = ne.get("id")
    check("region approvals", "GET", f"/events/{nat_id}/region-approvals")
    check("decide region approval", "POST",
          f"/events/{nat_id}/region-approvals/{region.id}",
          json={"approve": True, "reason": "ok"})

    # ---- withdraw / reject / resubmit / cancel ----
    _, w = check("create for withdraw", "POST", "/events", expected=(201,), json={
        "listing_type": "free", "event_type": "other", "title": f"W {ctx['tag']}",
        "description": "w", "starts_at": future.isoformat(),
        "scope_type": "institution", "scope_ref_id": inst.id,
    })
    check("withdraw", "POST", f"/events/{w.get('id')}/withdraw")

    _, rj = check("create for reject", "POST", "/events", expected=(201,), json={
        "listing_type": "free", "event_type": "other", "title": f"R {ctx['tag']}",
        "description": "r", "starts_at": future.isoformat(),
        "scope_type": "institution", "scope_ref_id": inst.id,
    })
    check("reject", "POST", f"/events/{rj.get('id')}/approval",
          json={"approve": False, "reason": "Insufficient detail"})
    check("resubmit", "POST", f"/events/{rj.get('id')}/resubmit")

    check("cancel event", "POST", f"/events/{event_id}/cancel",
          json={"reason": "No longer needed"})
    check("expire stale", "POST", "/events/expire-stale")


# ============================================================================
# Main
# ============================================================================

def main() -> int:
    db = Seed()
    ctx = None
    try:
        ctx = seed(db)
        as_user(ctx["admin"])
        run(db, ctx)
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
    print(f"EVENTS ENDPOINT TEST — {passed}/{len(RESULTS)} passed")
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
