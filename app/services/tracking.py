"""Simulated courier for delivery tracking (Mrittika).

The old version kept ONE global location that moved randomly for everybody.
Now every order has its own route from the Bagan Bilash hub to the buyer, and
the position is worked out from how long ago the order was placed, so it is
the same for everyone who looks and needs no background job.
"""
import random
from datetime import datetime

from app.config import DELIVERY_MINUTES

HUB = (23.7806, 90.4070)  # Bagan Bilash nursery hub (Dhaka)


def random_destination(seed: int) -> tuple[float, float]:
    """A point somewhere in Dhaka, roughly 2-7 km from the hub."""
    rng = random.Random(seed)
    return (HUB[0] + rng.uniform(-0.06, 0.06), HUB[1] + rng.uniform(-0.05, 0.05))


def progress(created_at: datetime, now: datetime) -> float:
    """0.0 = just ordered, 1.0 = delivered."""
    elapsed_min = (now - created_at).total_seconds() / 60
    return max(0.0, min(1.0, elapsed_min / DELIVERY_MINUTES))


def status_for(p: float) -> str:
    if p >= 1.0:
        return "Delivered"
    if p >= 0.15:
        return "On the way"
    return "Processing"


def position(dest: tuple[float, float], p: float) -> tuple[float, float]:
    """Straight-line interpolation between hub and destination."""
    # Stay at the hub while the order is being packed (first 15%).
    travel = 0.0 if p < 0.15 else (p - 0.15) / 0.85
    return (HUB[0] + (dest[0] - HUB[0]) * travel, HUB[1] + (dest[1] - HUB[1]) * travel)
