"""Live chat between users and the admins, over WebSockets (Dania).

Fixes from the old version: users were random ids made up in the browser
("user_ab12cd") and anyone could open /admin and reply. Now the server reads
who you are from your login cookie, and only admins get the inbox.
"""
import json

from fastapi import APIRouter, Depends, HTTPException, Request, WebSocket, WebSocketDisconnect
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.database import SessionLocal, get_db
from app.models import ChatMessage, User
from app.security import admin_required, login_required
from app.services.chat_manager import manager
from app.templating import redirect, render

router = APIRouter(tags=["Chat"])


def to_payload(msg: ChatMessage, sender_name: str) -> dict:
    return {
        "conversation": msg.user_id,
        "from_admin": msg.from_admin,
        "sender": sender_name,
        "text": msg.content,
        "time": msg.created_at.strftime("%I:%M %p"),
    }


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
            text = str(data.get("text", "")).strip()[:1000]
            if not text:
                continue
            if me["is_admin"]:
                try:
                    conversation = int(data.get("to"))
                except (TypeError, ValueError):
                    continue
            else:
                conversation = me["id"]

            with SessionLocal() as db:
                if db.get(User, conversation) is None:
                    continue
                msg = ChatMessage(user_id=conversation, from_admin=me["is_admin"], content=text)
                db.add(msg)
                db.commit()
                payload = to_payload(msg, "Admin" if me["is_admin"] else me["name"])
            await manager.deliver(conversation, payload)
    except WebSocketDisconnect:
        pass
    finally:
        manager.disconnect(ws, me["id"], me["is_admin"])
