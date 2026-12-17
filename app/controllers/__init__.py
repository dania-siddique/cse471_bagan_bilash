"""Routers (the C in MVC). Each module handles the URLs of one feature area."""
from app.controllers import (admin, auth, chat, community, guide, home, marketplace, orders,
                             profile, reminders, sharing)

ALL_ROUTERS = [
    home.router,
    auth.router, profile.router, chat.router, community.router,   # Module 1
    guide.router, reminders.router, sharing.router,                # Module 2
    marketplace.router, orders.router,                             # Module 3
    admin.router,
]
