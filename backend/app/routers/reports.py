from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from ..db import get_db
from ..deps import get_current_user, get_project_for, visible_project_ids
from ..models import (
    ActivityLog,
    ExecStatus,
    Project,
    ProjectStatus,
    Requirement,
    Sprint,
    Task,
    TestCase,
    User,
)
from ..services import (
    latest_status_map,
    project_progress,
    project_quality,
    requirements_with_status,
    sprint_counts,
)

router = APIRouter(prefix="/api", tags=["reports"])


@router.get("/dashboard")
def dashboard(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    ids = visible_project_ids(db, user)
    projects = db.query(Project).filter(Project.id.in_(ids)).order_by(Project.id.desc()).all() if ids else []
    totals = {"verified": 0, "failed": 0, "waiting_for_tests": 0}
    passed = failed = req_total = 0
    cards = []
    for p in projects:
        q = project_quality(db, p)
        req_total += q["requirements_total"]
        passed += q["tests_passed"]
        failed += q["tests_failed"]
        for k, v in q["requirements_by_status"].items():
            totals[k] += v
        cards.append(
            {
                "id": p.id,
                "name": p.name,
                "status": p.status,
                "progress": project_progress(db, p.id),
            }
        )
    executed = passed + failed
    activity = []
    if ids:
        condition = ActivityLog.project_id.in_(ids)
        if user.role.value == "pm":
            condition = condition | ActivityLog.project_id.is_(None)
        rows = db.query(ActivityLog).filter(condition).order_by(ActivityLog.id.desc()).limit(10).all()
        activity = [{"id": a.id, "message": a.message, "created_at": a.created_at} for a in rows]
    return {
        "active_projects": sum(1 for p in projects if p.status == ProjectStatus.active),
        "projects_total": len(projects),
        "requirements_total": req_total,
        "tests_executed": executed,
        "pass_rate": round(100.0 * passed / executed, 1) if executed else None,
        "requirements_by_status": totals,
        "projects": cards,
        "recent_activity": activity,
    }


@router.get("/projects/{project_id}/report")
def project_report(
    project_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    project = get_project_for(project_id, db, user)
    sprints = db.query(Sprint).filter(Sprint.project_id == project_id).order_by(Sprint.id).all()
    sprint_rows = []
    for s in sprints:
        total, done = sprint_counts(db, s)
        sprint_rows.append(
            {
                "id": s.id,
                "name": s.name,
                "status": s.status,
                "task_total": total,
                "task_done": done,
            }
        )
    task_total = db.query(func.count(Task.id)).filter(Task.project_id == project_id).scalar() or 0
    return {
        "project": {"id": project.id, "name": project.name, "status": project.status},
        "progress": project_progress(db, project_id),
        "task_total": task_total,
        "sprints": sprint_rows,
        "quality": project_quality(db, project),
    }


@router.get("/projects/{project_id}/traceability")
def traceability(
    project_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    get_project_for(project_id, db, user)
    reqs = db.query(Requirement).filter(Requirement.project_id == project_id).order_by(Requirement.id).all()
    rows = requirements_with_status(db, reqs)
    cases = {c.id: c for c in db.query(TestCase).filter(TestCase.project_id == project_id).all()}
    latest = latest_status_map(db, list(cases))
    return [
        {
            "requirement_id": r["id"],
            "title": r["title"],
            "status": r["status"],
            "tests": [
                {
                    "id": tid,
                    "title": cases[tid].title,
                    "last_status": latest.get(tid, ExecStatus.not_run),
                }
                for tid in r["test_ids"]
                if tid in cases
            ],
        }
        for r in rows
    ]
