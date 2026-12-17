"""Home page."""
from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import PlantListing, SwapRequest, User
from app.templating import render

router = APIRouter(tags=["Home"])


@router.get("/")
def home(request: Request, db: Session = Depends(get_db)):
    stats = {
        "members": db.query(User).count(),
        "plants": db.query(PlantListing).filter(PlantListing.stock > 0).count(),
        "swaps": db.query(SwapRequest).filter_by(is_open=True).count(),
    }
    latest = db.query(PlantListing).filter(PlantListing.stock > 0).order_by(PlantListing.created_at.desc()).limit(4).all()
    return render(request, "home.html", {"stats": stats, "latest": latest})
