"""Module 1: registration, login, profiles, chat, community."""
import io

from app.models import ChatMessage, Post, User
from tests.conftest import login_client, make_user

# ---------- Accounts (Dania) ----------

def test_register_logs_you_in_and_hashes_password(client, db):
    r = client.post("/register", data={"username": "newbie", "email": "N@x.com",
                                       "password": "pass1234", "confirm_password": "pass1234"},
                    follow_redirects=False)
    assert r.status_code == 303 and r.headers["location"] == "/profile/edit"
    user = db.query(User).filter_by(username="newbie").one()
    assert user.email == "n@x.com"
    assert "pass1234" not in user.password_hash          # never stored as plain text
    assert user.password_hash.startswith("pbkdf2_sha256$")
    assert client.get("/profile/edit").status_code == 200  # session cookie works


def test_register_rejects_bad_input(client):
    make_user("taken")
    r = client.post("/register", data={"username": "taken", "email": "bad",
                                       "password": "123", "confirm_password": "456"})
    assert r.status_code == 400
    for text in ["already taken", "valid email", "at least 6", "do not match"]:
        assert text in r.text


def test_login_wrong_password_and_logout(client):
    make_user("alice")
    r = client.post("/login", data={"login": "alice", "password": "nope"})
    assert r.status_code == 400 and "Wrong username" in r.text
    client.post("/login", data={"login": "alice@test.com", "password": "secret123"})  # email works too
    assert client.get("/reminders").status_code == 200
    client.post("/logout")
    r = client.get("/reminders", follow_redirects=False)
    assert r.status_code == 303 and r.headers["location"].startswith("/login")


def test_login_ignores_outside_redirect(client):
    make_user("alice")
    r = client.post("/login", data={"login": "alice", "password": "secret123", "next": "https://evil.com"},
                    follow_redirects=False)
    assert r.headers["location"] == "/"


# ---------- Profiles (Dania + Mahidur's account update) ----------

def test_edit_profile_with_picture_and_password(alice, db):
    png = io.BytesIO(b"\x89PNG fake image bytes")
    r = alice.put("/profile", data={"full_name": "Alice Green", "email": "alice@test.com", "bio": "Roses!",
                                          "current_password": "secret123", "new_password": "newpass99"},
                   files={"picture": ("me.png", png, "image/png")}, follow_redirects=False)
    assert r.status_code == 303
    user = db.query(User).filter_by(username="alice").one()
    assert user.full_name == "Alice Green" and user.profile_picture.startswith("uploads/")
    assert user.profile_picture.endswith(".png") and "me" not in user.profile_picture  # random file name
    login_client("alice", "newpass99")  # new password works


def test_edit_profile_rejects_non_image_and_wrong_password(alice):
    r = alice.put("/profile", data={"email": "alice@test.com", "current_password": "wrong",
                                          "new_password": "newpass99"},
                   files={"picture": ("evil.py", io.BytesIO(b"print(1)"), "text/plain")})
    assert r.status_code == 400
    assert "current password is wrong" in r.text and "JPG, PNG" in r.text


def test_public_profile_and_members(client):
    make_user("alice")
    assert "alice" in client.get("/members").text
    assert client.get("/profile/alice").status_code == 200
    assert client.get("/profile/ghost").status_code == 404


# ---------- Chat (Dania) ----------

def test_chat_user_to_admin_and_back(alice, admin, db):
    from fastapi.testclient import TestClient

    from app.main import app

    alice_id = db.query(User).filter_by(username="alice").one().id

    def as_user(c):  # send that client's login cookie with the WebSocket handshake
        return {"cookie": f"session={c.cookies['session']}"}

    # Both sockets must run on ONE test client (one event loop), otherwise the
    # server cannot forward a message from one connection to the other.
    with TestClient(app) as shared, \
            shared.websocket_connect("/ws/chat", headers=as_user(alice)) as user_ws, \
            shared.websocket_connect("/ws/chat", headers=as_user(admin)) as admin_ws:
        user_ws.send_json({"text": "My rose has black spots"})
        assert admin_ws.receive_json()["text"] == "My rose has black spots"   # admin sees it live
        assert user_ws.receive_json()["sender"] == "alice"                   # echoed to sender
        admin_ws.send_json({"text": "Remove the spotted leaves", "to": alice_id})
        reply = user_ws.receive_json()
        assert reply["text"] == "Remove the spotted leaves" and reply["from_admin"] is True
    saved = db.query(ChatMessage).order_by(ChatMessage.id).all()
    assert [(m.user_id, m.from_admin) for m in saved] == [(alice_id, False), (alice_id, True)]
    assert "Remove the spotted leaves" in alice.get("/chat").text      # history is shown
    assert "alice" in admin.get("/admin/chat").text                     # inbox lists the conversation


def test_chat_requires_login_and_inbox_requires_admin(client, alice):
    import pytest
    from starlette.websockets import WebSocketDisconnect
    with pytest.raises(WebSocketDisconnect):
        with client.websocket_connect("/ws/chat") as ws:
            ws.receive_text()
    assert alice.get("/admin/chat").status_code == 403


# ---------- Community (Akash) ----------

def test_posts_create_and_delete_permissions(alice, bob, db):
    alice.post("/community/posts", data={"title": "Hello", "body": "<script>alert(1)</script>"})
    page = bob.get("/community").text
    assert "&lt;script&gt;" in page and "<script>alert(1)" not in page    # escaped, so no XSS
    post_id = db.query(Post).one().id
    assert bob.delete(f"/community/posts/{post_id}").status_code == 403
    alice.delete(f"/community/posts/{post_id}")
    assert db.query(Post).count() == 0


