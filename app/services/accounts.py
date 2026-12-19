"""Deleting an account (v3.0). Used by DELETE /profile and DELETE /admin/users/{id}.

Other tables point at users.id, so we remove or detach those rows first.
Accounts with orders (bought or sold) are kept: order and payment records
are money history and must not disappear.
"""
from sqlalchemy.orm import Session

from app.models import (Challenge, ChallengeParticipant, ChatMessage, Donation, Order, PlantGuide,
                        PlantListing, Post, Reminder, SwapInterest, SwapRequest, User)


def why_not_deletable(db: Session, user: User) -> str | None:
    """None if the account can be deleted, otherwise the reason."""
    has_orders = (
        db.query(Order).filter_by(buyer_id=user.id).first()
        or db.query(Order).join(PlantListing).filter(PlantListing.seller_id == user.id).first()
    )
    if has_orders:
        return f"{user.username} has orders, and order and payment records must be kept."
    if user.is_admin and db.query(User).filter_by(is_admin=True).count() == 1:
        return "This is the last admin account. Make someone else an admin first."
    return None


def delete_user(db: Session, user: User) -> None:
    """Remove the user and everything that belongs only to them (caller commits)."""
    uid = user.id
    db.query(Reminder).filter_by(user_id=uid).delete()
    db.query(ChatMessage).filter_by(user_id=uid).delete()
    db.query(ChallengeParticipant).filter_by(user_id=uid).delete()
    db.query(SwapInterest).filter_by(user_id=uid).delete()
    for swap in db.query(SwapRequest).filter_by(owner_id=uid):
        db.delete(swap)                      # its interests go with it (cascade)
    for challenge in db.query(Challenge).filter_by(created_by_id=uid):
        db.delete(challenge)                 # its participants go with it (cascade)
    db.query(Post).filter_by(author_id=uid).delete()
    db.query(Donation).filter_by(donor_id=uid).delete()
    # Donations they claimed become available again.
    db.query(Donation).filter_by(claimed_by_id=uid).update({"claimed_by_id": None})
    db.query(PlantListing).filter_by(seller_id=uid).delete()   # none have orders (checked above)
    db.query(PlantGuide).filter_by(updated_by_id=uid).update({"updated_by_id": None})
    db.delete(user)
