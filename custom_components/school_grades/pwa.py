"""Same-origin standalone PWA routes and OAuth2 CORS proxy for Schulnoten."""
from __future__ import annotations

import json
import mimetypes
from pathlib import Path
from typing import Any

from aiohttp import web
from homeassistant.components.http import HomeAssistantView
from homeassistant.core import HomeAssistant

from .const import (
    DOMAIN,
    OFFICIAL_PWA_ORIGINS,
    PWA_OAUTH_TOKEN_PATH,
    PWA_URL_PATH,
)

_PWA_VIEWS_REGISTERED_KEY = f"{DOMAIN}_pwa_views_registered"
_PWA_REGISTERED_VIEWS_KEY = f"{DOMAIN}_pwa_registered_views"

_MIME_TYPES: dict[str, str] = {
    ".html": "text/html; charset=utf-8",
    ".js": "application/javascript; charset=utf-8",
    ".mjs": "application/javascript; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".webmanifest": "application/manifest+json; charset=utf-8",
    ".json": "application/json; charset=utf-8",
    ".svg": "image/svg+xml",
    ".png": "image/png",
    ".ico": "image/x-icon",
    ".woff2": "font/woff2",
}


def build_same_origin_manifest() -> bytes:
    """Return the web app manifest tailored for same-origin `/schulnoten-app/` hosting."""
    scope = f"{PWA_URL_PATH}/"
    manifest = {
        "id": scope,
        "name": "Schulnoten",
        "short_name": "Schulnoten",
        "description": "Schulnoten, Stundenplan, Vorbereitung und Klausuren mit Home Assistant.",
        "start_url": scope,
        "scope": scope,
        "display": "standalone",
        "orientation": "any",
        "background_color": "#111827",
        "theme_color": "#111827",
        "lang": "de",
        "icons": [
            {
                "src": "pwa-192x192.png",
                "sizes": "192x192",
                "type": "image/png",
                "purpose": "any",
            },
            {
                "src": "pwa-512x512.png",
                "sizes": "512x512",
                "type": "image/png",
                "purpose": "any",
            },
            {
                "src": "pwa-512x512.png",
                "sizes": "512x512",
                "type": "image/png",
                "purpose": "maskable",
            },
        ],
    }
    return json.dumps(manifest, ensure_ascii=False, indent=2).encode("utf-8")


def resolve_pwa_asset(
    frontend_dir: Path, pwa_dir: Path, rel_path: str
) -> tuple[Path, str, str, dict[str, str]] | None:
    """Safely resolve a static asset path for the same-origin standalone PWA."""
    if not rel_path or rel_path.startswith("/") or rel_path.startswith("\\"):
        return None
    if "\x00" in rel_path:
        return None

    parts = rel_path.split("/")
    if any(part in ("", ".", "..") for part in parts):
        return None

    if rel_path == "school-grades-panel.js":
        base = frontend_dir.resolve()
        target = base / "school-grades-panel.js"
    else:
        base = pwa_dir.resolve()
        target = base / rel_path

    try:
        candidate = target.resolve()
    except (OSError, ValueError):
        return None

    if not candidate.is_relative_to(base) or not candidate.is_file():
        return None

    suffix = candidate.suffix.lower()
    content_type = _MIME_TYPES.get(suffix)
    if content_type is None:
        guessed, _ = mimetypes.guess_type(candidate.name)
        content_type = guessed or "application/octet-stream"

    is_mutable = suffix in (".html", ".js", ".mjs", ".css", ".webmanifest", ".json")
    cache_control = "no-cache" if is_mutable else "public, max-age=86400"

    extra_headers: dict[str, str] = {}
    if rel_path == "sw.js":
        extra_headers["Service-Worker-Allowed"] = f"{PWA_URL_PATH}/"

    return (candidate, content_type, cache_control, extra_headers)


