"""Planting guide: starter data and search (Dania).

History:
- 2025: HTML strings in a dict + a HuggingFace *summarisation* model for unknown
  plants (it cannot answer questions, needed a secret key, and the file crashed
  on start because `@app.get` was used before `app` existed).
- v2.0: structured data in a Python list.
- v2.1 (now): guides live in the `plant_guides` table and admins edit them at
  /guide/manage. DEFAULT_GUIDES below is only the STARTER data, copied into an
  empty table once. Plants we don't have are looked up on Wikipedia
  (services/wiki.py).
"""
import re
from difflib import get_close_matches

from sqlalchemy.orm import Session

from app.models import PlantGuide

DEFAULT_GUIDES = [
    {
        "name": "Rose", "aliases": ["golap"], "kind": "Flowering shrub",
        "season": "Oct to Feb (cool, dry season)", "sunlight": "Full sun, 6+ hours",
        "water": "Deeply 2-3 times a week; keep leaves dry",
        "soil": "Rich, well-drained loam, pH 6.0-6.5", "spacing": "60-90 cm apart",
        "tips": ["Prune in early spring before new growth.",
                 "Feed every 4-6 weeks while flowering.",
                 "Mulch to keep moisture in and weeds out."],
    },
    {
        "name": "Tulip", "aliases": [], "kind": "Bulb flower",
        "season": "Plant bulbs Nov to Dec; needs a cool spell", "sunlight": "Full sun",
        "water": "Moderate in spring, less after flowering",
        "soil": "Sandy, well-drained, pH 6.0-7.0", "spacing": "10-15 cm apart, 15-20 cm deep",
        "tips": ["Chill bulbs in the fridge for 6-8 weeks before planting in a warm climate.",
                 "Let leaves die back naturally after blooming."],
    },
    {
        "name": "Sunflower", "aliases": ["surjomukhi"], "kind": "Annual flower",
        "season": "Feb to Apr", "sunlight": "Full sun, 6-8 hours",
        "water": "Regularly while young, then deep weekly watering",
        "soil": "Any well-drained soil", "spacing": "45-60 cm apart",
        "tips": ["Stake tall varieties before the head gets heavy.",
                 "Sow seeds 2-3 cm deep directly where they will grow."],
    },
    {
        "name": "Marigold", "aliases": ["gada", "genda"], "kind": "Annual flower",
        "season": "Sep to Nov (winter blooms)", "sunlight": "Full sun",
        "water": "When the top 2 cm of soil is dry",
        "soil": "Average, well-drained", "spacing": "20-30 cm apart",
        "tips": ["Pinch off dead flowers to get more blooms.",
                 "Good companion plant: keeps some pests off vegetables."],
    },
    {
        "name": "Hibiscus", "aliases": ["joba", "jaba"], "kind": "Flowering shrub",
        "season": "Feb to Jun", "sunlight": "Full sun to light shade",
        "water": "Keep soil evenly moist, more in summer",
        "soil": "Rich, slightly acidic, well-drained", "spacing": "90 cm apart",
        "tips": ["Feed with a high-potassium fertiliser for more flowers.",
                 "Watch for mealybugs under the leaves."],
    },
    {
        "name": "Tomato", "aliases": ["tometo"], "kind": "Vegetable",
        "season": "Sow Sep to Nov", "sunlight": "Full sun, 6-8 hours",
        "water": "Deep, regular watering at the base; avoid wet leaves",
        "soil": "Loamy, rich in compost, pH 6.2-6.8", "spacing": "45-60 cm apart",
        "tips": ["Use stakes or cages for support.",
                 "Uneven watering causes cracked fruit."],
    },
    {
        "name": "Chili", "aliases": ["morich", "chilli", "pepper"], "kind": "Vegetable",
        "season": "Feb to Apr or Aug to Sep", "sunlight": "Full sun",
        "water": "Moderate; let the top soil dry between waterings",
        "soil": "Well-drained loam", "spacing": "45 cm apart",
        "tips": ["Grows well in 25-30 cm pots on a rooftop.",
                 "Pick chilies often to keep the plant producing."],
    },
    {
        "name": "Money Plant", "aliases": ["pothos", "devil's ivy"], "kind": "Indoor climber",
        "season": "Any time", "sunlight": "Bright indirect light",
        "water": "When the top 2-3 cm of soil is dry",
        "soil": "Any light potting mix, or just water", "spacing": "One per pot",
        "tips": ["Grows from a cutting placed in a glass of water.",
                 "Yellow leaves usually mean too much water."],
    },
    {
        "name": "Snake Plant", "aliases": ["sansevieria"], "kind": "Indoor succulent",
        "season": "Any time", "sunlight": "Low to bright indirect light",
        "water": "Every 2-3 weeks; less in winter",
        "soil": "Cactus or sandy mix", "spacing": "One per pot",
        "tips": ["Almost impossible to under-water, easy to over-water.",
                 "Good for bedrooms: releases oxygen at night."],
    },
    {
        "name": "Aloe Vera", "aliases": ["ghritokumari", "aloe"], "kind": "Succulent",
        "season": "Any time (best Feb to Apr)", "sunlight": "Bright light, some direct sun",
        "water": "Deeply, then let the soil dry fully",
        "soil": "Sandy, fast-draining", "spacing": "One per pot",
        "tips": ["Use a pot with a drainage hole.",
                 "New pups at the base can be replanted."],
    },
    {
        "name": "Tulsi", "aliases": ["holy basil", "basil"], "kind": "Herb",
        "season": "Feb to Jun", "sunlight": "Full sun, 6+ hours",
        "water": "Keep soil lightly moist",
        "soil": "Well-drained, fertile", "spacing": "30 cm apart",
        "tips": ["Pinch the flower spikes to get more leaves.",
                 "Bring the pot indoors on very cold nights."],
    },
    {
        "name": "Mint", "aliases": ["pudina"], "kind": "Herb",
        "season": "Any time", "sunlight": "Partial shade to sun",
        "water": "Keep moist; mint likes water",
        "soil": "Rich, moist", "spacing": "Best in its own pot (it spreads)",
        "tips": ["Grows easily from a cutting.", "Harvest often to keep it bushy."],
    },
]

