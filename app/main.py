"""Creates the FastAPI app and plugs everything together.

Run it with:  python run.py   (then open http://127.0.0.1:8000)
"""
from contextlib import asynccontextmanager
from urllib.parse import quote

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.middleware.sessions import SessionMiddleware

from app.config import APP_DIR, SECRET_KEY, UPLOAD_DIR
from app.controllers import ALL_ROUTERS
from app.database import init_db
from app.middleware import MethodOverrideMiddleware
from app.security import AdminRequired, LoginRequired
from app.templating import flash, redirect, render


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()  # create tables on start-up
    yield


app = FastAPI(title="Bagan Bilash", description="Gardening community and plant marketplace", lifespan=lifespan)

# Signed cookie that remembers who is logged in (request.session).
app.add_middleware(SessionMiddleware, secret_key=SECRET_KEY, max_age=14 * 24 * 3600, same_site="lax")
# <form method="post" action="...?_method=PUT"> becomes a real PUT request (see middleware.py).
app.add_middleware(MethodOverrideMiddleware)

# Uploads first, so /static/uploads/... is served from UPLOAD_DIR.
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
app.mount("/static/uploads", StaticFiles(directory=UPLOAD_DIR), name="uploads")
app.mount("/static", StaticFiles(directory=APP_DIR / "static"), name="static")

for router in ALL_ROUTERS:
    app.include_router(router)


# ----- Turning errors into friendly pages -----

@app.exception_handler(LoginRequired)
async def login_required_handler(request: Request, exc: LoginRequired):
    if request.url.path.startswith("/api/"):   # JavaScript callers get JSON, not a login page
        return JSONResponse({"detail": "Please log in first."}, status_code=401)
    flash(request, "Please log in first.", "info")
    return redirect(f"/login?next={quote(request.url.path)}")


@app.exception_handler(AdminRequired)
async def admin_required_handler(request: Request, exc: AdminRequired):
    return render(request, "error.html", {"code": 403, "message": "Only admins can open this page."}, 403)


@app.exception_handler(StarletteHTTPException)
async def http_error_handler(request: Request, exc: StarletteHTTPException):
    if request.url.path.startswith("/api/"):
        return JSONResponse({"detail": exc.detail}, status_code=exc.status_code)
    return render(request, "error.html", {"code": exc.status_code, "message": exc.detail}, exc.status_code)
