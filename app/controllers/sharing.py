"""Plant donation and plant swap (Mrittika).

Old version: raw sqlite3 with a separate database.db, HTML built with
f-strings (so a donor named <script> could run code in other people's
browsers), and anonymous entries. Now: shared models, Jinja escaping,
entries tied to accounts, plus "claim" for donations.

CRUD (v3.0):
  Donations  GET /donations · POST /donations
             PUT /donations/{id} (donor, while unclaimed) · DELETE /donations/{id} (donor or admin)
             PUT /donations/{id}/claim (someone else takes it)
  Swaps      GET /swaps · POST /swaps
             PUT /swaps/{id} (owner edits) · DELETE /swaps/{id} (owner or admin)
             PUT /swaps/{id}/close (owner) · POST /swaps/{id}/interests (someone else)
"""
from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Donation, SwapInterest, SwapRequest, User
from app.security import get_current_user, login_required
from app.services.uploads import UploadError, save_image
from app.templating import flash, redirect, render

router = APIRouter(tags=["Sharing"])


# ---------- Donations ----------

@router.get("/donations")
def donations(request: Request, db: Session = Depends(get_db)):
    items = db.query(Donation).order_by(Donation.claimed_by_id.isnot(None), Donation.created_at.desc()).all()
    return render(request, "sharing/donations.html", {"donations": items})


@router.post("/donations")
def add_donation(request: Request, plant_type: str = Form(...), quantity: int = Form(...),
                 location: str = Form(...), note: str = Form(""),
                 user: User = Depends(login_required), db: Session = Depends(get_db)):
    if not plant_type.strip() or not location.strip() or not 1 <= quantity <= 100:
        flash(request, "Fill in the plant, a quantity of 1-100 and a pickup area.", "error")
        return redirect("/donations")
    db.add(Donation(donor_id=user.id, plant_type=plant_type.strip()[:100], quantity=quantity,
                    location=location.strip()[:150], note=note.strip()[:500]))
    db.commit()
    flash(request, "Thank you! Your donation is listed.")
    return redirect("/donations")


def _donation_or_404(db: Session, donation_id: int) -> Donation:
    donation = db.get(Donation, donation_id)
    if donation is None:
        raise HTTPException(404, "Donation not found.")
    return donation


@router.put("/donations/{donation_id}")
def update_donation(donation_id: int, request: Request, plant_type: str = Form(...), quantity: int = Form(...),
                    location: str = Form(...), note: str = Form(""),
                    user: User = Depends(login_required), db: Session = Depends(get_db)):
    donation = _donation_or_404(db, donation_id)
    if donation.donor_id != user.id:
        raise HTTPException(403, "Only the donor can edit a donation.")
    if donation.claimed_by_id:
        flash(request, "This donation is already claimed, so it can no longer be changed.", "error")
    elif not plant_type.strip() or not location.strip() or not 1 <= quantity <= 100:
        flash(request, "Fill in the plant, a quantity of 1-100 and a pickup area.", "error")
    else:
        donation.plant_type, donation.quantity = plant_type.strip()[:100], quantity
        donation.location, donation.note = location.strip()[:150], note.strip()[:500]
        db.commit()
        flash(request, "Donation updated.")
    return redirect("/donations")


@router.delete("/donations/{donation_id}")
def delete_donation(donation_id: int, request: Request, user: User = Depends(login_required),
                    db: Session = Depends(get_db)):
    donation = _donation_or_404(db, donation_id)
    if donation.donor_id != user.id and not user.is_admin:
        raise HTTPException(403, "Only the donor can remove a donation.")
    db.delete(donation)
    db.commit()
    flash(request, "Donation removed.", "info")
    return redirect("/donations")


@router.put("/donations/{donation_id}/claim")
def claim_donation(donation_id: int, request: Request, user: User = Depends(login_required),
                   db: Session = Depends(get_db)):
    donation = _donation_or_404(db, donation_id)
    if donation.donor_id == user.id:
        flash(request, "You cannot claim your own donation.", "error")
    elif donation.claimed_by_id:
        flash(request, "Someone already claimed this one.", "error")
    else:
        donation.claimed_by_id = user.id
        db.commit()
        flash(request, f"Claimed! Contact {donation.donor.username} ({donation.donor.email}) to pick it up.")
    return redirect("/donations")


