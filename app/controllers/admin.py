"""Admin dashboard (Akash's admin panel, extended).

CRUD on member accounts (v3.0), admins only:
  read    GET /admin                      statistics, members, latest transactions
  create  POST /admin/users               make an account (e.g. for a seller who asked by phone)
  update  PUT /admin/users/{id}/role      make or remove an admin
  delete  DELETE /admin/users/{id}        remove a member (not yourself, not anyone with orders)
"""
from fastapi import APIRouter, Depends, Form, HTTPException, Request
from sqlalchemy.orm import Session

from app.controllers.auth import account_errors
from app.database import get_db
from app.models import (Challenge, ChatMessage, Donation, Order, PlantListing, Post,
                        SwapRequest, Transaction, User)
from app.security import admin_required, hash_password
from app.services.accounts import delete_user, why_not_deletable
from app.templating import flash, redirect, render

router = APIRouter(prefix="/admin", tags=["Admin"])


@router.get("")
def dashboard(request: Request, admin: User = Depends(admin_required), db: Session = Depends(get_db)):
    stats = {
        "Members": db.query(User).count(),
        "Plants listed": db.query(PlantListing).filter(PlantListing.stock > 0).count(),
        "Orders": db.query(Order).count(),
        "Posts": db.query(Post).count(),
        "Challenges": db.query(Challenge).count(),
        "Donations": db.query(Donation).count(),
        "Open swaps": db.query(SwapRequest).filter_by(is_open=True).count(),
        "Chat messages": db.query(ChatMessage).count(),
    }
    paid = [t.amount for t in db.query(Transaction).filter_by(status="Paid")]
    context = {
        "stats": stats,
        "revenue": sum(paid),
        "users": db.query(User).order_by(User.created_at).all(),
        "transactions": db.query(Transaction).order_by(Transaction.created_at.desc()).limit(10).all(),
    }
    return render(request, "admin/dashboard.html", context)


@router.post("/users")
def create_user(request: Request, username: str = Form(...), email: str = Form(...), password: str = Form(...),
                make_admin: bool = Form(False), admin: User = Depends(admin_required),
                db: Session = Depends(get_db)):
    username, email = username.strip(), email.strip().lower()
    errors = account_errors(db, username, email, password, password)
    if errors:
        flash(request, " ".join(errors), "error")
        return redirect("/admin")
    db.add(User(username=username, email=email, password_hash=hash_password(password), is_admin=make_admin))
    db.commit()
    flash(request, f"Account {username} created{' as an admin' if make_admin else ''}. Send them the password.")
    return redirect("/admin")


def _user_or_404(db: Session, user_id: int) -> User:
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(404, "User not found.")
    return user


@router.put("/users/{user_id}/role")
def change_role(user_id: int, request: Request, admin: User = Depends(admin_required),
                db: Session = Depends(get_db)):
    user = _user_or_404(db, user_id)
    if user.id == admin.id:
        flash(request, "You cannot remove your own admin rights.", "error")
        return redirect("/admin")
    user.is_admin = not user.is_admin
    db.commit()
    flash(request, f"{user.username} is {'now an admin' if user.is_admin else 'no longer an admin'}.")
    return redirect("/admin")


@router.delete("/users/{user_id}")
def remove_user(user_id: int, request: Request, admin: User = Depends(admin_required),
                db: Session = Depends(get_db)):
    user = _user_or_404(db, user_id)
    if user.id == admin.id:
        flash(request, "To delete your own account, use your profile page.", "error")
        return redirect("/admin")
    reason = why_not_deletable(db, user)
    if reason:
        flash(request, reason, "error")
        return redirect("/admin")
    name = user.username
    delete_user(db, user)
    db.commit()
    flash(request, f"{name} and their content were removed.", "info")
    return redirect("/admin")
