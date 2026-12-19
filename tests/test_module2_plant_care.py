"""Module 2: planting guide, watering reminders, donations, swaps."""
import io
from datetime import date, timedelta

import urllib.error

from app import config
from app.models import Donation, PlantGuide, Reminder, SwapInterest
from app.services import wiki
from app.services.plant_guide import DEFAULT_GUIDES, find_plant

# ---------- Planting guide (Dania) ----------

def test_starter_guides_are_in_the_database(db):
    assert db.query(PlantGuide).count() == len(DEFAULT_GUIDES) == 12


def test_find_plant_by_name_alias_and_phrase(db):
    assert find_plant(db, "Rose")[0].name == "Rose"
    assert find_plant(db, "golap")[0].name == "Rose"              # Bangla name
    assert find_plant(db, "my money plant")[0].name == "Money Plant"
    assert find_plant(db, "peppermint")[0] is None                # alias "pepper" must not match inside a word


def test_find_plant_suggests_close_spellings(db):
    plant, suggestions = find_plant(db, "sunflwer")
    assert plant is None and suggestions == ["Sunflower"]
    assert find_plant(db, "xyzxyz") == (None, [])


def test_guide_page(client):
    assert "Full sun" in client.get("/guide?plant=rose").text
    assert "Did you mean" in client.get("/guide?plant=sunflwer").text


def test_guide_shows_matching_shop_listings(alice, client):
    alice.post("/sell", data={"name": "Red Rose (10 inch pot)", "price": 250, "stock": 2})
    page = client.get("/guide?plant=golap").text
    assert "Buy Rose in the shop" in page and "Red Rose (10 inch pot)" in page
    assert "How to grow" in client.get("/shop").text               # and the shop links back


def test_admin_adds_edits_and_deletes_a_guide(admin, client, db):
    form = {"name": "Bougainvillea", "aliases": "baganbilas, paper flower", "kind": "Flowering vine",
            "sunlight": "Full sun", "water": "Let soil dry between waterings",
            "tips": "Prune after flowering\n\nFlowers more when slightly root-bound"}
    r = admin.post("/guide", data=form, follow_redirects=False)
    assert r.status_code == 303
    guide = db.query(PlantGuide).filter_by(name="Bougainvillea").one()
    assert guide.tip_list == ["Prune after flowering", "Flowers more when slightly root-bound"]  # blank line dropped
    assert "Let soil dry" in client.get("/guide?plant=paper flower").text   # searchable by alias at once

    admin.put(f"/guide/{guide.id}", data={**form, "water": "Twice a week in summer"})
    db.refresh(guide)
    assert guide.water == "Twice a week in summer"
    assert "Bougainvillea" in admin.get("/guide/manage").text

    admin.delete(f"/guide/{guide.id}")
    assert db.query(PlantGuide).filter_by(name="Bougainvillea").count() == 0


def test_guide_rejects_duplicates_and_missing_fields(admin, db):
    r = admin.post("/guide", data={"name": "rose", "sunlight": "x", "water": "y"})
    assert r.status_code == 400 and "already used by the Rose guide" in r.text
    r = admin.post("/guide", data={"name": "Lily", "aliases": "golap", "sunlight": "", "water": ""})
    assert "already used by the Rose guide" in r.text and "Sunlight and water are required" in r.text
    assert db.query(PlantGuide).count() == 12


def test_guide_management_is_admin_only(alice):
    assert alice.get("/guide/manage").status_code == 403
    assert alice.post("/guide", data={"name": "X", "sunlight": "a", "water": "b"}).status_code == 403
    assert alice.put("/guide/1", data={"name": "X", "sunlight": "a", "water": "b"}).status_code == 403
    assert alice.delete("/guide/1").status_code == 403


FAKE_PAGES = [  # what Wikipedia's API returns, trimmed: index = search rank
    {"index": 1, "title": "Mint (candy)", "description": "Food item", "extract": "A breath mint..."},
    {"index": 2, "title": "Peppermint", "description": "Hybrid species of flowering plant",
     "extract": "Peppermint is a hybrid mint.", "thumbnail": {"source": "https://upload.example/pm.jpg"}},
]


def test_wikipedia_lookup_skips_non_plants_and_caches(monkeypatch):
    calls = []
    monkeypatch.setattr(config, "GUIDE_WEB_LOOKUP", True)
    monkeypatch.setattr(wiki, "_fetch", lambda q: calls.append(q) or FAKE_PAGES)
    result, error = wiki.lookup_plant("Mint")
    assert error is None and result["title"] == "Peppermint"      # the candy was skipped
    assert result["url"] == "https://en.wikipedia.org/wiki/Peppermint"
    wiki.lookup_plant("mint")
    assert calls == ["mint"]                                       # second lookup came from the cache


def test_unknown_plant_shows_wikipedia_and_admin_shortcut(monkeypatch, admin, client):
    monkeypatch.setattr(config, "GUIDE_WEB_LOOKUP", True)
    monkeypatch.setattr(wiki, "_fetch", lambda q: FAKE_PAGES)
    page = client.get("/guide?plant=spearmint tea").text
    assert "From Wikipedia" in page and "Peppermint is a hybrid mint." in page
    assert "Create a guide" not in page                            # only admins get the button
    assert "/guide/new?name=Peppermint" in admin.get("/guide?plant=spearmint tea").text


def test_wikipedia_errors_are_friendly(monkeypatch, client):
    monkeypatch.setattr(config, "GUIDE_WEB_LOOKUP", True)

    def busy(q):
        raise urllib.error.HTTPError("url", 429, "Too Many Requests", {}, None)
    monkeypatch.setattr(wiki, "_fetch", busy)
    assert "Wikipedia is busy" in client.get("/guide?plant=bougainvillea").text

    def offline(q):
        raise urllib.error.URLError("no network")
    monkeypatch.setattr(wiki, "_fetch", offline)
    assert "Are you online?" in client.get("/guide?plant=jasmine").text


