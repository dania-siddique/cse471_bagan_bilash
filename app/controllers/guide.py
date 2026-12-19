"""Planting guide (Module 2, Dania): public search page + admin management.

CRUD:
  read    GET /guide?plant=...   search our guides; if not found, suggestions + Wikipedia
          GET /guide/manage      admin list of all guides
  create  POST /guide            (form at GET /guide/new, can be pre-filled from Wikipedia)
  update  PUT /guide/{id}        (form at GET /guide/{id}/edit)
  delete  DELETE /guide/{id}
Everything except reading is admin-only.
"""
from urllib.parse import quote

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import PlantGuide, PlantListing, User
from app.security import admin_required
from app.services import wiki
from app.services.plant_guide import GENERAL_TIPS, find_plant, name_clashes
from app.templating import flash, redirect, render

router = APIRouter(prefix="/guide", tags=["Plant care"])

FIELDS = ["name", "aliases", "kind", "season", "sunlight", "water", "soil", "spacing", "tips", "source_url"]


def _listings_for(db: Session, guide: PlantGuide) -> list[PlantListing]:
    """Plants for sale whose name contains the guide's name or one of its aliases."""
    terms = [guide.name, *guide.alias_list]
    return (db.query(PlantListing)
            .filter(PlantListing.stock > 0, or_(*[PlantListing.name.ilike(f"%{t}%") for t in terms]))
            .order_by(PlantListing.price).limit(4).all())


@router.get("")
def guide(request: Request, plant: str = "", db: Session = Depends(get_db)):
    found, suggestions = find_plant(db, plant)
    web, web_error = (None, None)
    if plant.strip() and not found:
        web, web_error = wiki.lookup_plant(plant)
    context = {
        "query": plant,
        "plant": found,
        "suggestions": suggestions,
        "listings": _listings_for(db, found) if found else [],
        "web": web,
        "web_error": web_error,
        "all_plants": [g.name for g in db.query(PlantGuide).order_by(PlantGuide.name)],
        "general_tips": GENERAL_TIPS,
    }
    return render(request, "guide/index.html", context)


# ---------- Admin ----------

@router.get("/manage")
def manage(request: Request, admin: User = Depends(admin_required), db: Session = Depends(get_db)):
    guides = db.query(PlantGuide).order_by(PlantGuide.name).all()
    return render(request, "guide/manage.html", {"guides": guides})


def _clean(form: dict) -> dict:
    data = {k: (form.get(k) or "").strip() for k in FIELDS}
    data["aliases"] = ", ".join(dict.fromkeys(a.strip() for a in data["aliases"].split(",") if a.strip()))
    data["tips"] = "\n".join(t.strip() for t in data["tips"].splitlines() if t.strip())
    data["source_url"] = data["source_url"] or None
    return data


def _validate(db: Session, data: dict, exclude_id: int | None = None) -> list[str]:
    errors = []
    if not 2 <= len(data["name"]) <= 100:
        errors.append("Name must be 2-100 characters.")
    if not data["sunlight"] or not data["water"]:
        errors.append("Sunlight and water are required: they are the most useful parts of a guide.")
    if data["source_url"] and not data["source_url"].startswith(("http://", "https://")):
        errors.append("Source link must start with http:// or https://")
    aliases = [a.strip() for a in data["aliases"].split(",") if a.strip()]
    errors += name_clashes(db, data["name"], aliases, exclude_id)
    return errors


@router.get("/new")
def new_form(request: Request, name: str = "", kind: str = "", source: str = "",
             admin: User = Depends(admin_required)):
    # Pre-filled when the admin clicks "Create a guide" under a Wikipedia result.
    guide = {"name": name, "kind": kind, "source_url": source}
    return render(request, "guide/form.html", {"guide": guide, "errors": [], "editing": False})


@router.post("")
async def create(request: Request, admin: User = Depends(admin_required), db: Session = Depends(get_db)):
    data = _clean(dict(await request.form()))
    errors = _validate(db, data)
    if errors:
        return render(request, "guide/form.html", {"guide": data, "errors": errors, "editing": False}, 400)
    guide = PlantGuide(**data, updated_by_id=admin.id)
    db.add(guide)
    db.commit()
    flash(request, f"Guide for {guide.name} added.")
    return redirect(f"/guide?plant={quote(guide.name)}")


def _guide_or_404(db: Session, guide_id: int) -> PlantGuide:
    guide = db.get(PlantGuide, guide_id)
    if guide is None:
        raise HTTPException(404, "Guide not found.")
    return guide


@router.get("/{guide_id}/edit")
def edit_form(guide_id: int, request: Request, admin: User = Depends(admin_required),
              db: Session = Depends(get_db)):
    return render(request, "guide/form.html", {"guide": _guide_or_404(db, guide_id), "errors": [], "editing": True})


@router.put("/{guide_id}")
async def update(guide_id: int, request: Request, admin: User = Depends(admin_required),
                 db: Session = Depends(get_db)):
    guide = _guide_or_404(db, guide_id)
    data = _clean(dict(await request.form()))
    errors = _validate(db, data, exclude_id=guide.id)
    if errors:
        data["id"] = guide.id
        return render(request, "guide/form.html", {"guide": data, "errors": errors, "editing": True}, 400)
    for key, value in data.items():
        setattr(guide, key, value)
    guide.updated_by_id = admin.id
    db.commit()
    flash(request, f"Guide for {guide.name} saved.")
    return redirect(f"/guide?plant={quote(guide.name)}")


@router.delete("/{guide_id}")
def delete(guide_id: int, request: Request, admin: User = Depends(admin_required),
           db: Session = Depends(get_db)):
    guide = _guide_or_404(db, guide_id)
    db.delete(guide)
    db.commit()
    flash(request, f"Guide for {guide.name} deleted.", "info")
    return redirect("/guide/manage")
