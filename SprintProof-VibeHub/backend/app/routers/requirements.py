from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import or_
from sqlalchemy.orm import Session

from ..db import get_db
from ..deps import get_current_user, get_project_for, log, require_roles
from ..models import Epic, Priority, Requirement, Role, User
from ..schemas import EpicIn, EpicOut, RequirementIn, RequirementOut
from ..services import requirements_with_status

router = APIRouter(prefix="/api/projects/{project_id}", tags=["requirements"])
writer = require_roles(Role.ba)
epic_writer = require_roles(Role.pm, Role.ba)  # the manager enters the main requirements (epics)


def _epic(db: Session, project_id: int, epic_id: int) -> Epic:
    epic = db.get(Epic, epic_id)
    if epic is None or epic.project_id != project_id:
        raise HTTPException(404, "Epic not found in this project")
    return epic


def _requirement(db: Session, project_id: int, req_id: int) -> Requirement:
    req = db.get(Requirement, req_id)
    if req is None or req.project_id != project_id:
        raise HTTPException(404, "Requirement not found in this project")
    return req


# ---- epics
@router.get("/epics", response_model=list[EpicOut])
def list_epics(
    project_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    get_project_for(project_id, db, user)
    return db.query(Epic).filter(Epic.project_id == project_id).order_by(Epic.id).all()


@router.post("/epics", response_model=EpicOut, status_code=201)
def create_epic(
    project_id: int,
    data: EpicIn,
    db: Session = Depends(get_db),
    user: User = Depends(epic_writer),
):
    get_project_for(project_id, db, user)
    epic = Epic(project_id=project_id, **data.model_dump())
    db.add(epic)
    log(db, user, project_id, f"{user.name} created epic {data.title}")
    db.commit()
    return epic


@router.put("/epics/{epic_id}", response_model=EpicOut)
def update_epic(
    project_id: int,
    epic_id: int,
    data: EpicIn,
    db: Session = Depends(get_db),
    user: User = Depends(epic_writer),
):
    get_project_for(project_id, db, user)
    epic = _epic(db, project_id, epic_id)
    for k, v in data.model_dump().items():
        setattr(epic, k, v)
    db.commit()
    return epic


@router.delete("/epics/{epic_id}", status_code=204)
def delete_epic(
    project_id: int,
    epic_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(epic_writer),
):
    get_project_for(project_id, db, user)
    db.delete(_epic(db, project_id, epic_id))
    db.commit()


# ---- requirements
@router.get("/requirements", response_model=list[RequirementOut])
def list_requirements(
    project_id: int,
    q: str | None = None,
    epic_id: int | None = None,
    priority: Priority | None = None,
    has_tests: bool | None = None,
    status: str | None = None,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    get_project_for(project_id, db, user)
    query = db.query(Requirement).filter(Requirement.project_id == project_id)
    if q:
        like = f"%{q}%"
        query = query.filter(
            or_(
                Requirement.title.ilike(like),
                Requirement.description.ilike(like),
                Requirement.acceptance_criteria.ilike(like),
            )
        )
    if epic_id is not None:
        query = query.filter(Requirement.epic_id == epic_id)
    if priority is not None:
        query = query.filter(Requirement.priority == priority)
    rows = requirements_with_status(db, query.order_by(Requirement.id).all())
    if has_tests is not None:
        rows = [r for r in rows if bool(r["test_ids"]) == has_tests]
    if status is not None:
        rows = [r for r in rows if r["status"] == status]
    return rows


@router.post("/requirements", response_model=RequirementOut, status_code=201)
def create_requirement(
    project_id: int,
    data: RequirementIn,
    db: Session = Depends(get_db),
    user: User = Depends(writer),
):
    get_project_for(project_id, db, user)
    if data.epic_id is not None:
        _epic(db, project_id, data.epic_id)
    req = Requirement(project_id=project_id, **data.model_dump())
    db.add(req)
    db.flush()
    log(db, user, project_id, f"{user.name} added requirement {req.title}")
    db.commit()
    return requirements_with_status(db, [req])[0]


@router.get("/requirements/{req_id}", response_model=RequirementOut)
def get_requirement(
    project_id: int,
    req_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    get_project_for(project_id, db, user)
    return requirements_with_status(db, [_requirement(db, project_id, req_id)])[0]


@router.put("/requirements/{req_id}", response_model=RequirementOut)
def update_requirement(
    project_id: int,
    req_id: int,
    data: RequirementIn,
    db: Session = Depends(get_db),
    user: User = Depends(writer),
):
    get_project_for(project_id, db, user)
    req = _requirement(db, project_id, req_id)
    if data.epic_id is not None:
        _epic(db, project_id, data.epic_id)
    for k, v in data.model_dump().items():
        setattr(req, k, v)
    log(db, user, project_id, f"{user.name} updated requirement {req.title}")
    db.commit()
    return requirements_with_status(db, [req])[0]


@router.delete("/requirements/{req_id}", status_code=204)
def delete_requirement(
    project_id: int,
    req_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(writer),
):
    get_project_for(project_id, db, user)
    db.delete(_requirement(db, project_id, req_id))
    db.commit()
