"""Module 3: listings, checkout, transactions, delivery tracking, admin."""
from datetime import timedelta

import pytest

from app.models import Order, PlantListing, Transaction, User


@pytest.fixture
def rose(alice, db):
    """Alice lists 5 roses at 200 taka."""
    alice.post("/sell", data={"name": "Rose", "price": 200, "stock": 5, "description": "Red"})
    return db.query(PlantListing).one()


def buy(client, listing_id, qty=2, method="bKash"):
    return client.post(f"/shop/{listing_id}/buy", data={
        "quantity": qty, "address": "House 1, Road 2, Banani", "phone": "01711111111", "method": method,
    }, follow_redirects=False)


# ---------- Listings (Mahidur) ----------

def test_listing_shows_in_shop_and_search(client, rose):
    assert "Rose" in client.get("/shop").text
    assert "Rose" in client.get("/shop?q=ros").text
    assert "Rose" not in client.get("/shop?q=tulip").text


def test_only_owner_can_edit_listing(bob, alice, rose, db):
    assert bob.post(f"/sell/{rose.id}/update", data={"price": 1, "stock": 1}).status_code == 403
    alice.post(f"/sell/{rose.id}/update", data={"price": 250, "stock": 9})
    db.refresh(rose)
    assert (rose.price, rose.stock) == (250, 9)


# ---------- Checkout + transactions (Akash) ----------

def test_buy_creates_order_transaction_and_reduces_stock(bob, rose, db):
    r = buy(bob, rose.id, qty=2)
    assert r.status_code == 303
    order = db.query(Order).one()
    db.refresh(rose)
    assert order.total == 400 and rose.stock == 3
    txn = db.query(Transaction).one()
    assert (txn.method, txn.status, txn.amount) == ("bKash", "Paid", 400)
    assert txn.reference.endswith(f"-{order.id:04d}")
    assert "BB-" in bob.get("/transactions").text


def test_cannot_overbuy_or_buy_own_plant(alice, bob, rose, db):
    buy(bob, rose.id, qty=6)            # only 5 in stock
    buy(alice, rose.id, qty=1)          # her own listing
    assert db.query(Order).count() == 0


def test_cannot_delete_listing_with_orders(alice, bob, rose, db):
    buy(bob, rose.id, qty=1)
    alice.post(f"/sell/{rose.id}/delete")
    db.refresh(rose)
    assert rose.stock == 0              # hidden, not deleted
    assert "Rose" not in bob.get("/shop").text


# ---------- Delivery tracking (Mrittika) ----------

def test_tracking_moves_and_cash_is_paid_on_delivery(bob, rose, db, monkeypatch):
    buy(bob, rose.id, qty=1, method="Cash on Delivery")
    order = db.query(Order).one()
    assert order.transaction.status == "Pending"

    data = bob.get(f"/api/orders/{order.id}/location").json()
    assert data["status"] == "Processing" and data["progress"] == 0

    # Pretend the order was placed 2 minutes ago (of a 3-minute delivery).
    order.created_at -= timedelta(minutes=2)
    db.commit()
    data = bob.get(f"/api/orders/{order.id}/location").json()
    assert data["status"] == "On the way" and 60 <= data["progress"] <= 70
    assert data["courier"] != data["hub"]

    order.created_at -= timedelta(minutes=5)
    db.commit()
    data = bob.get(f"/api/orders/{order.id}/location").json()
    assert data["status"] == "Delivered" and data["progress"] == 100
    db.expire_all()
    assert db.get(Order, order.id).transaction.status == "Paid"


def test_orders_are_private(bob, rose, db, client):
    from tests.conftest import login_client, make_user
    buy(bob, rose.id)
    make_user("eve")
    eve = login_client("eve")
    assert eve.get("/orders/1").status_code == 403
    assert eve.get("/api/orders/1/location").json()["detail"] == "That is not your order."
    assert client.get("/api/orders/1/location", follow_redirects=False).status_code == 303  # not logged in


# ---------- Admin (Akash) ----------

def test_admin_dashboard_and_role_toggle(admin, alice, db):
    assert alice.get("/admin").status_code == 403
    page = admin.get("/admin").text
    assert "Members" in page and "alice" in page
    alice_id = db.query(User).filter_by(username="alice").one().id
    admin.post(f"/admin/users/{alice_id}/toggle-admin")
    assert alice.get("/admin").status_code == 200
    boss_id = db.query(User).filter_by(username="boss").one().id
    admin.post(f"/admin/users/{boss_id}/toggle-admin")             # cannot demote yourself
    db.expire_all()
    assert db.get(User, boss_id).is_admin


def test_every_public_page_loads(client):
    for path in ["/", "/shop", "/guide", "/community", "/challenges", "/swaps", "/donations", "/members",
                 "/login", "/register"]:
        assert client.get(path).status_code == 200, path
    assert client.get("/nope").status_code == 404
