from fastapi import Cookie, Depends, Header, HTTPException, status
from sqlalchemy.orm import Session

from .db import get_db
from .models import ActivityLog, Project, ProjectMember, Role, User
from .security import decode_token


def get_current_user(
    db: Session = Depends(get_db),
    access_token: str | None = Cookie(default=None),
    authorization: str | None = Header(default=None),
) -> User:
    token = access_token
    if authorization and authorization.lower().startswith("bearer "):
        token = authorization[7:]
    user_id = decode_token(token) if token else None
    user = db.get(User, user_id) if user_id else None
    if user is None or not user.is_active:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Not authenticated")
    return user


def require_roles(*roles: Role):
    def checker(user: User = Depends(get_current_user)) -> User:
        if user.role not in roles:
            raise HTTPException(status.HTTP_403_FORBIDDEN, "Your role is not allowed to do this")
        return user

    return checker


def get_project_for(project_id: int, db: Session, user: User) -> Project:
    project = db.get(Project, project_id)
    if project is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Project not found")
    if user.role != Role.pm:
        member = (
            db.query(ProjectMember)
            .filter(ProjectMember.project_id == project_id, ProjectMember.user_id == user.id)
            .first()
        )
        if member is None:
            raise HTTPException(status.HTTP_403_FORBIDDEN, "You are not a member of this project")
    return project


def log(db: Session, user: User | None, project_id: int | None, message: str) -> None:
    db.add(
        ActivityLog(
            project_id=project_id,
            user_id=user.id if user else None,
            message=message[:400],
        )
    )


def visible_project_ids(db: Session, user: User) -> list[int]:
    if user.role == Role.pm:
        return [p.id for p in db.query(Project.id).all()]
    rows = db.query(ProjectMember.project_id).filter(ProjectMember.user_id == user.id).all()
    return [r[0] for r in rows]
