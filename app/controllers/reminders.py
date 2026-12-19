"""Watering reminders (Module 2, Dania).

Old version: one reminders.json shared by every visitor, no way to tick off a
watering. Now each user has their own reminders in the database, with the
next due date worked out from the last time they watered.

CRUD: GET /reminders · POST /reminders · PUT /reminders/{id} (edit)
      PUT /reminders/{id}/watered (watered today) · DELETE /reminders/{id}
"""
from datetime import date

from fastapi import APIRouter, Depends, Form, HTTPException, Request
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Reminder, User
from app.security import login_required
from app.templating import flash, redirect, render

router = APIRouter(prefix="/reminders", tags=["Plant care"])


def _own_reminder(db: Session, reminder_id: int, user: User) -> Reminder:
    reminder = db.get(Reminder, reminder_id)
    if reminder is None or reminder.user_id != user.id:
        raise HTTPException(404, "Reminder not found.")
    return reminder


@router.get("")
def list_reminders(request: Request, user: User = Depends(login_required), db: Session = Depends(get_db)):
    reminders = sorted(db.query(Reminder).filter_by(user_id=user.id).all(), key=lambda r: r.next_due)
    return render(request, "reminders.html", {"reminders": reminders, "today": date.today()})


@router.post("")
def add_reminder(
    request: Request,
    plant_name: str = Form(...),
    every_days: int = Form(...),
    last_watered: date | None = Form(None),
    user: User = Depends(login_required),
    db: Session = Depends(get_db),
):
    plant_name = _valid(request, plant_name, every_days)
    if plant_name is None:
        return redirect("/reminders")
    db.add(Reminder(user_id=user.id, plant_name=plant_name, every_days=every_days,
                    last_watered=last_watered or date.today()))
    db.commit()
    flash(request, f"Reminder added: water {plant_name} every {every_days} day(s).")
    return redirect("/reminders")


def _valid(request: Request, plant_name: str, every_days: int) -> str | None:
    plant_name = plant_name.strip()[:100]
    if not plant_name or not 1 <= every_days <= 60:
        flash(request, "Give the plant a name and a gap of 1-60 days.", "error")
        return None
    return plant_name


@router.put("/{reminder_id}")
def update_reminder(
    reminder_id: int,
    request: Request,
    plant_name: str = Form(...),
    every_days: int = Form(...),
    last_watered: date | None = Form(None),
    user: User = Depends(login_required),
    db: Session = Depends(get_db),
):
    reminder = _own_reminder(db, reminder_id, user)
    name = _valid(request, plant_name, every_days)
    if name is None:
        return redirect("/reminders")
    reminder.plant_name, reminder.every_days = name, every_days
    if last_watered:
        reminder.last_watered = min(last_watered, date.today())   # not in the future
    db.commit()
    flash(request, f"Reminder for {name} updated. Next watering: {reminder.next_due:%d %b}.")
    return redirect("/reminders")


@router.put("/{reminder_id}/watered")
def mark_watered(reminder_id: int, request: Request, user: User = Depends(login_required),
                 db: Session = Depends(get_db)):
    reminder = _own_reminder(db, reminder_id, user)
    reminder.last_watered = date.today()
    db.commit()
    flash(request, f"Nice! {reminder.plant_name} watered. Next time: {reminder.next_due:%d %b}.")
    return redirect("/reminders")


@router.delete("/{reminder_id}")
def delete_reminder(reminder_id: int, request: Request, user: User = Depends(login_required),
                    db: Session = Depends(get_db)):
    db.delete(_own_reminder(db, reminder_id, user))
    db.commit()
    flash(request, "Reminder deleted.", "info")
    return redirect("/reminders")
