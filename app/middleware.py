"""Lets HTML forms use PUT and DELETE (v3.0).

Browsers can only send GET and POST from a <form>. So a form that updates
something posts to `/reminders/5?_method=PUT`, and this middleware changes
the request method to PUT before FastAPI picks the route. The routes are then
real REST routes (@router.put / @router.delete), the same ones a JavaScript
fetch() or an API client like Postman would call directly.

Only POST can be overridden, and only to PUT, PATCH or DELETE, so a plain
link (GET) can never delete anything.
"""
from urllib.parse import parse_qsl

ALLOWED = {"PUT", "PATCH", "DELETE"}


class MethodOverrideMiddleware:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] == "http" and scope["method"] == "POST":
            query = dict(parse_qsl(scope.get("query_string", b"").decode("latin-1")))
            wanted = query.get("_method", "").upper()
            if wanted in ALLOWED:
                scope = {**scope, "method": wanted}
        await self.app(scope, receive, send)