# ---------- Swaps ----------

@router.get("/swaps")
def swaps(request: Request, db: Session = Depends(get_db), user: User | None = Depends(get_current_user)):
    open_swaps = db.query(SwapRequest).filter_by(is_open=True).order_by(SwapRequest.created_at.desc()).all()
    mine = []
    if user:
        mine = db.query(SwapRequest).filter_by(owner_id=user.id).order_by(SwapRequest.created_at.desc()).all()
    return render(request, "sharing/swaps.html", {"swaps": open_swaps, "mine": mine})


@router.post("/swaps")
def add_swap(request: Request, plant_name: str = Form(...), wants: str = Form(...),
             picture: UploadFile | None = File(None),
             user: User = Depends(login_required), db: Session = Depends(get_db)):
    if not plant_name.strip() or not wants.strip():
        flash(request, "Say what you are offering and what you want.", "error")
        return redirect("/swaps")
    try:
        picture_path = save_image(picture)
    except UploadError as exc:
        flash(request, str(exc), "error")
        return redirect("/swaps")
    db.add(SwapRequest(owner_id=user.id, plant_name=plant_name.strip()[:100],
                       wants=wants.strip()[:150], picture=picture_path))
    db.commit()
    flash(request, "Swap offer posted.")
    return redirect("/swaps")


def _swap_or_404(db: Session, swap_id: int) -> SwapRequest:
    swap = db.get(SwapRequest, swap_id)
    if swap is None:
        raise HTTPException(404, "Swap not found.")
    return swap


@router.put("/swaps/{swap_id}")
def update_swap(swap_id: int, request: Request, plant_name: str = Form(...), wants: str = Form(...),
                picture: UploadFile | None = File(None),
                user: User = Depends(login_required), db: Session = Depends(get_db)):
    swap = _swap_or_404(db, swap_id)
    if swap.owner_id != user.id:
        raise HTTPException(403, "Only the owner can edit a swap.")
    if not plant_name.strip() or not wants.strip():
        flash(request, "Say what you are offering and what you want.", "error")
        return redirect("/swaps")
    try:
        picture_path = save_image(picture)   # None = keep the old photo
    except UploadError as exc:
        flash(request, str(exc), "error")
        return redirect("/swaps")
    swap.plant_name, swap.wants = plant_name.strip()[:100], wants.strip()[:150]
    if picture_path:
        swap.picture = picture_path
    db.commit()
    flash(request, "Swap offer updated.")
    return redirect("/swaps")


@router.delete("/swaps/{swap_id}")
def delete_swap(swap_id: int, request: Request, user: User = Depends(login_required),
                db: Session = Depends(get_db)):
    swap = _swap_or_404(db, swap_id)
    if swap.owner_id != user.id and not user.is_admin:
        raise HTTPException(403, "Only the owner can delete a swap.")
    db.delete(swap)   # the interest messages go with it (cascade)
    db.commit()
    flash(request, "Swap offer deleted.", "info")
    return redirect("/swaps")


@router.post("/swaps/{swap_id}/interests")
def show_interest(swap_id: int, request: Request, message: str = Form(...),
                  user: User = Depends(login_required), db: Session = Depends(get_db)):
    swap = _swap_or_404(db, swap_id)
    if swap.owner_id == user.id:
        flash(request, "That is your own swap.", "error")
    elif not swap.is_open:
        flash(request, "That swap is closed.", "error")
    elif not message.strip():
        flash(request, "Write a short message to the owner.", "error")
    else:
        db.add(SwapInterest(swap_id=swap.id, user_id=user.id, message=message.strip()[:500]))
        db.commit()
        flash(request, f"Sent! {swap.owner.username} will see your message.")
    return redirect("/swaps")


@router.put("/swaps/{swap_id}/close")
def close_swap(swap_id: int, request: Request, user: User = Depends(login_required),
               db: Session = Depends(get_db)):
    swap = _swap_or_404(db, swap_id)
    if swap.owner_id != user.id:
        raise HTTPException(403, "Only the owner can close a swap.")
    swap.is_open = False
    db.commit()
    flash(request, "Swap closed.", "info")
    return redirect("/swaps")
