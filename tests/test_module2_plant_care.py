"""Module 2: planting guide, watering reminders, donations, swaps."""
import io
from datetime import date, timedelta

from app.models import Donation, Reminder, SwapInterest
from app.services.plant_guide import find_plant

# ---------- Planting guide (Dania) ----------

def test_find_plant_by_name_alias_and_phrase():
    assert find_plant("Rose")[0]["name"] == "Rose"
    assert find_plant("golap")[0]["name"] == "Rose"            # Bangla name
    assert find_plant("my money plant")[0]["name"] == "Money Plant"


def test_find_plant_suggests_close_spellings():
    plant, suggestions = find_plant("tomatoe")
    assert plant is not None or "Tomato" in suggestions
    plant, suggestions = find_plant("sunflwer")
    assert plant is None and suggestions == ["Sunflower"]
    assert find_plant("xyzxyz") == (None, [])


def test_guide_page(client):
    assert "Full sun" in client.get("/guide?plant=rose").text
    assert "Did you mean" in client.get("/guide?plant=sunflwer").text


# ---------- Reminders (Dania) ----------

def test_reminder_due_dates(alice, db):
    old = (date.today() - timedelta(days=5)).isoformat()
    alice.post("/reminders", data={"plant_name": "Tulsi", "every_days": 2, "last_watered": old})
    r = db.query(Reminder).one()
    assert r.days_left == -3
    assert "Overdue 3d" in alice.get("/reminders").text
    alice.post(f"/reminders/{r.id}/watered")
    db.refresh(r)
    assert r.last_watered == date.today() and r.days_left == 2


def test_reminders_are_private(alice, bob, db):
    alice.post("/reminders", data={"plant_name": "Mint", "every_days": 3})
    rid = db.query(Reminder).one().id
    assert "Mint" not in bob.get("/reminders").text
    assert bob.post(f"/reminders/{rid}/delete").status_code == 404
    alice.post(f"/reminders/{rid}/delete")
    assert db.query(Reminder).count() == 0


def test_reminder_rejects_bad_gap(alice, db):
    alice.post("/reminders", data={"plant_name": "Cactus", "every_days": 99})
    assert db.query(Reminder).count() == 0


# ---------- Donations (Mrittika) ----------

def test_donation_and_claim(alice, bob, db):
    alice.post("/donations", data={"plant_type": "Aloe pups", "quantity": 3, "location": "Banani"})
    d = db.query(Donation).one()
    alice.post(f"/donations/{d.id}/claim")             # cannot claim your own
    db.refresh(d)
    assert d.claimed_by_id is None
    bob.post(f"/donations/{d.id}/claim")
    db.refresh(d)
    assert d.claimed_by.username == "bob"
    assert "Claimed by bob" in alice.get("/donations").text


# ---------- Swaps (Mrittika) ----------

def test_swap_offer_interest_and_close(alice, bob, db):
    alice.post("/swaps", data={"plant_name": "Pothos", "wants": "A rose"},
               files={"picture": ("p.jpg", io.BytesIO(b"jpgdata"), "image/jpeg")})
    alice.post("/swaps/1/interest", data={"message": "me!"})          # own swap: ignored
    bob.post("/swaps/1/interest", data={"message": "I have a rose cutting"})
    assert db.query(SwapInterest).count() == 1
    assert "I have a rose cutting" in alice.get("/swaps").text        # owner sees the message
    assert bob.post("/swaps/1/close").status_code == 403
    alice.post("/swaps/1/close")
    assert "Pothos" not in bob.get("/swaps").text.split("Open offers")[1]


def test_swap_upload_cannot_escape_folder(alice):
    r = alice.post("/swaps", data={"plant_name": "X", "wants": "Y"},
                   files={"picture": ("../../app/main.py", io.BytesIO(b"hack"), "text/plain")})
    assert "JPG, PNG" in r.text