# ---------- Reminders (Dania) ----------

def test_reminder_due_dates(alice, db):
    old = (date.today() - timedelta(days=5)).isoformat()
    alice.post("/reminders", data={"plant_name": "Tulsi", "every_days": 2, "last_watered": old})
    r = db.query(Reminder).one()
    assert r.days_left == -3
    assert "Overdue 3d" in alice.get("/reminders").text
    alice.put(f"/reminders/{r.id}/watered")
    db.refresh(r)
    assert r.last_watered == date.today() and r.days_left == 2


def test_reminders_are_private(alice, bob, db):
    alice.post("/reminders", data={"plant_name": "Mint", "every_days": 3})
    rid = db.query(Reminder).one().id
    assert "Mint" not in bob.get("/reminders").text
    assert bob.delete(f"/reminders/{rid}").status_code == 404
    alice.delete(f"/reminders/{rid}")
    assert db.query(Reminder).count() == 0


def test_reminder_rejects_bad_gap(alice, db):
    alice.post("/reminders", data={"plant_name": "Cactus", "every_days": 99})
    assert db.query(Reminder).count() == 0


# ---------- Donations (Mrittika) ----------

def test_donation_and_claim(alice, bob, db):
    alice.post("/donations", data={"plant_type": "Aloe pups", "quantity": 3, "location": "Banani"})
    d = db.query(Donation).one()
    alice.put(f"/donations/{d.id}/claim")             # cannot claim your own
    db.refresh(d)
    assert d.claimed_by_id is None
    bob.put(f"/donations/{d.id}/claim")
    db.refresh(d)
    assert d.claimed_by.username == "bob"
    assert "Claimed by bob" in alice.get("/donations").text


# ---------- Swaps (Mrittika) ----------

def test_swap_offer_interest_and_close(alice, bob, db):
    alice.post("/swaps", data={"plant_name": "Pothos", "wants": "A rose"},
               files={"picture": ("p.jpg", io.BytesIO(b"jpgdata"), "image/jpeg")})
    alice.post("/swaps/1/interests", data={"message": "me!"})          # own swap: ignored
    bob.post("/swaps/1/interests", data={"message": "I have a rose cutting"})
    assert db.query(SwapInterest).count() == 1
    assert "I have a rose cutting" in alice.get("/swaps").text        # owner sees the message
    assert bob.put("/swaps/1/close").status_code == 403
    alice.put("/swaps/1/close")
    assert "Pothos" not in bob.get("/swaps").text.split("Open offers")[1]


def test_swap_upload_cannot_escape_folder(alice):
    r = alice.post("/swaps", data={"plant_name": "X", "wants": "Y"},
                   files={"picture": ("../../app/main.py", io.BytesIO(b"hack"), "text/plain")})
    assert "JPG, PNG" in r.text


# ---------- CRUD additions (v3.0) ----------

def test_reminder_can_be_edited(alice, bob, db):
    alice.post("/reminders", data={"plant_name": "Tulsi", "every_days": 2})
    rid = db.query(Reminder).one().id
    assert bob.put(f"/reminders/{rid}", data={"plant_name": "X", "every_days": 1}).status_code == 404
    alice.put(f"/reminders/{rid}", data={"plant_name": "Holy basil", "every_days": 99})   # bad gap: ignored
    alice.put(f"/reminders/{rid}", data={"plant_name": "Holy basil", "every_days": 4})
    db.expire_all()
    r = db.get(Reminder, rid)
    assert (r.plant_name, r.every_days) == ("Holy basil", 4)


def test_donation_edit_and_delete_rules(alice, bob, admin, db):
    alice.post("/donations", data={"plant_type": "Aloe pups", "quantity": 3, "location": "Banani"})
    d = db.query(Donation).one()
    form = {"plant_type": "Aloe pups", "quantity": 5, "location": "Gulshan", "note": "Evenings"}
    assert bob.put(f"/donations/{d.id}", data=form).status_code == 403
    alice.put(f"/donations/{d.id}", data=form)
    db.refresh(d)
    assert (d.quantity, d.location) == (5, "Gulshan")
    bob.put(f"/donations/{d.id}/claim")
    alice.put(f"/donations/{d.id}", data={**form, "quantity": 1})   # claimed: can no longer change
    db.refresh(d)
    assert d.quantity == 5
    assert bob.delete(f"/donations/{d.id}").status_code == 403
    admin.delete(f"/donations/{d.id}")                              # admins can remove any
    assert db.query(Donation).count() == 0


def test_swap_edit_and_delete(alice, bob, db):
    from app.models import SwapRequest
    alice.post("/swaps", data={"plant_name": "Pothos", "wants": "A rose"})
    bob.post("/swaps/1/interests", data={"message": "I have one"})
    assert bob.put("/swaps/1", data={"plant_name": "X", "wants": "Y"}).status_code == 403
    alice.put("/swaps/1", data={"plant_name": "Golden pothos", "wants": "A red rose"},
              files={"picture": ("p.png", io.BytesIO(b"png"), "image/png")})
    db.expire_all()
    swap = db.get(SwapRequest, 1)
    assert swap.plant_name == "Golden pothos" and swap.picture.startswith("uploads/")
    assert bob.delete("/swaps/1").status_code == 403
    alice.delete("/swaps/1")
    assert db.query(SwapRequest).count() == 0 and db.query(SwapInterest).count() == 0   # interests too
