from sqlalchemy import func
from sqlalchemy.orm import Session

from .models import (
    ExecStatus,
    ExecutionHistory,
    Project,
    Requirement,
    Sprint,
    Task,
    TaskStatus,
    TestCase,
)


def latest_status_map(db: Session, test_case_ids: list[int]) -> dict[int, ExecStatus]:
    """Latest recorded result per test case (not_run when never executed)."""
    result = {tid: ExecStatus.not_run for tid in test_case_ids}
    if not test_case_ids:
        return result
    newest = (
        db.query(ExecutionHistory.test_case_id, func.max(ExecutionHistory.id).label("hid"))
        .filter(ExecutionHistory.test_case_id.in_(test_case_ids))
        .group_by(ExecutionHistory.test_case_id)
        .subquery()
    )
    rows = (
        db.query(ExecutionHistory.test_case_id, ExecutionHistory.status)
        .join(newest, ExecutionHistory.id == newest.c.hid)
        .all()
    )
    for tid, status in rows:
        result[tid] = status
    return result


def requirement_status(test_statuses: list[ExecStatus]) -> str:
    if not test_statuses:
        return "waiting_for_tests"
    if any(s == ExecStatus.failed for s in test_statuses):
        return "failed"
    if all(s == ExecStatus.passed for s in test_statuses):
        return "verified"
    return "waiting_for_tests"


def requirement_out_data(req: Requirement, latest: dict[int, ExecStatus]) -> dict:
    return {
        "id": req.id,
        "project_id": req.project_id,
        "epic_id": req.epic_id,
        "title": req.title,
        "description": req.description,
        "acceptance_criteria": req.acceptance_criteria,
        "priority": req.priority,
        "status": requirement_status([latest.get(t.id, ExecStatus.not_run) for t in req.tests]),
        "test_ids": [t.id for t in req.tests],
    }


def requirements_with_status(db: Session, reqs: list[Requirement]) -> list[dict]:
    ids = sorted({t.id for r in reqs for t in r.tests})
    latest = latest_status_map(db, ids)
    return [requirement_out_data(r, latest) for r in reqs]


def project_progress(db: Session, project_id: int) -> float:
    total = db.query(func.count(Task.id)).filter(Task.project_id == project_id).scalar() or 0
    if total == 0:
        return 0.0
    done = (
        db.query(func.count(Task.id)).filter(Task.project_id == project_id, Task.status == TaskStatus.done).scalar()
        or 0
    )
    return round(100.0 * done / total, 1)


def sprint_counts(db: Session, sprint: Sprint) -> tuple[int, int]:
    total = db.query(func.count(Task.id)).filter(Task.sprint_id == sprint.id).scalar() or 0
    done = (
        db.query(func.count(Task.id)).filter(Task.sprint_id == sprint.id, Task.status == TaskStatus.done).scalar() or 0
    )
    return total, done


def project_quality(db: Session, project: Project) -> dict:
    reqs = db.query(Requirement).filter(Requirement.project_id == project.id).all()
    req_rows = requirements_with_status(db, reqs)
    counts = {"verified": 0, "failed": 0, "waiting_for_tests": 0}
    for r in req_rows:
        counts[r["status"]] += 1
    case_ids = [c[0] for c in db.query(TestCase.id).filter(TestCase.project_id == project.id).all()]
    latest = latest_status_map(db, case_ids)
    passed = sum(1 for s in latest.values() if s == ExecStatus.passed)
    failed = sum(1 for s in latest.values() if s == ExecStatus.failed)
    executed = passed + failed
    return {
        "requirements_total": len(req_rows),
        "requirements_by_status": counts,
        "test_cases_total": len(case_ids),
        "tests_passed": passed,
        "tests_failed": failed,
        "tests_not_run": len(case_ids) - executed,
        "pass_rate": round(100.0 * passed / executed, 1) if executed else None,
        "requirement_coverage": (
            round(100.0 * sum(1 for r in req_rows if r["test_ids"]) / len(req_rows), 1) if req_rows else None
        ),
    }


def sprint_requirement_rows(db: Session, sprint: Sprint) -> list[dict]:
    """Requirements planned into a sprint, with their live derived status."""
    return requirements_with_status(db, list(sprint.requirements))
