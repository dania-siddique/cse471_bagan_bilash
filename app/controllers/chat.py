"""Live chat between users and the admins, over WebSockets (Dania).

Fixes from the old version: users were random ids made up in the browser
("user_ab12cd") and anyone could open /admin and reply. Now the server reads
who you are from your login cookie, and only admins get the inbox.

CRUD (v3.0):
  create  POST /api/chat/messages  (or send over the WebSocket /ws/chat)
  read    GET /chat (member), GET /admin/chat (admin inbox)
  update  PUT /api/chat/messages/{id}     edit your own message
  delete  DELETE /api/chat/messages/{id}  your own message, or any message as admin
Every change is pushed live to the member's tabs and to all admin tabs.
"""
import json

from fastapi import APIRouter, Body, Depends, HTTPException, Request, WebSocket, WebSocketDisconnect
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.database import SessionLocal, get_db, now
from app.models import ChatMessage, User
from app.security import admin_required, login_required
from app.services.chat_manager import manager
from app.templating import redirect, render

router = APIRouter(tags=["Chat"])
MAX_LEN = 1000


def to_payload(msg: ChatMessage, sender_name: str) -> dict:
    return {
        "type": "message",
        "id": msg.id,
        "conversation": msg.user_id,
        "from_admin": msg.from_admin,
        "sender": sender_name,
        "text": msg.content,
        "time": msg.created_at.strftime("%I:%M %p"),
        "edited": msg.edited_at is not None,
    }


def save_message(db: Session, sender: User, text: str, to: int | None) -> dict | None:
    """Store one message and return what to broadcast (None = nothing to send).

    A member always writes in their own conversation; an admin must say which
    member they are answering (`to`).
    """
    text = str(text or "").strip()[:MAX_LEN]
    if not text:
        return None
    conversation = to if sender.is_admin else sender.id
    if conversation is None or db.get(User, conversation) is None:
        return None
    msg = ChatMessage(user_id=conversation, from_admin=sender.is_admin, content=text)
    db.add(msg)
    db.commit()
    return to_payload(msg, "Admin" if sender.is_admin else sender.username)


def _own_message(db: Session, message_id: int, user: User, for_delete: bool = False) -> ChatMessage:
    """Members may change their own messages; admins may change admin replies,
    and (for delete only) remove any message, as moderators."""
    msg = db.get(ChatMessage, message_id)
    if msg is None:
        raise HTTPException(404, "Message not found.")
    mine = (msg.from_admin and user.is_admin) or (not msg.from_admin and msg.user_id == user.id)
    if not mine and not (for_delete and user.is_admin):
        raise HTTPException(403, "You can only change your own messages.")
    return msg


@router.get("/chat")
def user_chat(request: Request, user: User = Depends(login_required), db: Session = Depends(get_db)):
    if user.is_admin:
        return redirect("/admin/chat")
    messages = db.query(ChatMessage).filter_by(user_id=user.id).order_by(ChatMessage.id).all()
    return render(request, "chat/user.html", {"messages": messages})


@router.get("/admin/chat")
def admin_inbox(
    request: Request,
    user: int | None = None,
    admin: User = Depends(admin_required),
    db: Session = Depends(get_db),
):
    # One row per conversation, newest activity first.
    rows = (
        db.query(ChatMessage.user_id, func.max(ChatMessage.created_at).label("last"))
        .group_by(ChatMessage.user_id)
        .order_by(func.max(ChatMessage.created_at).desc())
        .all()
    )
    conversations = [(db.get(User, r.user_id), r.last) for r in rows]
    selected = db.get(User, user) if user else (conversations[0][0] if conversations else None)
    messages = []
    if selected:
        messages = db.query(ChatMessage).filter_by(user_id=selected.id).order_by(ChatMessage.id).all()
    context = {"conversations": conversations, "selected": selected, "messages": messages}
    return render(request, "chat/admin.html", context)


@router.post("/api/chat/messages", status_code=201)
async def create_message(data: dict = Body(...), user: User = Depends(login_required),
                         db: Session = Depends(get_db)):
    """The same as sending over the WebSocket, for clients without one."""
    try:
        to = int(data["to"]) if data.get("to") is not None else None
    except (TypeError, ValueError):
        raise HTTPException(400, "'to' must be a user id.")
    payload = save_message(db, user, data.get("text", ""), to)
    if payload is None:
        raise HTTPException(400, "Write a message (admins must also say who it is for).")
    await manager.deliver(payload["conversation"], payload)
    return payload


@router.put("/api/chat/messages/{message_id}")
async def edit_message(message_id: int, data: dict = Body(...), user: User = Depends(login_required),
                       db: Session = Depends(get_db)):
    msg = _own_message(db, message_id, user)
    text = str(data.get("text", "")).strip()[:MAX_LEN]
    if not text:
        raise HTTPException(400, "A message cannot be empty. Delete it instead.")
    msg.content, msg.edited_at = text, now()
    db.commit()
    payload = {"type": "edited", "id": msg.id, "conversation": msg.user_id, "text": msg.content}
    await manager.deliver(msg.user_id, payload)
    return payload


@router.delete("/api/chat/messages/{message_id}")
async def delete_message(message_id: int, user: User = Depends(login_required), db: Session = Depends(get_db)):
    msg = _own_message(db, message_id, user, for_delete=True)
    payload = {"type": "deleted", "id": msg.id, "conversation": msg.user_id}
    db.delete(msg)
    db.commit()
    await manager.deliver(payload["conversation"], payload)
    return payload


@router.websocket("/ws/chat")
async def chat_socket(ws: WebSocket):
    user_id = ws.session.get("user_id")
    with SessionLocal() as db:
        user = db.get(User, user_id) if user_id else None
        if user is None:
            await ws.close(code=1008)  # 1008 = policy violation (not logged in)
            return
        me = {"id": user.id, "name": user.username, "is_admin": user.is_admin}

    await ws.accept()
    manager.connect(ws, me["id"], me["is_admin"])
    try:
        while True:
            try:
                data = json.loads(await ws.receive_text())
            except ValueError:
                continue
            if not isinstance(data, dict):
                continue
            try:
                to = int(data["to"]) if data.get("to") is not None else None
            except (TypeError, ValueError):
                continue
            with SessionLocal() as db:
                sender = db.get(User, me["id"])
                payload = save_message(db, sender, data.get("text", ""), to) if sender else None
            if payload:
                await manager.deliver(payload["conversation"], payload)
    except WebSocketDisconnect:
        pass
    finally:
        manager.disconnect(ws, me["id"], me["is_admin"])
