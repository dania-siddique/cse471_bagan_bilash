"""Community posts and gardening challenges (Akash).

CRUD (v3.0):
  Posts       GET /community · POST /community/posts
              PUT /community/posts/{id} (author) · DELETE /community/posts/{id} (author or admin)
  Challenges  GET /challenges · POST /challenges (admin)
              PUT /challenges/{id} (admin) · DELETE /challenges/{id} (admin)
  Joining     POST /challenges/{id}/participants (join) · DELETE /challenges/{id}/participants (leave)
"""
from fastapi import APIRouter, Depends, Form, HTTPException, Request
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Challenge, ChallengeParticipant, Post, User
from app.security import admin_required, get_current_user, login_required
from app.templating import flash, redirect, render

router = APIRouter(tags=["Community"])


# ---------- Posts ----------

@router.get("/community")
def posts(request: Request, db: Session = Depends(get_db)):
    all_posts = db.query(Post).order_by(Post.created_at.desc()).all()
    return render(request, "community/posts.html", {"posts": all_posts})


@router.post("/community/posts")
def create_post(request: Request, title: str = Form(...), body: str = Form(...),
                user: User = Depends(login_required), db: Session = Depends(get_db)):
    if not title.strip() or not body.strip():
        flash(request, "A post needs a title and some text.", "error")
        return redirect("/community")
    db.add(Post(author_id=user.id, title=title.strip()[:150], body=body.strip()[:5000]))
    db.commit()
    flash(request, "Posted!")
    return redirect("/community")


def _post_or_404(db: Session, post_id: int) -> Post:
    post = db.get(Post, post_id)
    if post is None:
        raise HTTPException(404, "Post not found.")
    return post


@router.put("/community/posts/{post_id}")
def update_post(post_id: int, request: Request, title: str = Form(...), body: str = Form(...),
                user: User = Depends(login_required), db: Session = Depends(get_db)):
    post = _post_or_404(db, post_id)
    if post.author_id != user.id:
        raise HTTPException(403, "You can only edit your own posts.")
    if not title.strip() or not body.strip():
        flash(request, "A post needs a title and some text.", "error")
        return redirect("/community")
    post.title, post.body = title.strip()[:150], body.strip()[:5000]
    db.commit()
    flash(request, "Post updated.")
    return redirect("/community")


@router.delete("/community/posts/{post_id}")
def delete_post(post_id: int, request: Request, user: User = Depends(login_required),
                db: Session = Depends(get_db)):
    post = _post_or_404(db, post_id)
    if post.author_id != user.id and not user.is_admin:
        raise HTTPException(403, "You can only delete your own posts.")
    db.delete(post)
    db.commit()
    flash(request, "Post deleted.", "info")
    return redirect("/community")


# ---------- Challenges ----------

@router.get("/challenges")
def challenges(request: Request, db: Session = Depends(get_db),
               user: User | None = Depends(get_current_user)):
    items = db.query(Challenge).order_by(Challenge.created_at.desc()).all()
    joined = set()
    if user:
        joined = {p.challenge_id for p in db.query(ChallengeParticipant).filter_by(user_id=user.id)}
    return render(request, "community/challenges.html", {"challenges": items, "joined": joined})


@router.post("/challenges")
def create_challenge(request: Request, title: str = Form(...), description: str = Form(...),
                     admin: User = Depends(admin_required), db: Session = Depends(get_db)):
    if not title.strip() or not description.strip():
        flash(request, "A challenge needs a title and a description.", "error")
        return redirect("/challenges")
    db.add(Challenge(title=title.strip()[:150], description=description.strip(), created_by_id=admin.id))
    db.commit()
    flash(request, "Challenge created.")
    return redirect("/challenges")


def _challenge_or_404(db: Session, challenge_id: int) -> Challenge:
    challenge = db.get(Challenge, challenge_id)
    if challenge is None:
        raise HTTPException(404, "Challenge not found.")
    return challenge


@router.put("/challenges/{challenge_id}")
def update_challenge(challenge_id: int, request: Request, title: str = Form(...), description: str = Form(...),
                     admin: User = Depends(admin_required), db: Session = Depends(get_db)):
    challenge = _challenge_or_404(db, challenge_id)
    if not title.strip() or not description.strip():
        flash(request, "A challenge needs a title and a description.", "error")
        return redirect("/challenges")
    challenge.title, challenge.description = title.strip()[:150], description.strip()
    db.commit()
    flash(request, "Challenge updated.")
    return redirect("/challenges")


@router.delete("/challenges/{challenge_id}")
def delete_challenge(challenge_id: int, request: Request, admin: User = Depends(admin_required),
                     db: Session = Depends(get_db)):
    db.delete(_challenge_or_404(db, challenge_id))   # participants are removed too (cascade)
    db.commit()
    flash(request, "Challenge deleted.", "info")
    return redirect("/challenges")


@router.post("/challenges/{challenge_id}/participants")
def join_challenge(challenge_id: int, request: Request, user: User = Depends(login_required),
                   db: Session = Depends(get_db)):
    challenge = _challenge_or_404(db, challenge_id)
    if not db.query(ChallengeParticipant).filter_by(challenge_id=challenge.id, user_id=user.id).first():
        db.add(ChallengeParticipant(challenge_id=challenge.id, user_id=user.id))
        db.commit()
        flash(request, f"You joined “{challenge.title}”. Good luck!")
    return redirect("/challenges")


@router.delete("/challenges/{challenge_id}/participants")
def leave_challenge(challenge_id: int, request: Request, user: User = Depends(login_required),
                    db: Session = Depends(get_db)):
    entry = db.query(ChallengeParticipant).filter_by(challenge_id=challenge_id, user_id=user.id).first()
    if entry:
        db.delete(entry)
        db.commit()
        flash(request, "You left the challenge.", "info")
    return redirect("/challenges")
