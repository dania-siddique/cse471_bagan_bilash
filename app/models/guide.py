"""Planting guide entries (Module 2, Dania).

Version 2.0 kept the guide in a Python list, so adding a plant meant editing
code. Now every guide is a row in this table and admins manage them from
/guide/manage. The 12 starter guides are inserted on first start-up
(see services/plant_guide.ensure_default_guides).
"""
from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, Text

from app.database import Base, now


class PlantGuide(Base):
    __tablename__ = "plant_guides"

    id = Column(Integer, primary_key=True)
    name = Column(String(100), unique=True, nullable=False, index=True)
    aliases = Column(String(255), default="")      # comma-separated, e.g. "golap, gulab"
    kind = Column(String(100), default="")         # "Flowering shrub", "Herb", ...
    season = Column(String(255), default="")
    sunlight = Column(String(255), nullable=False)
    water = Column(String(255), nullable=False)
    soil = Column(String(255), default="")
    spacing = Column(String(255), default="")
    tips = Column(Text, default="")                # one tip per line
    source_url = Column(String(255), nullable=True)  # e.g. the Wikipedia article it was based on
    updated_by_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    updated_at = Column(DateTime, default=now, onupdate=now)

    @property
    def alias_list(self) -> list[str]:
        return [a.strip() for a in (self.aliases or "").split(",") if a.strip()]

    @property
    def tip_list(self) -> list[str]:
        return [t.strip() for t in (self.tips or "").splitlines() if t.strip()]
