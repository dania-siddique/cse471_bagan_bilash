"""Shared Jinja2 setup, the render() helper and one-time "flash" messages."""
from fastapi import Request
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates

from app.config import APP_DIR
from app.database import SessionLocal
from app.models import User

templates = Jinja2Templates(directory=str(APP_DIR / "templates"))


def flash(request: Request, message: str, category: str = "success") -> None:
    """Queue a message to show on the next page (category: success/error/info)."""
    # Assign a NEW list (don't .append in place): the session cookie is only
    # re-saved when a key is set, so an in-place change would be lost.
    request.session["_flashes"] = request.session.get("_flashes", []) + [[category, message]]


def pop_flashes(request: Request) -> list:
    return request.session.pop("_flashes", [])


templates.env.globals["pop_flashes"] = pop_flashes
templates.env.filters["taka"] = lambda amount: f"৳{amount:,.0f}"
templates.env.filters["when"] = lambda dt: dt.strftime("%d %b %Y, %I:%M %p") if dt else ""


def _user_from_session(request: Request) -> User | None:
    user_id = request.session.get("user_id")
    if not user_id:
        return None
    with SessionLocal() as db:
        return db.get(User, user_id)


def render(request: Request, name: str, context: dict | None = None, status_code: int = 200):
    """Render a template. Always gives it `current_user` for the navbar."""
    context = dict(context or {})
    context.setdefault("current_user", _user_from_session(request))
    return templates.TemplateResponse(request, name, context, status_code=status_code)


def redirect(url: str) -> RedirectResponse:
    """303 = "see other": after a POST, the browser does a GET to `url`."""
    return RedirectResponse(url, status_code=303)
