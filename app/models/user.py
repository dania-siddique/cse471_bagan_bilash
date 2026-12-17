"""User accounts (Module 1, Dania; account editing merged in from Mahidur)."""
from sqlalchemy import Boolean, Column, DateTime, Integer, String, Text

from app.database import Base, now


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True)
    username = Column(String(50), unique=True, nullable=False, index=True)
    email = Column(String(120), unique=True, nullable=False)
    full_name = Column(String(100), default="")
    bio = Column(Text, default="")
    password_hash = Column(String(200), nullable=False)
    # Path inside /static, e.g. "uploads/3f2a....jpg". None = default avatar.
    profile_picture = Column(String(255), nullable=True)
    is_admin = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime, default=now)

    @property
    def avatar_url(self) -> str:
        return f"/static/{self.profile_picture}" if self.profile_picture else "/static/img/avatar.svg"

    @property
    def display_name(self) -> str:
        return self.full_name or self.username
