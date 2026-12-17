"""Planting guide page (Module 2, Dania)."""
from fastapi import APIRouter, Request

from app.services.plant_guide import GENERAL_TIPS, PLANTS, find_plant
from app.templating import render

router = APIRouter(tags=["Plant care"])


@router.get("/guide")
def guide(request: Request, plant: str = ""):
    found, suggestions = find_plant(plant)
    context = {
        "query": plant,
        "plant": found,
        "suggestions": suggestions,
        "all_plants": sorted(p["name"] for p in PLANTS),
        "general_tips": GENERAL_TIPS,
    }
    return render(request, "guide.html", context)
