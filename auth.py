"""
auth.py — Owner-only JWT authentication.

Only ONE user exists: the garage owner. Password is bcrypt-hashed in .env.
No customer-facing auth — customers use Telegram, not the API.
"""
from __future__ import annotations

from datetime import datetime, timedelta
from typing import Optional

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from passlib.context import CryptContext
from pydantic import BaseModel

from config import settings

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login", auto_error=False)

ALGORITHM = "HS256"


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class TokenData(BaseModel):
    username: Optional[str] = None


def verify_password(plain: str, hashed: str) -> bool:
    try:
        return pwd_context.verify(plain, hashed)
    except Exception:
        return False


def create_access_token(username: str) -> str:
    expire = datetime.utcnow() + timedelta(minutes=settings.access_token_expire_minutes)
    payload = {"sub": username, "is_owner": True, "exp": expire}
    return jwt.encode(payload, settings.secret_key, algorithm=ALGORITHM)


def require_owner(token: Optional[str] = Depends(oauth2_scheme)) -> str:
    """FastAPI dependency — raises 401 unless a valid owner JWT is present."""
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
            headers={"WWW-Authenticate": "Bearer"},
        )
    try:
        payload = jwt.decode(token, settings.secret_key, algorithms=[ALGORITHM])
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid token")
    if not payload.get("is_owner") or payload.get("sub") != settings.owner_username:
        raise HTTPException(status_code=403, detail="Owner access required")
    return payload["sub"]