async def _serve_pwa_file(
    hass: HomeAssistant, frontend_dir: Path, pwa_dir: Path, rel_path: str
) -> web.Response:
    """Serve a resolved PWA asset without blocking the HA event loop."""
    resolved = resolve_pwa_asset(frontend_dir, pwa_dir, rel_path)
    if resolved is None:
        return web.Response(status=404, text="Not found")
    file_path, content_type, cache_control, extra_headers = resolved
    body = await hass.async_add_executor_job(file_path.read_bytes)
    headers = {
        "Content-Type": content_type,
        "Cache-Control": cache_control,
        **extra_headers,
    }
    return web.Response(body=body, headers=headers)


class SchoolGradesPwaRedirectView(HomeAssistantView):
    """Redirect `/schulnoten-app` to `/schulnoten-app/` preserving query params."""

    url = PWA_URL_PATH
    name = "school_grades:pwa_redirect"
    requires_auth = False

    async def get(self, request: web.Request) -> web.StreamResponse:
        qs = f"?{request.query_string}" if request.query_string else ""
        raise web.HTTPFound(location=f"{PWA_URL_PATH}/{qs}")


class SchoolGradesPwaIndexView(HomeAssistantView):
    """Serve the standalone PWA `index.html` at `/schulnoten-app/`."""

    url = f"{PWA_URL_PATH}/"
    name = "school_grades:pwa_index"
    requires_auth = False

    def __init__(self, frontend_dir: Path, pwa_dir: Path) -> None:
        self._frontend_dir = frontend_dir
        self._pwa_dir = pwa_dir

    async def get(self, request: web.Request) -> web.Response:
        hass: HomeAssistant = request.app["hass"]
        return await _serve_pwa_file(hass, self._frontend_dir, self._pwa_dir, "index.html")


class SchoolGradesPwaAssetView(HomeAssistantView):
    """Serve standalone PWA manifest, service worker, icons, JS, and CSS assets."""

    url = f"{PWA_URL_PATH}/{{filename:.*}}"
    name = "school_grades:pwa_asset"
    requires_auth = False

    def __init__(self, frontend_dir: Path, pwa_dir: Path) -> None:
        self._frontend_dir = frontend_dir
        self._pwa_dir = pwa_dir

    async def get(self, request: web.Request, filename: str) -> web.Response:
        if filename == "manifest.webmanifest":
            return web.Response(
                body=build_same_origin_manifest(),
                headers={
                    "Content-Type": _MIME_TYPES[".webmanifest"],
                    "Cache-Control": "no-cache",
                },
            )
        hass: HomeAssistant = request.app["hass"]
        target = filename if filename else "index.html"
        return await _serve_pwa_file(hass, self._frontend_dir, self._pwa_dir, target)


def resolve_allowed_cors_origin(request: web.Request) -> str | None:
    """Return allowed CORS origin, '' if no Origin header is present, or None if denied."""
    raw = request.headers.get("Origin")
    if not raw:
        return ""
    origin = raw.strip().rstrip("/")
    if not origin:
        return ""
    if origin in OFFICIAL_PWA_ORIGINS:
        return origin
    scheme = getattr(request, "scheme", "")
    host = getattr(request, "host", "")
    if host and (origin == f"{scheme}://{host}" or origin == f"https://{host}"):
        return origin
    return None


def _apply_cors_headers(headers: Any, origin: str) -> None:
    if not origin:
        return
    headers["Access-Control-Allow-Origin"] = origin
    existing_vary = headers.get("Vary", "")
    vary_parts = [part.strip() for part in existing_vary.split(",") if part.strip()]
    if "Origin" not in vary_parts:
        vary_parts.append("Origin")
        headers["Vary"] = ", ".join(vary_parts)


def _find_ha_token_handler(app: Any) -> Any:
    """Locate Home Assistant's native POST /auth/token route handler."""
    router = getattr(app, "router", None)
    if router is None:
        return None
    named = None
    if hasattr(router, "get"):
        named = router.get("api:auth:token")
    if named is not None:
        for route in named:
            if getattr(route, "method", "").upper() == "POST":
                return route.handler
    if hasattr(router, "resources"):
        for resource in router.resources():
            if getattr(resource, "canonical", None) == "/auth/token":
                for route in resource:
                    if getattr(route, "method", "").upper() == "POST":
                        return route.handler
    return None


