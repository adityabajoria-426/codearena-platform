import csv
import io
import secrets
from datetime import timezone
from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy import select, func
from sqlalchemy.exc import IntegrityError
from .db import get_db, utcnow, iso
from .models import Contest, Enrollment, Classroom, Membership, Assignment, AuditEvent, Problem
from .security import current_user, faculty, limiter
from .schemas import ContestInput, ClassroomInput, JoinInput, AssignmentInput
from .services import (
    contest_dict,
    contest_status,
    standings,
    problem_dict,
    validate_problems,
    classroom_access,
    get_or_404,
    assignment_report,
)

router = APIRouter(prefix="/api", tags=["contests_and_classrooms"])


@router.get("/contests")
def contests(user=Depends(current_user), db=Depends(get_db)):
    return [
        contest_dict(db, c, user) for c in db.scalars(select(Contest).order_by(Contest.starts_at.desc()).limit(100))
    ]


@router.get("/contests/{cid}")
def contest(cid: str, user=Depends(current_user), db=Depends(get_db)):
    c = get_or_404(db, Contest, cid)
    result = contest_dict(db, c, user)
    result["problems"] = (
        [problem_dict(db.get(Problem, pid)) for pid in c.problem_ids] if contest_status(c) != "Upcoming" else []
    )
    result["standings"] = standings(db, c)
    return result


@router.post("/contests/{cid}/join")
def join_contest(cid: str, user=Depends(current_user), db=Depends(get_db)):
    c = get_or_404(db, Contest, cid)
    if contest_status(c) == "Ended":
        raise HTTPException(403, "This contest has ended")
    if not db.get(Enrollment, (cid, user.id)):
        db.add(Enrollment(contest_id=cid, user_id=user.id))
        try:
            db.commit()
        except IntegrityError:
            db.rollback()
    return contest_dict(db, c, user)


@router.post("/contests", status_code=201)
def create_contest(data: ContestInput, user=Depends(faculty), db=Depends(get_db)):
    validate_problems(db, data.problem_ids)
    values = data.model_dump()
    for key in ("starts_at", "ends_at"):
        values[key] = values[key].astimezone(timezone.utc).replace(tzinfo=None)
    if values["ends_at"] <= utcnow():
        raise HTTPException(422, "The contest must end in the future")
    c = Contest(owner_id=user.id, **values)
    db.add(c)
    db.flush()
    db.add(AuditEvent(actor_id=user.id, action="contest.create", target=c.id))
    db.commit()
    return contest_dict(db, c, user)


@router.get("/classrooms")
def classrooms(user=Depends(current_user), db=Depends(get_db)):
    ids = select(Membership.classroom_id).where(Membership.user_id == user.id)
    classes = db.scalars(
        select(Classroom)
        .where((Classroom.owner_id == user.id) | Classroom.id.in_(ids))
        .order_by(Classroom.created_at.desc())
    ).all()
    return [
        {
            "id": c.id,
            "title": c.title,
            "owned": c.owner_id == user.id,
            "members": db.scalar(select(func.count()).select_from(Membership).where(Membership.classroom_id == c.id)),
        }
        for c in classes
    ]


@router.post("/classrooms", status_code=201)
def create_classroom(data: ClassroomInput, user=Depends(faculty), db=Depends(get_db)):
    c = Classroom(title=data.title, owner_id=user.id, join_code=secrets.token_hex(8))
    db.add(c)
    db.flush()
    db.add(AuditEvent(actor_id=user.id, action="classroom.create", target=c.id))
    db.commit()
    return {"id": c.id, "title": c.title, "join_code": c.join_code}


@router.post("/classrooms/join")
def join_classroom(data: JoinInput, user=Depends(current_user), db=Depends(get_db)):
    limiter.check(f"join:{user.id}", 10)
    c = db.scalar(select(Classroom).where(Classroom.join_code == data.code.strip()))
    if not c:
        raise HTTPException(404, "The classroom code is not valid")
    if not db.get(Membership, (c.id, user.id)):
        db.add(Membership(classroom_id=c.id, user_id=user.id))
        try:
            db.commit()
        except IntegrityError:
            db.rollback()
    return {"id": c.id, "title": c.title}


@router.get("/classrooms/{cid}")
def classroom(cid: str, user=Depends(current_user), db=Depends(get_db)):
    c = classroom_access(db, cid, user)
    owned = c.owner_id == user.id or user.role == "admin"
    assignments = db.scalars(select(Assignment).where(Assignment.classroom_id == cid).order_by(Assignment.due_at)).all()
    return {
        "id": c.id,
        "title": c.title,
        "owned": owned,
        "join_code": c.join_code if owned else None,
        "assignments": [
            {
                "id": a.id,
                "title": a.title,
                "due_at": iso(a.due_at),
                "problems": [problem_dict(db.get(Problem, pid)) for pid in a.problem_ids],
            }
            for a in assignments
        ],
    }


@router.post("/classrooms/{cid}/assignments", status_code=201)
def create_assignment(cid: str, data: AssignmentInput, user=Depends(faculty), db=Depends(get_db)):
    classroom_access(db, cid, user, owner=True)
    validate_problems(db, data.problem_ids)
    due = data.due_at.astimezone(timezone.utc).replace(tzinfo=None)
    if due <= utcnow():
        raise HTTPException(422, "The deadline must be in the future")
    a = Assignment(classroom_id=cid, title=data.title, problem_ids=data.problem_ids, due_at=due)
    db.add(a)
    db.commit()
    return {"id": a.id}


@router.get("/assignments/{aid}/report")
def report(aid: str, user=Depends(faculty), db=Depends(get_db)):
    a = get_or_404(db, Assignment, aid)
    classroom_access(db, a.classroom_id, user, owner=True)
    return {"title": a.title, "rows": assignment_report(db, a)}


@router.get("/assignments/{aid}/report.csv")
def csv_report(aid: str, user=Depends(faculty), db=Depends(get_db)):
    a = get_or_404(db, Assignment, aid)
    classroom_access(db, a.classroom_id, user, owner=True)
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(["Name", "Handle", "Solved", "Total", "Score"])

    def safe(value):
        v = str(value)
        return "'" + v if v.lstrip().startswith(("=", "+", "-", "@")) else v

    for row in assignment_report(db, a):
        writer.writerow([safe(row[key]) for key in ("name", "handle", "solved", "total", "score")])
    return Response(
        out.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="assignment-report.csv"'},
    )


@router.get("/admin/overview")
def admin_overview(user=Depends(faculty), db=Depends(get_db)):
    return {
        "problems": db.scalar(select(func.count()).select_from(Problem)),
        "my_contests": db.scalar(select(func.count()).select_from(Contest).where(Contest.owner_id == user.id)),
        "my_classrooms": db.scalar(select(func.count()).select_from(Classroom).where(Classroom.owner_id == user.id)),
    }

