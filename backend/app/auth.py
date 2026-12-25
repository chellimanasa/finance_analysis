import os, secrets, jwt
from datetime import timedelta
from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPBearer
from argon2 import PasswordHasher
from argon2.exceptions import VerificationError
from sqlalchemy.exc import IntegrityError
from .database import User, db, now
from .schemas import Login, Register, Name

router = APIRouter(prefix="/auth")
secret = os.environ.get("JWT_SECRET") or secrets.token_hex(32)
if len(secret) < 32:
    raise RuntimeError("Use at least 32 random characters for JWT_SECRET")
hasher = PasswordHasher()


def current(token=Depends(HTTPBearer()), s=Depends(db)):
    try:
        payload = jwt.decode(
            token.credentials,
            secret,
            algorithms=["HS256"],
            options={"require": ["exp", "sub"]},
        )
        user = s.get(User, int(payload["sub"]))
        if user:
            return user
    except (jwt.InvalidTokenError, ValueError):
        pass
    raise HTTPException(401, "Sign in again")


def info(user):
    return dict(id=user.id, name=user.name, email=user.email)


@router.post("/register", status_code=201)
def register(body: Register, s=Depends(db)):
    user = User(
        name=body.name,
        email=body.email.lower(),
        password_hash=hasher.hash(body.password.get_secret_value()),
    )
    s.add(user)
    try:
        s.commit()
    except IntegrityError:
        raise HTTPException(409, "Email already registered")
    return info(user)


@router.post("/login")
def login(body: Login, s=Depends(db)):
    u = s.query(User).filter_by(email=body.email.lower()).first()
    try:
        if u and hasher.verify(u.password_hash, body.password.get_secret_value()):
            return {
                "token": jwt.encode(
                    dict(sub=str(u.id), exp=now() + timedelta(hours=4)),
                    secret,
                    algorithm="HS256",
                )
            }
    except VerificationError:
        pass
    raise HTTPException(401, "Invalid email or password")


@router.get("/profile")
def profile(u=Depends(current)):
    return info(u)


@router.put("/profile")
def rename(body: Name, u=Depends(current), s=Depends(db)):
    u.name = body.name
    s.commit()
    return info(u)
