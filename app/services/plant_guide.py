"""Planting guide data and search (Dania).

The old version kept HTML strings in a dict and then called a HuggingFace
*summarisation* model to invent guides for unknown plants. That model cannot
answer questions, the API needed a secret key, and the code crashed on start
(`@app.get` was used before `app` existed). Now the guide is structured data,
the page builds the HTML, and unknown names get "did you mean ...?" suggestions.
"""
from difflib import get_close_matches

PLANTS = [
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


def _all_names() -> dict[str, dict]:
    """Map every lowercase name and alias to its plant."""
    names = {}
    for plant in PLANTS:
        names[plant["name"].lower()] = plant
        for alias in plant["aliases"]:
            names[alias.lower()] = plant
    return names


def find_plant(query: str) -> tuple[dict | None, list[str]]:
    """Return (plant or None, suggestions).

    1. exact name or alias, 2. the query contains a name ("rose bush"),
    3. otherwise up to 3 close spellings as suggestions.
    """
    query = query.strip().lower()
    if not query:
        return None, []
    names = _all_names()
    if query in names:
        return names[query], []
    for name, plant in names.items():
        if name in query:
            return plant, []
    close = get_close_matches(query, names.keys(), n=3, cutoff=0.6)
    suggestions = list(dict.fromkeys(names[c]["name"] for c in close))
    return None, suggestions
