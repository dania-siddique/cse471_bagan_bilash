"""Passwords and "who is logged in".

The old code stored passwords as plain text. Here they are hashed with
PBKDF2-SHA256 from Python's standard library, with a random salt per user.
"""
import hashlib
import hmac
import secrets

from fastapi import Depends, Request
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User

ITERATIONS = 200_000


def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), ITERATIONS)
    # Store everything needed to check it later in one string.
    return f"pbkdf2_sha256${ITERATIONS}${salt}${digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        _algo, iterations, salt, expected = stored.split("$")
    except (ValueError, AttributeError):
        return False
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), int(iterations))
    # compare_digest takes the same time whatever the input (no timing leaks).
    return hmac.compare_digest(digest.hex(), expected)


class LoginRequired(Exception):
    """Raised when a page needs a logged-in user. main.py turns it into a redirect."""


class AdminRequired(Exception):
    """Raised when a page needs an admin. main.py turns it into a 403 page."""


def get_current_user(request: Request, db: Session = Depends(get_db)) -> User | None:
    user_id = request.session.get("user_id")
    return db.get(User, user_id) if user_id else None


def login_required(user: User | None = Depends(get_current_user)) -> User:
    if user is None:
        raise LoginRequired()
    return user


def admin_required(user: User = Depends(login_required)) -> User:
    if not user.is_admin:
        raise AdminRequired()
    return user
