"""Password hashing, session tokens and the "who is logged in" dependency."""

import base64
import hashlib
import hmac
import os
import secrets
from datetime import datetime, timedelta, timezone

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

from google.auth.transport import requests as google_requests
from google.oauth2 import id_token as google_id_token

from app.database import get_db
from app.models import AuthSession, User

SESSION_LIFETIME = timedelta(hours=12)
# scrypt parameters: memory-hard, so guessing passwords is slow on any hardware.
SCRYPT_N, SCRYPT_R, SCRYPT_P = 2**14, 8, 1

bearer_scheme = HTTPBearer(auto_error=False)

# The OAuth client ID from Google Cloud. Google ID tokens must be issued for
# this exact client, so a token meant for another app is rejected.
GOOGLE_CLIENT_ID = os.getenv("GOOGLE_CLIENT_ID", "")
# Stored instead of a password hash for accounts created with Google. It can
# never match a password, so those accounts cannot log in with a password.
GOOGLE_ONLY_PASSWORD_HASH = "!google-account"


def _scrypt(password: str, salt: bytes, n: int, r: int, p: int) -> bytes:
    return hashlib.scrypt(password.encode(), salt=salt, n=n, r=r, p=p, dklen=32)


def _b64(raw: bytes) -> str:
    return base64.b64encode(raw).decode()


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = _scrypt(password, salt, SCRYPT_N, SCRYPT_R, SCRYPT_P)
    return f"scrypt${SCRYPT_N}${SCRYPT_R}${SCRYPT_P}${_b64(salt)}${_b64(digest)}"


def verify_password(password: str, stored_hash: str) -> bool:
    try:
        _, n, r, p, salt, digest = stored_hash.split("$")
        expected = base64.b64decode(digest)
        actual = _scrypt(password, base64.b64decode(salt), int(n), int(r), int(p))
    except ValueError:
        return False
    # compare_digest takes the same time whether the first or last byte differs.
    return hmac.compare_digest(actual, expected)


# Checked when an email is not registered, so a failed login takes the same
# time whether or not the account exists.
DUMMY_PASSWORD_HASH = hash_password(secrets.token_urlsafe(16))


def verify_google_id_token(token: str) -> dict:
    """Check the token's signature, issuer, expiry and audience with Google's public keys.

    Returns the token's claims (email, name, ...). Raises ValueError if anything is wrong.
    """
    return google_id_token.verify_oauth2_token(token, google_requests.Request(), audience=GOOGLE_CLIENT_ID)


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def create_session(db: Session, user: User) -> str:
    token = secrets.token_urlsafe(32)
    db.add(AuthSession(user_id=user.id, token_hash=hash_token(token), expires_at=datetime.now(timezone.utc) + SESSION_LIFETIME))
    db.commit()
    return token


def as_utc(moment: datetime) -> datetime:
    # SQLite returns naive datetimes; they were stored in UTC.
    return moment.replace(tzinfo=timezone.utc) if moment.tzinfo is None else moment


def get_current_session(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> AuthSession:
    if credentials is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Please log in to continue.", {"WWW-Authenticate": "Bearer"})
    session = db.scalar(select(AuthSession).where(AuthSession.token_hash == hash_token(credentials.credentials)))
    if session is None or as_utc(session.expires_at) <= datetime.now(timezone.utc):
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED, "Your session has expired. Please log in again.", {"WWW-Authenticate": "Bearer"}
        )
    return session


def get_current_user(session: AuthSession = Depends(get_current_session)) -> User:
    return session.user
