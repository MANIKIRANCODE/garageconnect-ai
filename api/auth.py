"""api/auth.py — Login, logout, me."""
from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import OAuth2PasswordRequestForm

from auth import (
    Token, verify_password, create_access_token, require_owner,
)
from config import settings

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/login", response_model=Token)
def login(form: OAuth2PasswordRequestForm = Depends()) -> Token:
    if form.username != settings.owner_username:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    if not settings.owner_password_hash:
        raise HTTPException(status_code=500,
                            detail="OWNER_PASSWORD_HASH not configured in .env")
    if not verify_password(form.password, settings.owner_password_hash):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    return Token(access_token=create_access_token(form.username))


@router.post("/logout")
def logout(owner: str = Depends(require_owner)):
    # Stateless JWT — logout is a client-side token discard.
    return {"message": f"logged out {owner}"}


@router.get("/me")
def me(owner: str = Depends(require_owner)):
    return {"username": owner, "is_owner": True}