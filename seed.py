"""Fill an empty database with demo data:  python seed.py

Accounts it creates (password for all: password123, admin's is admin123):
  admin (admin) · dania · mahidur · akash · mrittika
"""
from datetime import date, timedelta

from app.database import SessionLocal, init_db, now
from app.models import (Challenge, ChallengeParticipant, ChatMessage, Donation, PlantListing,
                        Post, Reminder, SwapInterest, SwapRequest, User)
from app.security import hash_password


def seed() -> bool:
    init_db()
    with SessionLocal() as db:
        if db.query(User).count():
            print("Database already has data, nothing seeded.")
            return False

        def user(username, full_name, bio, admin=False, password="password123"):
            u = User(username=username, email=f"{username}@baganbilash.test", full_name=full_name,
                     bio=bio, is_admin=admin, password_hash=hash_password(password))
            db.add(u)
            return u

        admin = user("admin", "Bagan Bilash Admin", "Here to help with your plants.", admin=True, password="admin123")
        dania = user("dania", "Dania Siddique", "Balcony gardener. Tulsi, mint and too many money plants.")
        mahidur = user("mahidur", "Mahidur Rahman", "Selling roses and sunflowers from my rooftop.")
        akash = user("akash", "Iftekher Akash", "Vegetable grower. Tomatoes every winter.")
        mrittika = user("mrittika", "Mrittika Devi Mati", "Swapping cuttings is my favourite thing.")
        db.flush()

        # Mahidur's original seed plants, plus a few more
        for seller, name, price, stock, desc in [
            (mahidur, "Rose", 214, 8, "Red hybrid tea rose in a 10-inch pot."),
            (mahidur, "Sunflower", 163, 12, "Dwarf sunflower, flowers in 6 weeks."),
            (mahidur, "Tulip", 210, 5, "Pre-chilled bulbs, pack of 3."),
            (akash, "Tomato seedlings", 60, 30, "Winter variety, tray of 4."),
            (dania, "Money Plant", 150, 6, "Healthy cutting in a glass bottle."),
            (mrittika, "Snake Plant", 320, 3, "Medium pot, very easy to keep."),
        ]:
            db.add(PlantListing(seller_id=seller.id, name=name, price=price, stock=stock, description=desc))

        db.add(Post(author_id=akash.id, title="First tomato harvest of the season!",
                    body="Started from seed in October. Tip: water at the base, never the leaves."))
        db.add(Post(author_id=dania.id, title="Mint grows like crazy in a pot",
                    body="Keep it in its own pot or it takes over everything."))
        challenge = Challenge(title="30-day rooftop herb challenge",
                              description="Grow one herb from seed or cutting and post your progress.",
                              created_by_id=admin.id)
        db.add(challenge)
        db.flush()
        db.add(ChallengeParticipant(challenge_id=challenge.id, user_id=dania.id))
        db.add(ChallengeParticipant(challenge_id=challenge.id, user_id=akash.id))

        db.add(Donation(donor_id=mrittika.id, plant_type="Aloe vera pups", quantity=4,
                        location="Mohakhali, Dhaka", note="Pick up any evening."))
        swap = SwapRequest(owner_id=mrittika.id, plant_name="Pothos cuttings", wants="Any flowering plant")
        db.add(swap)
        db.flush()
        db.add(SwapInterest(swap_id=swap.id, user_id=dania.id, message="I can give a hibiscus cutting!"))

        today = date.today()
        db.add(Reminder(user_id=dania.id, plant_name="Tulsi", every_days=1, last_watered=today - timedelta(days=2)))
        db.add(Reminder(user_id=dania.id, plant_name="Money Plant", every_days=7, last_watered=today - timedelta(days=7)))
        db.add(Reminder(user_id=dania.id, plant_name="Snake Plant", every_days=14, last_watered=today - timedelta(days=3)))

        db.add(ChatMessage(user_id=dania.id, from_admin=False, content="Hi! My tulsi leaves are turning yellow. Help?",
                           created_at=now() - timedelta(minutes=5)))
        db.add(ChatMessage(user_id=dania.id, from_admin=True, content="Probably too much water. Let the top soil dry first.",
                           created_at=now() - timedelta(minutes=4)))
        db.commit()
        print("Seeded demo data. Log in as dania / password123 or admin / admin123.")
        return True


if __name__ == "__main__":
    seed()
