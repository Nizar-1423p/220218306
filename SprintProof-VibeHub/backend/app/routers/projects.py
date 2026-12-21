from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..db import get_db
from ..deps import (
    get_current_user,
    get_project_for,
    log,
    require_roles,
    visible_project_ids,
)
from ..models import Project, ProjectMember, ProjectStatus, Role, User
from ..schemas import MemberIn, ProjectIn, ProjectOut, UserOut
from ..services import project_progress

router = APIRouter(prefix="/api/projects", tags=["projects"])


def _out(db: Session, p: Project) -> dict:
    return {
        "id": p.id,
        "name": p.name,
        "description": p.description,
        "status": p.status,
        "start_date": p.start_date,
        "end_date": p.end_date,
        "progress": project_progress(db, p.id),
    }


@router.get("", response_model=list[ProjectOut])
def list_projects(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    ids = visible_project_ids(db, user)
    projects = db.query(Project).filter(Project.id.in_(ids)).order_by(Project.id.desc()).all() if ids else []
    return [_out(db, p) for p in projects]


@router.post("", response_model=ProjectOut, status_code=201)
def create_project(
    data: ProjectIn,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(Role.pm)),
):
    project = Project(**data.model_dump(), created_by=user.id)
    db.add(project)
    db.flush()
    db.add(ProjectMember(project_id=project.id, user_id=user.id))
    log(db, user, project.id, f"{user.name} created project {project.name}")
    db.commit()
    return _out(db, project)


@router.get("/{project_id}", response_model=ProjectOut)
def get_project(
    project_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return _out(db, get_project_for(project_id, db, user))


@router.put("/{project_id}", response_model=ProjectOut)
def update_project(
    project_id: int,
    data: ProjectIn,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(Role.pm)),
):
    project = get_project_for(project_id, db, user)
    for key, value in data.model_dump().items():
        setattr(project, key, value)
    log(db, user, project.id, f"{user.name} updated project {project.name}")
    db.commit()
    return _out(db, project)


@router.delete("/{project_id}", status_code=204)
def archive_project(
    project_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(Role.pm)),
):
    project = get_project_for(project_id, db, user)
    project.status = ProjectStatus.archived
    log(db, user, project.id, f"{user.name} archived project {project.name}")
    db.commit()


@router.get("/{project_id}/members", response_model=list[UserOut])
def list_members(
    project_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    get_project_for(project_id, db, user)
    rows = db.query(ProjectMember).filter(ProjectMember.project_id == project_id).all()
    return [r.user for r in rows]


@router.post("/{project_id}/members", response_model=list[UserOut], status_code=201)
def add_member(
    project_id: int,
    data: MemberIn,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(Role.pm)),
):
    project = get_project_for(project_id, db, user)
    target = db.get(User, data.user_id)
    if target is None or not target.is_active:
        raise HTTPException(404, "User not found")
    db.add(ProjectMember(project_id=project_id, user_id=target.id))
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "User is already a member") from None
    log(db, user, project_id, f"{user.name} added {target.name} to {project.name}")
    db.commit()
    return list_members(project_id, db, user)


@router.delete("/{project_id}/members/{user_id}", status_code=204)
def remove_member(
    project_id: int,
    user_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(Role.pm)),
):
    get_project_for(project_id, db, user)
    row = (
        db.query(ProjectMember).filter(ProjectMember.project_id == project_id, ProjectMember.user_id == user_id).first()
    )
    if row is None:
        raise HTTPException(404, "Member not found")
    db.delete(row)
    db.commit()
