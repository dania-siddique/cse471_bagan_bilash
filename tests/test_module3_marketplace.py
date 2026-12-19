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
    assert bob.put(f"/sell/{rose.id}", data={"price": 1, "stock": 1}).status_code == 403
    alice.put(f"/sell/{rose.id}", data={"price": 250, "stock": 9})   # the quick price/stock form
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
    alice.delete(f"/sell/{rose.id}")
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
    assert client.get("/api/orders/1/location").status_code == 401   # not logged in: JSON error, not a page


# ---------- Admin (Akash) ----------

def test_admin_dashboard_and_role_toggle(admin, alice, db):
    assert alice.get("/admin").status_code == 403
    page = admin.get("/admin").text
    assert "Members" in page and "alice" in page
    alice_id = db.query(User).filter_by(username="alice").one().id
    admin.put(f"/admin/users/{alice_id}/role")
    assert alice.get("/admin").status_code == 200
    boss_id = db.query(User).filter_by(username="boss").one().id
    admin.put(f"/admin/users/{boss_id}/role")             # cannot demote yourself
    db.expire_all()
    assert db.get(User, boss_id).is_admin


def test_every_public_page_loads(client):
    for path in ["/", "/shop", "/guide", "/community", "/challenges", "/swaps", "/donations", "/members",
                 "/login", "/register"]:
        assert client.get(path).status_code == 200, path
    assert client.get("/nope").status_code == 404


# ---------- CRUD additions (v3.0) ----------

def test_full_listing_edit(alice, rose, db):
    alice.put(f"/sell/{rose.id}", data={"name": "Red rose", "price": 220, "stock": 4, "description": "10 inch pot"},
              files={"image": ("r.jpg", b"jpg", "image/jpeg")})
    db.refresh(rose)
    assert (rose.name, rose.price, rose.stock, rose.description) == ("Red rose", 220, 4, "10 inch pot")
    assert rose.image.startswith("uploads/")
    alice.put(f"/sell/{rose.id}", data={"name": " ", "price": 220, "stock": 4})   # empty name: rejected
    db.refresh(rose)
    assert rose.name == "Red rose"


def test_listing_without_orders_is_really_deleted(alice, rose, db):
    alice.delete(f"/sell/{rose.id}")
    assert db.query(PlantListing).count() == 0


def test_buyer_changes_address_then_cancels_with_refund(bob, alice, rose, db):
    buy(bob, rose.id, qty=2)                                      # bKash: paid at once
    order = db.query(Order).one()
    assert alice.put(f"/orders/{order.id}", data={"address": "Elsewhere 12", "phone": "017"}).status_code == 403
    bob.put(f"/orders/{order.id}", data={"address": "House 9, Road 4, Dhanmondi", "phone": "01822222222"})
    db.refresh(order)
    assert order.address.startswith("House 9")

    assert alice.delete(f"/orders/{order.id}").status_code == 403  # the seller cannot cancel it
    bob.delete(f"/orders/{order.id}")
    db.expire_all()
    order = db.get(Order, order.id)
    assert order.status == "Cancelled" and order.transaction.status == "Refunded"
    assert order.listing.stock == 5                                # plants back on sale
    assert bob.get(f"/api/orders/{order.id}/location").json()["status"] == "Cancelled"   # courier stops


def test_delivered_order_cannot_be_changed_or_cancelled(bob, rose, db):
    buy(bob, rose.id, qty=1, method="Cash on Delivery")
    order = db.query(Order).one()
    order.created_at -= timedelta(minutes=10)
    db.commit()
    bob.delete(f"/orders/{order.id}")
    db.expire_all()
    order = db.get(Order, order.id)
    assert order.status == "Delivered" and order.transaction.status == "Paid"


def test_pay_cash_order_online(bob, alice, rose, db):
    buy(bob, rose.id, qty=1, method="Cash on Delivery")
    txn = db.query(Transaction).one()
    assert alice.put(f"/transactions/{txn.id}", data={"method": "Nagad"}).status_code == 404   # not hers
    bob.put(f"/transactions/{txn.id}", data={"method": "Cash on Delivery"})                    # not online
    db.refresh(txn)
    assert txn.status == "Pending"
    bob.put(f"/transactions/{txn.id}", data={"method": "Nagad"})
    db.refresh(txn)
    assert (txn.method, txn.status) == ("Nagad", "Paid")


def test_admin_creates_and_deletes_members(admin, bob, rose, db):
    admin.post("/admin/users", data={"username": "newseller", "email": "ns@test.com", "password": "start123"})
    newbie = db.query(User).filter_by(username="newseller").one()
    assert not newbie.is_admin
    from tests.conftest import login_client
    login_client("newseller", "start123")                          # the account works
    admin.delete(f"/admin/users/{newbie.id}")
    assert db.query(User).filter_by(username="newseller").count() == 0

    buy(bob, rose.id)                                              # bob and alice now have an order
    bob_id = db.query(User).filter_by(username="bob").one().id
    admin.delete(f"/admin/users/{bob_id}")
    assert db.query(User).filter_by(username="bob").count() == 1   # kept: order history
    assert bob.delete(f"/admin/users/{bob_id}").status_code == 403  # members cannot use admin routes
