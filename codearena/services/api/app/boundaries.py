"""Bound incoming bytes before routing; attach tracing/security headers to every response."""

import secrets
import time
from anyio import to_thread
from starlette.datastructures import Headers, MutableHeaders
from starlette.responses import JSONResponse
from .config import settings
from .observability import event, record_error

MAX_BODY = 512000


class Boundaries:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        started = time.monotonic()
        rid = secrets.token_hex(16)
        scope.setdefault("state", {})["request_id"] = rid
        method = scope["method"]
        headers = Headers(scope=scope)
        status, sent = 500, False

        async def traced_send(message):
            nonlocal status, sent
            if message["type"] == "http.response.start":
                status, sent = message["status"], True
                h = MutableHeaders(scope=message)
                h["X-Request-ID"] = rid
                h["X-Content-Type-Options"] = "nosniff"
                h["Cache-Control"] = "no-store"
                h["X-Frame-Options"] = "DENY"
            await send(message)

        async def reject(code, detail):
            await JSONResponse({"detail": detail, "request_id": rid}, status_code=code)(scope, receive, traced_send)

        try:
            if method not in ("GET", "HEAD", "OPTIONS"):
                if headers.get("x-code-arena") != "1":
                    return await reject(403, "Missing request verification header")
                if headers.get("origin") and headers["origin"] != settings.web_origin:
                    return await reject(403, "Request origin is not allowed")
                if headers.get("content-length") is None:
                    return await reject(411, "Content-Length is required")
            declared = headers.get("content-length", "0")
            if not declared.isascii() or not declared.isdigit() or len(declared) > 10:
                return await reject(400, "Invalid Content-Length")
            if int(declared) > MAX_BODY:
                return await reject(413, "Request is too large")
            body = bytearray()
            while True:
                message = await receive()
                if message["type"] == "http.disconnect":
                    return
                chunk = message.get("body", b"")
                if len(body) + len(chunk) > MAX_BODY:
                    return await reject(413, "Request is too large")
                body.extend(chunk)
                if not message.get("more_body", False):
                    break
            if "content-length" in headers and len(body) != int(declared):
                return await reject(400, "Content-Length does not match the request body")
            consumed = False

            async def replay():
                nonlocal consumed
                if not consumed:
                    consumed = True
                    return {"type": "http.request", "body": bytes(body), "more_body": False}
                return await receive()

            await self.app(scope, replay, traced_send)
        except Exception as exc:
            route = getattr(scope.get("route"), "path", "unmatched")
            await to_thread.run_sync(record_error, "api", f"{method} {route}", exc, rid)
            if not sent:
                await reject(500, "Something went wrong. Please try again or share the request ID with support.")
        finally:
            route = getattr(scope.get("route"), "path", "unmatched")
            event(
                "http",
                request_id=rid,
                method=method,
                route=route,
                status=status,
                duration_ms=round((time.monotonic() - started) * 1000, 1),
            )
