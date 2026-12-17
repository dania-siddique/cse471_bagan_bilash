"""Keeps track of open chat WebSockets (Dania).

Users and admins can each have several tabs open, so we keep a list per user
and one list for all admins.
"""
from collections import defaultdict

from fastapi import WebSocket


class ChatManager:
    def __init__(self) -> None:
        self.user_sockets: dict[int, list[WebSocket]] = defaultdict(list)
        self.admin_sockets: list[WebSocket] = []

    def connect(self, ws: WebSocket, user_id: int, is_admin: bool) -> None:
        (self.admin_sockets if is_admin else self.user_sockets[user_id]).append(ws)

    def disconnect(self, ws: WebSocket, user_id: int, is_admin: bool) -> None:
        sockets = self.admin_sockets if is_admin else self.user_sockets[user_id]
        if ws in sockets:
            sockets.remove(ws)

    async def deliver(self, conversation_user_id: int, payload: dict) -> None:
        """Send to that user's tabs and to every admin tab."""
        for ws in list(self.user_sockets[conversation_user_id]) + list(self.admin_sockets):
            try:
                await ws.send_json(payload)
            except Exception:
                pass  # a closed tab; its own handler will clean it up


manager = ChatManager()
