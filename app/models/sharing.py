"""Plant donation and plant swap (Mrittika)."""
from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship

from app.database import Base, now


class Donation(Base):
    __tablename__ = "donations"

    id = Column(Integer, primary_key=True)
    donor_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    plant_type = Column(String(100), nullable=False)
    quantity = Column(Integer, nullable=False)
    location = Column(String(150), nullable=False)
    note = Column(Text, default="")
    claimed_by_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime, default=now)

    donor = relationship("User", foreign_keys=[donor_id])
    claimed_by = relationship("User", foreign_keys=[claimed_by_id])


class SwapRequest(Base):
    __tablename__ = "swap_requests"

    id = Column(Integer, primary_key=True)
    owner_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    plant_name = Column(String(100), nullable=False)
    wants = Column(String(150), nullable=False)   # what the owner wants in return
    picture = Column(String(255), nullable=True)
    is_open = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, default=now)

    owner = relationship("User")
    interests = relationship("SwapInterest", back_populates="swap", cascade="all, delete-orphan")

    @property
    def picture_url(self) -> str:
        return f"/static/{self.picture}" if self.picture else "/static/img/plant.svg"


class SwapInterest(Base):
    __tablename__ = "swap_interests"

    id = Column(Integer, primary_key=True)
    swap_id = Column(Integer, ForeignKey("swap_requests.id"), nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    message = Column(Text, nullable=False)
    created_at = Column(DateTime, default=now)

    swap = relationship("SwapRequest", back_populates="interests")
    user = relationship("User")
