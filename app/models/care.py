"""Plant care and support: watering reminders and admin chat (Dania)."""
from datetime import date, timedelta

from sqlalchemy import Boolean, Column, Date, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship

from app.database import Base, now


class Reminder(Base):
    """'Water <plant> every <n> days.' Was a shared JSON file; now per user."""

    __tablename__ = "reminders"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    plant_name = Column(String(100), nullable=False)
    every_days = Column(Integer, nullable=False)
    last_watered = Column(Date, nullable=False, default=date.today)
    created_at = Column(DateTime, default=now)

    @property
    def next_due(self) -> date:
        return self.last_watered + timedelta(days=self.every_days)

    @property
    def days_left(self) -> int:
        return (self.next_due - date.today()).days


class ChatMessage(Base):
    """One message in the conversation between a user and the admins.

    `user_id` names the conversation (the non-admin user), whoever sent it.
    """

    __tablename__ = "chat_messages"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    from_admin = Column(Boolean, default=False, nullable=False)
    content = Column(Text, nullable=False)
    created_at = Column(DateTime, default=now)
    edited_at = Column(DateTime, nullable=True)   # v3.0: set when the sender edits it

    user = relationship("User")
