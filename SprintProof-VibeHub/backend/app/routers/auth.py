import time
from collections import defaultdict

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy.orm import Session

from ..config import settings
from ..db import get_db
from ..deps import get_current_user
from ..models import User
from ..schemas import LoginIn, UserOut
from ..security import create_token, verify_password

router = APIRouter(prefix="/api/auth", tags=["auth"])

# Simple in-memory login throttle: 8 failures per 5 minutes per (ip, email).
_failures: dict[str, list[float]] = defaultdict(list)
WINDOW, LIMIT = 300, 8


def _throttle_key(request: Request, email: str) -> str:
    ip = request.client.host if request.client else "?"
    return f"{ip}|{email.lower()}"


def reset_throttle() -> None:
    _failures.clear()


@router.post("/login", response_model=UserOut)
def login(data: LoginIn, request: Request, response: Response, db: Session = Depends(get_db)):
    key = _throttle_key(request, data.email)
    recent = [t for t in _failures[key] if time.time() - t < WINDOW]
    _failures[key] = recent
    if len(recent) >= LIMIT:
        raise HTTPException(
            status.HTTP_429_TOO_MANY_REQUESTS,
            "Too many failed attempts. Try again later.",
        )
    user = db.query(User).filter(User.email == data.email.lower()).first()
    if user is None or not user.is_active or not verify_password(data.password, user.password_hash):
        _failures[key].append(time.time())
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid email or password")
    _failures.pop(key, None)
    response.set_cookie(
        "access_token",
        create_token(user.id),
        httponly=True,
        samesite="strict",
        secure=settings.cookie_secure,
        max_age=settings.access_token_minutes * 60,
        path="/",
    )
    return user


@router.post("/logout", status_code=204)
def logout(response: Response):
    response.delete_cookie("access_token", path="/")


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)):
    return user
