"""Admin dashboard (Akash's admin panel, extended)."""
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import (Challenge, ChatMessage, Donation, Order, PlantListing, Post,
                        SwapRequest, Transaction, User)
from app.security import admin_required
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


@router.post("/users/{user_id}/toggle-admin")
def toggle_admin(user_id: int, request: Request, admin: User = Depends(admin_required),
                 db: Session = Depends(get_db)):
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(404, "User not found.")
    if user.id == admin.id:
        flash(request, "You cannot remove your own admin rights.", "error")
        return redirect("/admin")
    user.is_admin = not user.is_admin
    db.commit()
    flash(request, f"{user.username} is {'now an admin' if user.is_admin else 'no longer an admin'}.")
    return redirect("/admin")
