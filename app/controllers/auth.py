"""Register / log in / log out (Module 1, Dania)."""
import re

from fastapi import APIRouter, Depends, Form, Request
from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User
from app.security import hash_password, verify_password
from app.templating import flash, redirect, render

router = APIRouter(tags=["Accounts"])

USERNAME_RE = re.compile(r"^[A-Za-z0-9_]{3,30}$")


def _safe_next(url: str | None) -> str:
    """Only allow redirects inside this site (blocks 'next=https://evil.com')."""
    if url and url.startswith("/") and not url.startswith("//"):
        return url
    return "/"


def account_errors(db: Session, username: str, email: str, password: str, confirm_password: str) -> list[str]:
    """Checks for a new account. Also used when an admin creates one (admin.py)."""
    errors = []
    if not USERNAME_RE.match(username):
        errors.append("Username must be 3-30 letters, numbers or underscores.")
    if not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email):
        errors.append("Please enter a valid email address.")
    if len(password) < 6:
        errors.append("Password must be at least 6 characters.")
    if password != confirm_password:
        errors.append("The two passwords do not match.")
    if db.query(User).filter(func.lower(User.username) == username.lower()).first():
        errors.append("That username is already taken.")
    if db.query(User).filter(User.email == email).first():
        errors.append("An account with that email already exists.")
    return errors


@router.get("/register")
def register_form(request: Request):
    return render(request, "auth/register.html", {"form": {}, "errors": []})


@router.post("/register")
def register(
    request: Request,
    username: str = Form(...),
    email: str = Form(...),
    password: str = Form(...),
    confirm_password: str = Form(...),
    db: Session = Depends(get_db),
):
    username, email = username.strip(), email.strip().lower()
    errors = account_errors(db, username, email, password, confirm_password)
    if errors:
        form = {"username": username, "email": email}
        return render(request, "auth/register.html", {"form": form, "errors": errors}, 400)

    user = User(username=username, email=email, password_hash=hash_password(password))
    db.add(user)
    db.commit()
    request.session["user_id"] = user.id
    flash(request, f"Welcome to Bagan Bilash, {username}! Add a photo and bio to your profile.")
    return redirect("/profile/edit")


@router.get("/login")
def login_form(request: Request, next: str = "/"):
    return render(request, "auth/login.html", {"next": _safe_next(next), "error": None})


@router.post("/login")
def login(
    request: Request,
    login: str = Form(...),
    password: str = Form(...),
    next: str = Form("/"),
    db: Session = Depends(get_db),
):
    login = login.strip()
    user = (
        db.query(User)
        .filter(or_(func.lower(User.username) == login.lower(), User.email == login.lower()))
        .first()
    )
    if user is None or not verify_password(password, user.password_hash):
        context = {"next": _safe_next(next), "error": "Wrong username/email or password.", "login": login}
        return render(request, "auth/login.html", context, 400)
    request.session.clear()
    request.session["user_id"] = user.id
    flash(request, f"Welcome back, {user.display_name}!")
    return redirect(_safe_next(next))


@router.post("/logout")
def logout(request: Request):
    request.session.clear()
    flash(request, "You have been logged out.", "info")
    return redirect("/")
