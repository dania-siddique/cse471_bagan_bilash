"""Look up plants that are not in our guide on Wikipedia (Dania).

Why Wikipedia and not Google: scraping google.com breaks Google's terms and gets
blocked, and Google's search API needs a key and only returns links. Wikipedia's
API is free, needs no key, and returns a summary, a photo and a short
description ("Genus of flowering plants"), which we use to skip articles that
are not plants (searching "mint" must not show the candy).

Rules we follow: one request per lookup, a descriptive User-Agent (Wikipedia
requires one), answers cached in memory, and a friendly message instead of a
crash when Wikipedia is slow, busy (HTTP 429) or we are offline.
"""
import json
import re
import urllib.error
import urllib.parse
import urllib.request

from app import config

API_URL = "https://en.wikipedia.org/w/api.php"
USER_AGENT = "BaganBilash/2.1 (CSE471 student project; plant guide lookup)"
PLANT_WORDS = re.compile(
    r"\b(plants?|genus|species|shrubs?|trees?|herbs?|flowering|vines?|cultivars?|succulents?|"
    r"vegetables?|fruits?|grass(es)?|palms?|ferns?|cactus|cacti|orchids?)\b",
    re.IGNORECASE,
)

_cache: dict[str, dict | None] = {}


def _fetch(query: str) -> list[dict]:
    """ONE request: search + summary + photo + short description for the top 5 hits."""
    params = {
        "action": "query", "format": "json", "formatversion": 2,
        "generator": "search", "gsrsearch": f"{query} plant", "gsrlimit": 5,
        "prop": "extracts|pageimages|description",
        "exintro": 1, "explaintext": 1, "exsentences": 3,      # first 3 sentences, plain text
        "piprop": "thumbnail", "pithumbsize": 400,
    }
    request = urllib.request.Request(f"{API_URL}?{urllib.parse.urlencode(params)}",
                                     headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=6) as response:
        return json.load(response).get("query", {}).get("pages", [])


def lookup_plant(query: str) -> tuple[dict | None, str | None]:
    """Return (result, error_message). Both are None when lookup is turned off."""
    key = query.strip().lower()
    if not key or not config.GUIDE_WEB_LOOKUP:
        return None, None
    if key in _cache:
        return _cache[key], None
    try:
        pages = _fetch(key)
    except urllib.error.HTTPError as exc:
        if exc.code == 429:
            return None, "Wikipedia is busy right now. Try again in a minute."
        return None, f"Wikipedia returned an error ({exc.code})."
    except (urllib.error.URLError, TimeoutError, OSError, ValueError):
        return None, "Couldn't reach Wikipedia. Are you online?"

    result = None
    for page in sorted(pages, key=lambda p: p.get("index", 99)):   # best match first
        if PLANT_WORDS.search(page.get("description", "")):
            title = page["title"]
            result = {
                "title": title,
                "description": page.get("description", ""),
                "extract": page.get("extract", ""),
                "image": (page.get("thumbnail") or {}).get("source"),
                "url": "https://en.wikipedia.org/wiki/" + urllib.parse.quote(title.replace(" ", "_")),
            }
            break
    if len(_cache) > 500:
        _cache.clear()
    _cache[key] = result      # "not found" is cached too; errors are not
    return result, None
