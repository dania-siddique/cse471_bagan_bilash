"""Orders, transactions (Akash) and live delivery tracking (Mrittika).

CRUD (v3.0):
  Orders        create  POST /shop/{id}/buy (marketplace.py)
                read    GET /orders, GET /orders/{id}, GET /orders/{id}/track, GET /api/orders/{id}/location
                update  PUT /orders/{id}      buyer changes address/phone before delivery
                delete  DELETE /orders/{id}   buyer (or admin) cancels before delivery
  Transactions  create  with every order · read GET /transactions
                update  PUT /transactions/{id}  pay a Cash on Delivery order online instead
                delete  never: money records are kept. Cancelling the order marks the
                        transaction Refunded (was paid) or Cancelled (was pending).
"""
from fastapi import APIRouter, Depends, Form, HTTPException, Request
from sqlalchemy.orm import Session

from app.config import PAYMENT_METHODS
from app.database import get_db, now
from app.models import Order, Transaction, User
from app.security import login_required
from app.services import tracking
from app.templating import flash, redirect, render

FINISHED = ("Delivered", "Cancelled")

router = APIRouter(tags=["Orders & delivery"])


def refresh_delivery(order: Order, db: Session) -> float:
    """Bring order.status up to date with the simulated courier; return progress."""
    if order.status == "Cancelled":
        return 0.0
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


def _buyer_order(db: Session, order_id: int, user: User) -> Order:
    """Only the buyer (or an admin) may change or cancel an order."""
    order = _visible_order(db, order_id, user)
    if order.buyer_id != user.id and not user.is_admin:
        raise HTTPException(403, "Only the buyer can change this order.")
    refresh_delivery(order, db)
    return order


@router.put("/orders/{order_id}")
def update_order(order_id: int, request: Request, address: str = Form(...), phone: str = Form(...),
                 user: User = Depends(login_required), db: Session = Depends(get_db)):
    order = _buyer_order(db, order_id, user)
    if order.status in FINISHED:
        flash(request, f"This order is {order.status.lower()}, so it can no longer be changed.", "error")
    elif len(address.strip()) < 5 or not phone.strip().lstrip("+").isdigit():
        flash(request, "Enter a delivery address and a phone number (digits only).", "error")
    else:
        order.address, order.phone = address.strip(), phone.strip()
        db.commit()
        flash(request, "Delivery details updated. The courier has the new address.")
    return redirect(f"/orders/{order.id}")


@router.delete("/orders/{order_id}")
def cancel_order(order_id: int, request: Request, user: User = Depends(login_required),
                 db: Session = Depends(get_db)):
    """Cancelling keeps the row (sellers and admins still see it) but undoes its effects."""
    order = _buyer_order(db, order_id, user)
    if order.status in FINISHED:
        flash(request, f"This order is already {order.status.lower()}.", "error")
        return redirect(f"/orders/{order.id}")
    order.status = "Cancelled"
    order.listing.stock += order.quantity            # plants go back on sale
    txn = order.transaction
    if txn:
        txn.status = "Refunded" if txn.status == "Paid" else "Cancelled"
    db.commit()                                      # all three changes saved together
    flash(request, f"Order #{order.id} cancelled." + (" Your payment was refunded." if txn and txn.status == "Refunded" else ""), "info")
    return redirect(f"/orders/{order.id}")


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
    online = [m for m in PAYMENT_METHODS if m != "Cash on Delivery"]
    return render(request, "transactions.html",
                  {"transactions": txns, "paid": paid, "pending": pending, "online_methods": online})


@router.put("/transactions/{transaction_id}")
def pay_online(transaction_id: int, request: Request, method: str = Form(...),
               user: User = Depends(login_required), db: Session = Depends(get_db)):
    """Switch a pending Cash on Delivery payment to bKash / Nagad / Card (simulated as paid)."""
    txn = db.get(Transaction, transaction_id)
    if txn is None or txn.user_id != user.id:
        raise HTTPException(404, "Transaction not found.")
    if txn.status != "Pending":
        flash(request, f"This payment is {txn.status.lower()}, so it cannot be changed.", "error")
    elif method not in PAYMENT_METHODS or method == "Cash on Delivery":
        flash(request, "Choose bKash, Nagad or Card.", "error")
    else:
        txn.method, txn.status = method, "Paid"
        db.commit()
        flash(request, f"Paid ৳{txn.amount:,.0f} with {method}. Reference {txn.reference}.")
    return redirect("/transactions")
