"""Marketplace: listings (Mahidur), orders + transactions (Akash),
delivery fields on Order (Mrittika)."""
from sqlalchemy import Column, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship

from app.database import Base, now


class PlantListing(Base):
    __tablename__ = "plant_listings"

    id = Column(Integer, primary_key=True)
    seller_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    name = Column(String(100), nullable=False, index=True)
    description = Column(Text, default="")
    price = Column(Float, nullable=False)
    stock = Column(Integer, nullable=False, default=1)
    image = Column(String(255), nullable=True)
    created_at = Column(DateTime, default=now)

    seller = relationship("User")

    @property
    def image_url(self) -> str:
        return f"/static/{self.image}" if self.image else "/static/img/plant.svg"


class Order(Base):
    __tablename__ = "orders"

    id = Column(Integer, primary_key=True)
    buyer_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    listing_id = Column(Integer, ForeignKey("plant_listings.id"), nullable=False)
    quantity = Column(Integer, nullable=False)
    unit_price = Column(Float, nullable=False)   # price at the time of buying
    total = Column(Float, nullable=False)
    address = Column(Text, nullable=False)
    phone = Column(String(20), nullable=False)
    # Processing -> On the way -> Delivered
    status = Column(String(20), nullable=False, default="Processing")
    dest_lat = Column(Float, nullable=False)
    dest_lng = Column(Float, nullable=False)
    created_at = Column(DateTime, default=now)
    delivered_at = Column(DateTime, nullable=True)

    buyer = relationship("User")
    listing = relationship("PlantListing")
    transaction = relationship("Transaction", back_populates="order", uselist=False)


class Transaction(Base):
    __tablename__ = "transactions"

    id = Column(Integer, primary_key=True)
    order_id = Column(Integer, ForeignKey("orders.id"), nullable=False, unique=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    amount = Column(Float, nullable=False)
    method = Column(String(30), nullable=False)      # bKash / Nagad / Card / Cash on Delivery
    status = Column(String(20), nullable=False)      # Paid / Pending
    reference = Column(String(30), nullable=False)   # e.g. BB-20261218-0007
    created_at = Column(DateTime, default=now)

    order = relationship("Order", back_populates="transaction")
    user = relationship("User")