class SchoolGradesOAuthTokenView(HomeAssistantView):
    """Zero-config CORS proxy delegating OAuth2 token requests to HA's /auth/token."""

    url = PWA_OAUTH_TOKEN_PATH
    name = "school_grades:pwa_oauth_token"
    requires_auth = False

    def register(
        self,
        hass: HomeAssistant,
        app: web.Application,
        router: web.UrlDispatcher,
    ) -> list[Any]:
        """Register POST & OPTIONS directly without HA's aiohttp_cors wrapper.

        This view enforces its own strict origin allowlist (`OFFICIAL_PWA_ORIGINS`
        plus same-origin) and serves its own `OPTIONS` preflight handler. Calling
        HA's `allow_cors` / `aiohttp_cors` on a resource that already defines an
        `OPTIONS` route raises `ValueError: ... already has OPTIONS handler`
        whenever `http.cors_allowed_origins` is configured.
        """
        from homeassistant.helpers.http import request_handler_factory

        extra_urls = getattr(self, "extra_urls", ()) or ()
        urls = [self.url, *extra_urls]
        routes: list[Any] = []
        for method in ("post", "options"):
            handler = getattr(self, method, None)
            if handler is None:
                continue
            wrapped = request_handler_factory(hass, self, handler)
            routes.extend(router.add_route(method, url, wrapped) for url in urls)
        return routes

    async def options(self, request: web.Request) -> web.Response:
        origin = resolve_allowed_cors_origin(request)
        if origin is None:
            return web.Response(status=403, text="Origin not allowed")
        headers: dict[str, str] = {
            "Access-Control-Allow-Methods": "POST, OPTIONS",
            "Access-Control-Allow-Headers": "Content-Type",
            "Access-Control-Max-Age": "86400",
        }
        _apply_cors_headers(headers, origin)
        return web.Response(status=204, headers=headers)

    async def post(self, request: web.Request) -> web.StreamResponse:
        origin = resolve_allowed_cors_origin(request)
        if origin is None:
            return web.Response(status=403, text="Origin not allowed")

        form = await request.post()
        grant_type = str(form.get("grant_type") or "").strip()
        action = str(form.get("action") or "").strip()
        if grant_type not in ("authorization_code", "refresh_token") and action != "revoke":
            resp = web.Response(status=400, text="Unsupported OAuth request")
            _apply_cors_headers(resp.headers, origin)
            return resp

        if (
            grant_type in ("authorization_code", "refresh_token")
            and origin in OFFICIAL_PWA_ORIGINS
        ):
            client_id = str(form.get("client_id") or "").strip().rstrip("/")
            if client_id != origin:
                resp = web.Response(status=403, text="Invalid client_id for origin")
                _apply_cors_headers(resp.headers, origin)
                return resp

        handler = _find_ha_token_handler(request.app)
        if handler is None:
            resp = web.Response(status=503, text="Home Assistant token endpoint unavailable")
            _apply_cors_headers(resp.headers, origin)
            return resp

        try:
            resp = await handler(request)
        except web.HTTPException as exc:
            _apply_cors_headers(exc.headers, origin)
            raise
        _apply_cors_headers(resp.headers, origin)
        return resp


def async_register_pwa_views(hass: HomeAssistant, frontend_dir: Path) -> None:
    """Register the standalone PWA routes and OAuth2 CORS proxy idempotently."""
    pwa_dir = frontend_dir / "pwa"
    if hass.data.get(_PWA_VIEWS_REGISTERED_KEY):
        return
    registered: set[str] = hass.data.setdefault(_PWA_REGISTERED_VIEWS_KEY, set())
    views = (
        SchoolGradesOAuthTokenView(),
        SchoolGradesPwaRedirectView(),
        SchoolGradesPwaIndexView(frontend_dir, pwa_dir),
        SchoolGradesPwaAssetView(frontend_dir, pwa_dir),
    )
    for view in views:
        if view.name in registered:
            continue
        hass.http.register_view(view)
        registered.add(view.name)
    hass.data[_PWA_VIEWS_REGISTERED_KEY] = True
