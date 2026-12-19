"""Profiles and the member directory (Module 1, Dania; account update from Mahidur).

CRUD: create = POST /register (auth.py) · read = GET /members, /profile/{username}
      update = PUT /profile · delete = DELETE /profile
"""
from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import PlantListing, Post, SwapRequest, User
from app.security import hash_password, login_required, verify_password
from app.services.accounts import delete_user, why_not_deletable
from app.services.uploads import UploadError, save_image
from app.templating import flash, redirect, render

router = APIRouter(tags=["Profiles"])


@router.get("/members")
def members(request: Request, db: Session = Depends(get_db)):
    users = db.query(User).order_by(User.created_at.desc()).all()
    return render(request, "profile/members.html", {"users": users})


# /profile/edit must be declared BEFORE /profile/{username}, otherwise FastAPI
# would treat "edit" as a username.
@router.get("/profile/edit")
def edit_form(request: Request, user: User = Depends(login_required)):
    return render(request, "profile/edit.html", {"user": user, "errors": []})


@router.put("/profile")
def update_profile(
    request: Request,
    full_name: str = Form(""),
    email: str = Form(...),
    bio: str = Form(""),
    picture: UploadFile | None = File(None),
    current_password: str = Form(""),
    new_password: str = Form(""),
    user: User = Depends(login_required),
    db: Session = Depends(get_db),
):
    # `user` and `db` share one session: FastAPI runs get_db once per request
    # and reuses it for every dependency, so changes to `user` are saved by db.commit().
    errors = []
    email = email.strip().lower()
    if db.query(User).filter(User.email == email, User.id != user.id).first():
        errors.append("Another account already uses that email.")
    if new_password:
        if not verify_password(current_password, user.password_hash):
            errors.append("Your current password is wrong, so the password was not changed.")
        elif len(new_password) < 6:
            errors.append("New password must be at least 6 characters.")
    try:
        picture_path = save_image(picture)
    except UploadError as exc:
        errors.append(str(exc))
        picture_path = None
    if errors:
        return render(request, "profile/edit.html", {"user": user, "errors": errors}, 400)

    user.full_name = full_name.strip()[:100]
    user.email = email
    user.bio = bio.strip()[:1000]
    if picture_path:
        user.profile_picture = picture_path
    if new_password:
        user.password_hash = hash_password(new_password)
    db.commit()
    flash(request, "Profile updated.")
    return redirect(f"/profile/{user.username}")


@router.delete("/profile")
def delete_account(request: Request, password: str = Form(""), user: User = Depends(login_required),
                   db: Session = Depends(get_db)):
    """Delete your own account. Asks for the password so a stray click cannot do it."""
    if not verify_password(password, user.password_hash):
        flash(request, "Wrong password, so your account was not deleted.", "error")
        return redirect("/profile/edit")
    reason = why_not_deletable(db, user)
    if reason:
        flash(request, reason.replace(user.username + " has", "You have"), "error")
        return redirect("/profile/edit")
    delete_user(db, user)
    db.commit()
    request.session.clear()
    flash(request, "Your account and everything in it was deleted. Goodbye!", "info")
    return redirect("/")


@router.get("/profile/{username}")
def view_profile(username: str, request: Request, db: Session = Depends(get_db)):
    person = db.query(User).filter(User.username == username).first()
    if person is None:
        raise HTTPException(404, "No member with that username.")
    context = {
        "person": person,
        "listings": db.query(PlantListing).filter_by(seller_id=person.id).filter(PlantListing.stock > 0).all(),
        "posts": db.query(Post).filter_by(author_id=person.id).order_by(Post.created_at.desc()).limit(5).all(),
        "swaps": db.query(SwapRequest).filter_by(owner_id=person.id, is_open=True).all(),
    }
    return render(request, "profile/view.html", context)
