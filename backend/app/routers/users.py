from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..db import get_db
from ..deps import get_current_user, log, require_roles
from ..models import Role, User
from ..schemas import UserCreate, UserOut, UserUpdate
from ..security import hash_password

router = APIRouter(prefix="/api/users", tags=["users"])


@router.get("", response_model=list[UserOut])
def list_users(db: Session = Depends(get_db), _: User = Depends(require_roles(Role.pm))):
    return db.query(User).order_by(User.name).all()


@router.post("", response_model=UserOut, status_code=201)
def create_user(
    data: UserCreate,
    db: Session = Depends(get_db),
    me: User = Depends(require_roles(Role.pm)),
):
    user = User(
        email=data.email.lower(),
        name=data.name,
        password_hash=hash_password(data.password),
        role=data.role,
    )
    db.add(user)
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "A user with this email already exists") from None
    log(db, me, None, f"{me.name} created user {user.name} ({user.role.value})")
    db.commit()
    return user


@router.patch("/{user_id}", response_model=UserOut)
def update_user(
    user_id: int,
    data: UserUpdate,
    db: Session = Depends(get_db),
    me: User = Depends(require_roles(Role.pm)),
):
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(404, "User not found")
    changes = data.model_dump(exclude_unset=True)
    if user.id == me.id and (changes.get("is_active") is False or ("role" in changes and changes["role"] != Role.pm)):
        raise HTTPException(
            400,
            "You cannot deactivate yourself or remove your own project manager role",
        )
    if "password" in changes:
        user.password_hash = hash_password(changes.pop("password"))
    for key, value in changes.items():
        if value is not None:
            setattr(user, key, value)
    log(db, me, None, f"{me.name} updated user {user.name}")
    db.commit()
    return user


@router.get("/directory", response_model=list[UserOut])
def directory(db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    """Active users, for pickers (assignee, members). Read-only for every signed-in user."""
    return db.query(User).filter(User.is_active.is_(True)).order_by(User.name).all()
