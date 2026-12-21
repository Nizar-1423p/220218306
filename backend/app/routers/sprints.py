from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..db import get_db
from ..deps import get_current_user, get_project_for, log, require_roles
from ..models import ProjectMember, Requirement, Role, Sprint, Task, User
from ..schemas import SprintBoard, SprintIn, SprintOut, SprintRequirementIn, TaskIn, TaskOut, TaskUpdate
from ..services import sprint_counts, sprint_requirement_rows

router = APIRouter(prefix="/api/projects/{project_id}", tags=["sprints"])
pm_only = require_roles(Role.pm)


def _sprint_out(db: Session, s: Sprint) -> dict:
    total, done = sprint_counts(db, s)
    rows = sprint_requirement_rows(db, s)
    return {
        "id": s.id,
        "project_id": s.project_id,
        "name": s.name,
        "goal": s.goal,
        "start_date": s.start_date,
        "end_date": s.end_date,
        "status": s.status,
        "task_total": total,
        "task_done": done,
        "requirement_total": len(rows),
        "requirement_verified": sum(1 for r in rows if r["status"] == "verified"),
    }


def _sprint(db: Session, project_id: int, sprint_id: int) -> Sprint:
    s = db.get(Sprint, sprint_id)
    if s is None or s.project_id != project_id:
        raise HTTPException(404, "Sprint not found in this project")
    return s


def _commit_sprint(db: Session) -> None:
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Only one sprint can be active at a time in a project") from None


