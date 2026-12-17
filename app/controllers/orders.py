"""Orders, transactions (Akash) and live delivery tracking (Mrittika)."""
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from app.database import get_db, now
from app.models import Order, Transaction, User
from app.security import login_required
from app.services import tracking
from app.templating import render

router = APIRouter(tags=["Orders & delivery"])


def refresh_delivery(order: Order, db: Session) -> float:
    """Bring order.status up to date with the simulated courier; return progress."""
    p = tracking.progress(order.created_at, now())
    status = tracking.status_for(p)
    if status != order.status:
        order.status = status
        if status == "Delivered":
            order.delivered_at = now()
            if order.transaction and order.transaction.status == "Pending":
                order.transaction.status = "Paid"  # cash collected at the door
        db.commit()
    return p


def _visible_order(db: Session, order_id: int, user: User) -> Order:
    """Buyer, the plant's seller and admins may see an order."""
    order = db.get(Order, order_id)
    if order is None:
        raise HTTPException(404, "Order not found.")
    if user.id not in (order.buyer_id, order.listing.seller_id) and not user.is_admin:
        raise HTTPException(403, "That is not your order.")
    return order


@router.get("/orders")
def my_orders(request: Request, user: User = Depends(login_required), db: Session = Depends(get_db)):
    orders = db.query(Order).filter_by(buyer_id=user.id).order_by(Order.created_at.desc()).all()
    for order in orders:
        refresh_delivery(order, db)
    return render(request, "orders/list.html", {"orders": orders})


@router.get("/orders/{order_id}")
def order_detail(order_id: int, request: Request, user: User = Depends(login_required),
                 db: Session = Depends(get_db)):
    order = _visible_order(db, order_id, user)
    refresh_delivery(order, db)
    return render(request, "orders/detail.html", {"order": order})


@router.get("/orders/{order_id}/track")
def track_page(order_id: int, request: Request, user: User = Depends(login_required),
               db: Session = Depends(get_db)):
    order = _visible_order(db, order_id, user)
    return render(request, "orders/track.html", {"order": order, "hub": tracking.HUB})


@router.get("/api/orders/{order_id}/location")
def order_location(order_id: int, user: User = Depends(login_required), db: Session = Depends(get_db)):
    """JSON the tracking map asks for every few seconds."""
    order = _visible_order(db, order_id, user)
    p = refresh_delivery(order, db)
    lat, lng = tracking.position((order.dest_lat, order.dest_lng), p)
    return {
        "order_id": order.id, "status": order.status, "progress": round(p * 100),
        "courier": {"lat": lat, "lng": lng},
        "destination": {"lat": order.dest_lat, "lng": order.dest_lng},
        "hub": {"lat": tracking.HUB[0], "lng": tracking.HUB[1]},
    }


@router.get("/transactions")
def my_transactions(request: Request, user: User = Depends(login_required), db: Session = Depends(get_db)):
    txns = db.query(Transaction).filter_by(user_id=user.id).order_by(Transaction.created_at.desc()).all()
    paid = sum(t.amount for t in txns if t.status == "Paid")
    pending = sum(t.amount for t in txns if t.status == "Pending")
    return render(request, "transactions.html", {"transactions": txns, "paid": paid, "pending": pending})
