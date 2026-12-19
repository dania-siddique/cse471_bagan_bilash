"""Buyer catalogue and seller dashboard (Module 3, Mahidur), checkout (Akash).

CRUD (v3.0):
  Listings  GET /shop (everyone), GET /sell (your own) · POST /sell
            PUT /sell/{id} · DELETE /sell/{id}
  Orders    POST /shop/{id}/buy creates an order; reading, changing and
            cancelling orders is in orders.py
"""
import random

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile
from sqlalchemy.orm import Session

from app.config import PAYMENT_METHODS
from app.database import get_db, now
from app.models import Order, PlantListing, Transaction, User
from app.security import login_required
from app.services.tracking import random_destination
from app.services.uploads import UploadError, save_image
from app.templating import flash, redirect, render

router = APIRouter(tags=["Marketplace"])


def _listing_or_404(db: Session, listing_id: int) -> PlantListing:
    listing = db.get(PlantListing, listing_id)
    if listing is None:
        raise HTTPException(404, "That plant is not listed.")
    return listing


# ---------- Buyer side ----------

@router.get("/shop")
def catalogue(request: Request, q: str = "", db: Session = Depends(get_db)):
    query = db.query(PlantListing).filter(PlantListing.stock > 0)
    if q.strip():
        query = query.filter(PlantListing.name.ilike(f"%{q.strip()}%"))
    listings = query.order_by(PlantListing.created_at.desc()).all()
    return render(request, "shop/catalogue.html", {"listings": listings, "q": q})


@router.get("/shop/{listing_id}/buy")
def checkout_form(listing_id: int, request: Request, user: User = Depends(login_required),
                  db: Session = Depends(get_db)):
    listing = _listing_or_404(db, listing_id)
    if listing.seller_id == user.id:
        flash(request, "You cannot buy your own plant.", "error")
        return redirect("/shop")
    if listing.stock < 1:
        flash(request, "Sorry, that plant just sold out.", "error")
        return redirect("/shop")
    return render(request, "shop/checkout.html", {"listing": listing, "methods": PAYMENT_METHODS})


@router.post("/shop/{listing_id}/buy")
def place_order(
    listing_id: int,
    request: Request,
    quantity: int = Form(...),
    address: str = Form(...),
    phone: str = Form(...),
    method: str = Form(...),
    user: User = Depends(login_required),
    db: Session = Depends(get_db),
):
    listing = _listing_or_404(db, listing_id)
    error = None
    if listing.seller_id == user.id:
        error = "You cannot buy your own plant."
    elif not 1 <= quantity <= listing.stock:
        error = f"Choose a quantity between 1 and {listing.stock}."
    elif method not in PAYMENT_METHODS:
        error = "Choose a payment method."
    elif len(address.strip()) < 5 or not phone.strip().lstrip("+").isdigit():
        error = "Enter a delivery address and a phone number (digits only)."
    if error:
        flash(request, error, "error")
        return redirect(f"/shop/{listing_id}/buy")

    lat, lng = random_destination(random.randrange(1_000_000))
    order = Order(
        buyer_id=user.id, listing_id=listing.id, quantity=quantity,
        unit_price=listing.price, total=listing.price * quantity,
        address=address.strip(), phone=phone.strip(), dest_lat=lat, dest_lng=lng,
    )
    listing.stock -= quantity
    db.add(order)
    db.flush()  # gives order.id without committing yet
    db.add(Transaction(
        order_id=order.id, user_id=user.id, amount=order.total, method=method,
        # Online payments are simulated as instantly paid; cash is paid on delivery.
        status="Pending" if method == "Cash on Delivery" else "Paid",
        reference=f"BB-{now():%Y%m%d}-{order.id:04d}",
    ))
    db.commit()  # order, transaction and stock change are saved together
    flash(request, f"Order #{order.id} placed! You can track the delivery below.")
    return redirect(f"/orders/{order.id}")


# ---------- Seller side ----------

@router.get("/sell")
def seller_dashboard(request: Request, user: User = Depends(login_required), db: Session = Depends(get_db)):
    listings = db.query(PlantListing).filter_by(seller_id=user.id).order_by(PlantListing.created_at.desc()).all()
    sales = (
        db.query(Order).join(PlantListing).filter(PlantListing.seller_id == user.id)
        .order_by(Order.created_at.desc()).all()
    )
    return render(request, "shop/sell.html", {"listings": listings, "sales": sales})


@router.post("/sell")
def add_listing(
    request: Request,
    name: str = Form(...),
    price: float = Form(...),
    stock: int = Form(1),
    description: str = Form(""),
    image: UploadFile | None = File(None),
    user: User = Depends(login_required),
    db: Session = Depends(get_db),
):
    if not name.strip() or price <= 0 or stock < 1:
        flash(request, "Give a name, a price above 0 and at least 1 in stock.", "error")
        return redirect("/sell")
    try:
        image_path = save_image(image)
    except UploadError as exc:
        flash(request, str(exc), "error")
        return redirect("/sell")
    db.add(PlantListing(seller_id=user.id, name=name.strip()[:100], price=round(price, 2),
                        stock=stock, description=description.strip()[:1000], image=image_path))
    db.commit()
    flash(request, f"{name.strip()} is now in the shop.")
    return redirect("/sell")


def _own_listing(db: Session, listing_id: int, user: User) -> PlantListing:
    listing = _listing_or_404(db, listing_id)
    if listing.seller_id != user.id:
        raise HTTPException(403, "That is not your listing.")
    return listing


@router.put("/sell/{listing_id}")
def update_listing(
    listing_id: int,
    request: Request,
    price: float = Form(...),
    stock: int = Form(...),
    name: str | None = Form(None),          # the quick price/stock form leaves these out
    description: str | None = Form(None),
    image: UploadFile | None = File(None),
    user: User = Depends(login_required),
    db: Session = Depends(get_db),
):
    listing = _own_listing(db, listing_id, user)
    if price <= 0 or stock < 0 or (name is not None and not name.strip()):
        flash(request, "Give a name, a price above 0 and a stock of 0 or more.", "error")
        return redirect("/sell")
    try:
        image_path = save_image(image)   # None = keep the old photo
    except UploadError as exc:
        flash(request, str(exc), "error")
        return redirect("/sell")
    listing.price, listing.stock = round(price, 2), stock
    if name is not None:
        listing.name = name.strip()[:100]
    if description is not None:
        listing.description = description.strip()[:1000]
    if image_path:
        listing.image = image_path
    db.commit()
    flash(request, f"{listing.name} updated.")
    return redirect("/sell")


@router.delete("/sell/{listing_id}")
def delete_listing(listing_id: int, request: Request, user: User = Depends(login_required),
                   db: Session = Depends(get_db)):
    listing = _own_listing(db, listing_id, user)
    if db.query(Order).filter_by(listing_id=listing.id).first():
        # Orders still point at this listing, so keep the row and just hide it.
        listing.stock = 0
        flash(request, f"{listing.name} has orders, so it was hidden from the shop instead.", "info")
    else:
        db.delete(listing)
        flash(request, f"{listing.name} deleted.", "info")
    db.commit()
    return redirect("/sell")