GENERAL_TIPS = [
    "Choose plants that suit your sunlight: count how many hours of direct sun you get.",
    "Mix compost into the soil before planting.",
    "Water deeply but less often, early in the morning.",
    "Always use pots with drainage holes.",
    "Check leaves weekly for pests and remove sick leaves quickly.",
]


def ensure_default_guides(db: Session) -> int:
    """Copy DEFAULT_GUIDES into the table if it is empty. Returns how many were added."""
    if db.query(PlantGuide).count():
        return 0
    for plant in DEFAULT_GUIDES:
        db.add(PlantGuide(
            name=plant["name"], aliases=", ".join(plant["aliases"]), kind=plant["kind"],
            season=plant["season"], sunlight=plant["sunlight"], water=plant["water"],
            soil=plant["soil"], spacing=plant["spacing"], tips="\n".join(plant["tips"]),
        ))
    db.commit()
    return len(DEFAULT_GUIDES)


def _all_names(db: Session) -> dict[str, PlantGuide]:
    """Map every lowercase name and alias to its guide (names win over aliases)."""
    guides = db.query(PlantGuide).all()
    names = {g.name.lower(): g for g in guides}
    for guide in guides:
        for alias in guide.alias_list:
            names.setdefault(alias.lower(), guide)
    return names


def find_plant(db: Session, query: str) -> tuple[PlantGuide | None, list[str]]:
    """Return (guide or None, suggestions).

    1. exact name or alias, 2. the query contains a name ("rose bush"),
    3. otherwise up to 3 close spellings as suggestions.
    """
    query = query.strip().lower()
    if not query:
        return None, []
    names = _all_names(db)
    if query in names:
        return names[query], []
    # Whole words only (\b), so "peppermint" does not match the alias "pepper".
    # Longest names first, so "snake plant" wins over a shorter name inside it.
    for name in sorted(names, key=len, reverse=True):
        if re.search(rf"\b{re.escape(name)}\b", query):
            return names[name], []
    close = get_close_matches(query, names.keys(), n=3, cutoff=0.6)
    suggestions = list(dict.fromkeys(names[c].name for c in close))
    return None, suggestions


def name_clashes(db: Session, name: str, aliases: list[str], exclude_id: int | None = None) -> list[str]:
    """Names/aliases that another guide already uses (so searches stay unambiguous)."""
    taken = {}
    for guide in db.query(PlantGuide).all():
        if guide.id == exclude_id:
            continue
        for n in [guide.name, *guide.alias_list]:
            taken[n.lower()] = guide.name
    return [f"“{n}” is already used by the {taken[n.lower()]} guide"
            for n in [name, *aliases] if n.lower() in taken]