@router.get("/sprints", response_model=list[SprintOut])
def list_sprints(
    project_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    get_project_for(project_id, db, user)
    return [_sprint_out(db, s) for s in db.query(Sprint).filter(Sprint.project_id == project_id).order_by(Sprint.id)]


@router.post("/sprints", response_model=SprintOut, status_code=201)
def create_sprint(
    project_id: int,
    data: SprintIn,
    db: Session = Depends(get_db),
    user: User = Depends(pm_only),
):
    get_project_for(project_id, db, user)
    s = Sprint(project_id=project_id, **data.model_dump())
    db.add(s)
    log(db, user, project_id, f"{user.name} created sprint {s.name}")
    _commit_sprint(db)
    return _sprint_out(db, s)


@router.put("/sprints/{sprint_id}", response_model=SprintOut)
def update_sprint(
    project_id: int,
    sprint_id: int,
    data: SprintIn,
    db: Session = Depends(get_db),
    user: User = Depends(pm_only),
):
    get_project_for(project_id, db, user)
    s = _sprint(db, project_id, sprint_id)
    for k, v in data.model_dump().items():
        setattr(s, k, v)
    log(db, user, project_id, f"{user.name} set sprint {s.name} to {s.status.value}")
    _commit_sprint(db)
    return _sprint_out(db, s)


@router.delete("/sprints/{sprint_id}", status_code=204)
def delete_sprint(
    project_id: int,
    sprint_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(pm_only),
):
    get_project_for(project_id, db, user)
    db.delete(_sprint(db, project_id, sprint_id))
    db.commit()


# ---- requirements planned into a sprint, with live status (the sprint board)
@router.get("/sprints/{sprint_id}/board", response_model=SprintBoard)
def sprint_board(
    project_id: int,
    sprint_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    get_project_for(project_id, db, user)
    s = _sprint(db, project_id, sprint_id)
    rows = sprint_requirement_rows(db, s)
    counts = {"verified": 0, "failed": 0, "waiting_for_tests": 0}
    for r in rows:
        counts[r["status"]] += 1
    return {"sprint": _sprint_out(db, s), "requirements": rows, "counts": counts}


@router.post("/sprints/{sprint_id}/requirements", response_model=SprintBoard, status_code=201)
def add_sprint_requirement(
    project_id: int,
    sprint_id: int,
    data: SprintRequirementIn,
    db: Session = Depends(get_db),
    user: User = Depends(pm_only),
):
    get_project_for(project_id, db, user)
    s = _sprint(db, project_id, sprint_id)
    req = db.get(Requirement, data.requirement_id)
    if req is None or req.project_id != project_id:
        raise HTTPException(404, "Requirement not found in this project")
    if req in s.requirements:
        raise HTTPException(409, "Requirement is already in this sprint")
    s.requirements.append(req)
    log(db, user, project_id, f"{user.name} added requirement {req.title} to sprint {s.name}")
    db.commit()
    return sprint_board(project_id, sprint_id, db, user)


@router.delete("/sprints/{sprint_id}/requirements/{requirement_id}", status_code=204)
def remove_sprint_requirement(
    project_id: int,
    sprint_id: int,
    requirement_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(pm_only),
):
    get_project_for(project_id, db, user)
    s = _sprint(db, project_id, sprint_id)
    req = next((r for r in s.requirements if r.id == requirement_id), None)
    if req is None:
        raise HTTPException(404, "Requirement is not in this sprint")
    s.requirements.remove(req)
    log(db, user, project_id, f"{user.name} removed requirement {req.title} from sprint {s.name}")
    db.commit()


# ---- tasks
def _check_refs(db: Session, project_id: int, sprint_id, requirement_id, assignee_id) -> None:
    if sprint_id is not None:
        _sprint(db, project_id, sprint_id)
    if requirement_id is not None:
        req = db.get(Requirement, requirement_id)
        if req is None or req.project_id != project_id:
            raise HTTPException(404, "Requirement not found in this project")
    if assignee_id is not None:
        assignee = db.get(User, assignee_id)
        is_member = (
            db.query(ProjectMember)
            .filter(
                ProjectMember.project_id == project_id,
                ProjectMember.user_id == assignee_id,
            )
            .first()
        )
        if assignee is None or not (is_member or assignee.role == Role.pm):
            raise HTTPException(400, "Assignee must be a member of this project")


@router.get("/tasks", response_model=list[TaskOut])
def list_tasks(
    project_id: int,
    sprint_id: int | None = None,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    get_project_for(project_id, db, user)
    query = db.query(Task).filter(Task.project_id == project_id)
    if sprint_id is not None:
        query = query.filter(Task.sprint_id == sprint_id)
    return query.order_by(Task.id).all()


@router.post("/tasks", response_model=TaskOut, status_code=201)
def create_task(
    project_id: int,
    data: TaskIn,
    db: Session = Depends(get_db),
    user: User = Depends(pm_only),
):
    get_project_for(project_id, db, user)
    _check_refs(db, project_id, data.sprint_id, data.requirement_id, data.assignee_id)
    task = Task(project_id=project_id, **data.model_dump())
    db.add(task)
    log(db, user, project_id, f"{user.name} created task {task.title}")
    db.commit()
    return task


@router.patch("/tasks/{task_id}", response_model=TaskOut)
def update_task(
    project_id: int,
    task_id: int,
    data: TaskUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    get_project_for(project_id, db, user)
    task = db.get(Task, task_id)
    if task is None or task.project_id != project_id:
        raise HTTPException(404, "Task not found")
    changes = data.model_dump(exclude_unset=True)
    if user.role != Role.pm:
        # Assignees may only move their own task between columns.
        if task.assignee_id != user.id or set(changes) - {"status"}:
            raise HTTPException(
                403,
                "Only the project manager can edit tasks; assignees can change status",
            )
    _check_refs(
        db,
        project_id,
        changes.get("sprint_id"),
        changes.get("requirement_id"),
        changes.get("assignee_id"),
    )
    for k, v in changes.items():
        setattr(task, k, v)
    if "status" in changes:
        log(
            db,
            user,
            project_id,
            f"{user.name} moved task {task.title} to {task.status.value}",
        )
    db.commit()
    return task


@router.delete("/tasks/{task_id}", status_code=204)
def delete_task(
    project_id: int,
    task_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(pm_only),
):
    get_project_for(project_id, db, user)
    task = db.get(Task, task_id)
    if task is None or task.project_id != project_id:
        raise HTTPException(404, "Task not found")
    db.delete(task)
    db.commit()