def test_challenges_admin_creates_users_join_once(admin, alice, db):
    from app.models import ChallengeParticipant
    assert alice.post("/challenges", data={"title": "X", "description": "Y"}).status_code == 403
    admin.post("/challenges", data={"title": "Herb month", "description": "Grow a herb"})
    alice.post("/challenges/1/participants")
    alice.post("/challenges/1/participants")  # second click does nothing
    assert db.query(ChallengeParticipant).count() == 1
    assert "Joined" in alice.get("/challenges").text
    alice.delete("/challenges/1/participants")
    assert db.query(ChallengeParticipant).count() == 0


# ---------- CRUD additions (v3.0) ----------

def test_html_forms_can_send_put_and_delete(alice, db):
    """A <form> can only POST, so it adds ?_method=PUT / DELETE (app/middleware.py)."""
    alice.post("/community/posts", data={"title": "Old", "body": "text"})
    pid = db.query(Post).one().id
    alice.post(f"/community/posts/{pid}?_method=PUT", data={"title": "New", "body": "text"})
    db.expire_all()
    assert db.get(Post, pid).title == "New"
    alice.post(f"/community/posts/{pid}?_method=DELETE")
    assert db.query(Post).count() == 0
    # GET can never be turned into DELETE, so a link cannot delete anything.
    alice.post("/community/posts", data={"title": "Stays", "body": "text"})
    pid = db.query(Post).one().id
    assert alice.get(f"/community/posts/{pid}?_method=DELETE").status_code == 405
    assert db.query(Post).count() == 1


def test_delete_own_account_needs_password(alice, admin, db):
    alice.post("/community/posts", data={"title": "Bye", "body": "x"})
    alice.post("/reminders", data={"plant_name": "Mint", "every_days": 2})
    alice.request("DELETE", "/profile", data={"password": "wrong"})
    assert db.query(User).filter_by(username="alice").count() == 1      # wrong password: kept
    r = alice.request("DELETE", "/profile", data={"password": "secret123"}, follow_redirects=False)
    assert r.status_code == 303 and r.headers["location"] == "/"
    db.expire_all()
    assert db.query(User).filter_by(username="alice").count() == 0
    assert db.query(Post).count() == 0                                   # their content went too
    assert alice.get("/reminders", follow_redirects=False).status_code == 303   # logged out


def test_chat_edit_and_delete_are_live(alice, bob, admin, db):
    from fastapi.testclient import TestClient

    from app.main import app

    def as_user(c):
        return {"cookie": f"session={c.cookies['session']}"}

    with TestClient(app) as shared, \
            shared.websocket_connect("/ws/chat", headers=as_user(alice)) as user_ws, \
            shared.websocket_connect("/ws/chat", headers=as_user(admin)) as admin_ws:
        # Create over HTTP (POST) works as well as over the WebSocket.
        r = shared.post("/api/chat/messages", json={"text": "Hi, my rose wilts"}, headers=as_user(alice))
        assert r.status_code == 201
        msg_id = r.json()["id"]
        assert admin_ws.receive_json()["id"] == msg_id and user_ws.receive_json()["id"] == msg_id

        # Update: only the sender may edit; everyone sees the change at once.
        assert shared.put(f"/api/chat/messages/{msg_id}", json={"text": "x"}, headers=as_user(bob)).status_code == 403
        shared.put(f"/api/chat/messages/{msg_id}", json={"text": "Hi, my rose droops"}, headers=as_user(alice))
        edited = admin_ws.receive_json()
        assert edited == {"type": "edited", "id": msg_id, "conversation": edited["conversation"], "text": "Hi, my rose droops"}
        user_ws.receive_json()

        # Delete: admins may remove any message (moderation).
        shared.delete(f"/api/chat/messages/{msg_id}", headers=as_user(admin))
        assert user_ws.receive_json()["type"] == "deleted"
    assert db.query(ChatMessage).count() == 0
    assert alice.get("/api/chat/messages/1").status_code == 405     # no such GET; reading is /chat


def test_post_edit_is_author_only(alice, bob, admin, db):
    alice.post("/community/posts", data={"title": "Tomatoes", "body": "Grew 3"})
    pid = db.query(Post).one().id
    assert bob.put(f"/community/posts/{pid}", data={"title": "Hacked", "body": "x"}).status_code == 403
    alice.put(f"/community/posts/{pid}", data={"title": "Tomatoes", "body": "Grew 5!"})
    db.expire_all()
    assert db.get(Post, pid).body == "Grew 5!"
    admin.delete(f"/community/posts/{pid}")                       # admins may delete, not edit
    assert db.query(Post).count() == 0


def test_challenge_update_and_delete_are_admin_only(admin, alice, db):
    from app.models import Challenge
    admin.post("/challenges", data={"title": "Herb month", "description": "Grow a herb"})
    alice.post("/challenges/1/participants")
    assert alice.put("/challenges/1", data={"title": "X", "description": "Y"}).status_code == 403
    admin.put("/challenges/1", data={"title": "Herb month 2", "description": "Grow two herbs"})
    db.expire_all()
    assert db.get(Challenge, 1).title == "Herb month 2"
    assert alice.delete("/challenges/1").status_code == 403
    admin.delete("/challenges/1")
    assert db.query(Challenge).count() == 0
