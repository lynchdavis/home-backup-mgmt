"""Read-only FastAPI dashboard for the tourbillon backup system.

See doc/ADR-007-backup-dashboard.md. Phase 1 is deliberately read-only and
unauthenticated (LAN-only) — routes are namespaced under /api and /partials
so Phase 2's write endpoints and auth middleware can be added without
touching these.
"""
from datetime import datetime, timezone
from pathlib import Path

from fastapi import FastAPI, Form, Request
from fastapi.responses import JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from . import auth
from . import tourbillon_client as tb

WEB_DIR = Path(__file__).resolve().parent.parent / "web"
_version_file = WEB_DIR.parent.parent / "VERSION"
ASSET_VERSION = _version_file.read_text().strip() if _version_file.exists() else "dev"

app = FastAPI(title="Tourbillon Dashboard")
app.mount("/static", StaticFiles(directory=str(WEB_DIR / "static")), name="static")
templates = Jinja2Templates(directory=str(WEB_DIR / "templates"))
templates.env.globals["ASSET_VERSION"] = ASSET_VERSION


def _format_bytes(n) -> str:
    if n is None:
        return "—"
    n = float(n)
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if abs(n) < 1024:
            return f"{n:.1f} {unit}"
        n /= 1024
    return f"{n:.1f} PB"


def _format_age_seconds(seconds) -> str:
    if seconds is None:
        return "—"
    seconds = float(seconds)
    if seconds < 60:
        return f"{seconds:.0f}s"
    minutes = seconds / 60
    if minutes < 60:
        return f"{minutes:.0f}m"
    hours = minutes / 60
    if hours < 24:
        return f"{hours:.1f}h"
    days = hours / 24
    if days < 30:
        return f"{days:.1f}d"
    return f"{days / 30:.1f}mo"


def _format_iso_age(iso_str) -> str:
    if not iso_str:
        return "—"
    try:
        dt = datetime.fromisoformat(str(iso_str).replace("Z", "+00:00"))
    except ValueError:
        return str(iso_str)
    return _format_age_seconds((datetime.now(timezone.utc) - dt).total_seconds())


templates.env.filters["bytes"] = _format_bytes
templates.env.filters["age"] = _format_age_seconds
templates.env.filters["iso_age"] = _format_iso_age


def _fetch(fn):
    """Run a tourbillon_client getter, returning (data, error_message)."""
    try:
        return fn(), None
    except tb.TourbillonError as e:
        return None, str(e)


@app.get("/")
def index(request: Request):
    return templates.TemplateResponse(request, "index.html", {
        "active": "status",
        "authenticated": _page_authenticated(request),
    })


@app.get("/api/status")
def api_status():
    data, error = _fetch(tb.get_status)
    if error:
        return JSONResponse({"error": error}, status_code=502)
    return data


@app.get("/api/hosts")
def api_hosts():
    data, error = _fetch(tb.get_hosts)
    if error:
        return JSONResponse({"error": error}, status_code=502)
    return data


@app.get("/api/repos")
def api_repos():
    data, error = _fetch(tb.get_repos)
    if error:
        return JSONResponse({"error": error}, status_code=502)
    return data


@app.get("/partials/status")
def partial_status(request: Request):
    data, error = _fetch(tb.get_status)
    return templates.TemplateResponse(
        request, "partials/status.html", {"data": data, "error": error}
    )


@app.get("/partials/hosts")
def partial_hosts(request: Request):
    rows, error = _fetch(tb.get_hosts)
    return templates.TemplateResponse(
        request, "partials/hosts.html", {"rows": rows, "error": error}
    )


@app.get("/partials/repos")
def partial_repos(request: Request):
    rows, error = _fetch(tb.get_repos)
    return templates.TemplateResponse(
        request, "partials/repos.html", {"rows": rows, "error": error}
    )


# ---------- Phase 2: auth + config (see doc/ADR-008) ----------
# Everything above this line is Phase 1: read-only, unauthenticated,
# untouched by this addition. Everything below gates behind a session
# cookie checked against auth.py's single shared password.

def _page_authenticated(request: Request) -> bool:
    return auth.is_authenticated(request.cookies.get(auth.SESSION_COOKIE))


@app.get("/login")
def login_page(request: Request):
    if not auth.configured():
        return templates.TemplateResponse(request, "login.html", {"not_configured": True})
    return templates.TemplateResponse(request, "login.html", {})


@app.post("/login")
def login_submit(request: Request, password: str = Form(...)):
    if not auth.configured():
        return templates.TemplateResponse(
            request, "login.html", {"not_configured": True}, status_code=503
        )
    if not auth.verify_password(password):
        return templates.TemplateResponse(
            request, "login.html", {"error": "Incorrect password"}, status_code=401
        )
    resp = RedirectResponse(url="/config", status_code=303)
    resp.set_cookie(
        auth.SESSION_COOKIE, auth.make_session_cookie(),
        max_age=auth.SESSION_MAX_AGE, httponly=True, samesite="strict",
    )
    return resp


@app.post("/logout")
def logout():
    resp = RedirectResponse(url="/", status_code=303)
    resp.delete_cookie(auth.SESSION_COOKIE)
    return resp


@app.get("/config")
def config_page(request: Request):
    if not _page_authenticated(request):
        return RedirectResponse(url="/login", status_code=303)
    return templates.TemplateResponse(request, "config.html", {
        "active": "config",
        "authenticated": True,
    })


@app.get("/partials/config-hosts")
def partial_config_hosts(request: Request):
    if not _page_authenticated(request):
        return RedirectResponse(url="/login", status_code=303)
    rows, error = _fetch(tb.get_hosts)
    return templates.TemplateResponse(
        request, "partials/config-hosts.html", {"rows": rows, "error": error}
    )


@app.post("/api/hosts/{name}/mail")
def api_set_host_mail(request: Request, name: str, enabled: bool = Form(...)):
    if not _page_authenticated(request):
        return JSONResponse({"error": "not authenticated"}, status_code=401)
    try:
        tb.set_host_mail(name, enabled)
    except tb.TourbillonError as e:
        return JSONResponse({"error": str(e)}, status_code=502)
    rows, error = _fetch(tb.get_hosts)
    return templates.TemplateResponse(
        request, "partials/config-hosts.html", {"rows": rows, "error": error}
    )


@app.get("/partials/config-repos")
def partial_config_repos(request: Request):
    if not _page_authenticated(request):
        return RedirectResponse(url="/login", status_code=303)
    return templates.TemplateResponse(request, "partials/config-repos.html", {})


@app.post("/api/repos/discover")
def api_repos_discover(request: Request):
    if not _page_authenticated(request):
        return JSONResponse({"error": "not authenticated"}, status_code=401)
    try:
        result = tb.discover_repos()
    except tb.TourbillonError as e:
        return templates.TemplateResponse(
            request, "partials/config-repos.html", {"discover_error": str(e)}
        )
    return templates.TemplateResponse(
        request, "partials/config-repos.html", {"discover_result": result}
    )


@app.post("/api/repos/add")
def api_repos_add(request: Request, slug: str = Form(...), clone_url: str = Form(...)):
    if not _page_authenticated(request):
        return JSONResponse({"error": "not authenticated"}, status_code=401)
    try:
        message = tb.add_repo(slug.strip(), clone_url.strip())
    except tb.TourbillonError as e:
        return templates.TemplateResponse(
            request, "partials/config-repos.html", {"add_error": str(e)}
        )
    return templates.TemplateResponse(
        request, "partials/config-repos.html", {"add_message": message}
    )


# ---------- Manual backups (see doc/ADR-010) ----------
# Same auth gate as every other write route. Routes only *queue* work --
# tourbillon-requests.service runs it, outside this (NoNewPrivileges)
# process. The per-host cell and repo-sync block poll while a request is
# active and stop on their own once it finishes.

ACTIVE_STATES = ("queued", "waiting", "running")


def _render_backup_cell(request: Request, name: str, st, error=None, polling=False):
    active = bool(st and st.get("status") in ACTIVE_STATES)
    resp = templates.TemplateResponse(request, "partials/host-backup.html", {
        "name": name, "st": st, "active": active, "error": error,
    })
    if polling and not active:
        # Just finished -- tell the snapshots panel to refresh itself.
        resp.headers["HX-Trigger"] = "snapshots-changed"
    return resp


@app.post("/api/hosts/{name}/backup")
def api_host_backup(request: Request, name: str, label: str = Form("")):
    if not _page_authenticated(request):
        return JSONResponse({"error": "not authenticated"}, status_code=401)
    try:
        st = tb.request_host_backup(name, label.strip())
    except tb.TourbillonError as e:
        return _render_backup_cell(request, name, None, error=str(e))
    return _render_backup_cell(request, name, st)


@app.get("/partials/host-backup/{name}")
def partial_host_backup(request: Request, name: str, polling: bool = False):
    if not _page_authenticated(request):
        return RedirectResponse(url="/login", status_code=303)
    st, error = _fetch(lambda: tb.get_request_status("host", name))
    return _render_backup_cell(request, name, st, error=error, polling=polling)


@app.get("/partials/config-snapshots")
def partial_config_snapshots(request: Request):
    if not _page_authenticated(request):
        return RedirectResponse(url="/login", status_code=303)
    rows, error = _fetch(tb.get_manual_snapshots)
    return templates.TemplateResponse(
        request, "partials/config-snapshots.html", {"rows": rows, "error": error}
    )


@app.post("/api/hosts/{name}/snapshots/{snapshot}/delete")
def api_delete_snapshot(request: Request, name: str, snapshot: str):
    if not _page_authenticated(request):
        return JSONResponse({"error": "not authenticated"}, status_code=401)
    delete_error = None
    try:
        tb.delete_manual_snapshot(name, snapshot)
    except tb.TourbillonError as e:
        delete_error = str(e)
    rows, error = _fetch(tb.get_manual_snapshots)
    return templates.TemplateResponse(request, "partials/config-snapshots.html", {
        "rows": rows, "error": error, "delete_error": delete_error,
    })


@app.get("/partials/backup-all")
def partial_backup_all(request: Request):
    if not _page_authenticated(request):
        return RedirectResponse(url="/login", status_code=303)
    return templates.TemplateResponse(request, "partials/backup-all.html", {})


@app.post("/api/backup-all")
def api_backup_all(request: Request):
    if not _page_authenticated(request):
        return JSONResponse({"error": "not authenticated"}, status_code=401)
    try:
        result = tb.request_backup_all()
    except tb.TourbillonError as e:
        return templates.TemplateResponse(request, "partials/backup-all.html", {"error": str(e)})
    resp = templates.TemplateResponse(request, "partials/backup-all.html", {"result": result})
    # Hosts table and repo-sync block re-render so their cells start polling.
    resp.headers["HX-Trigger"] = "backups-queued"
    return resp


def _render_repo_sync(request: Request, st, error=None):
    slugs = [r["slug"] for r in (_fetch(tb.get_repos)[0] or [])]
    return templates.TemplateResponse(request, "partials/repo-sync.html", {
        "st": st, "error": error, "slugs": sorted(slugs),
        "active": bool(st and st.get("status") in ACTIVE_STATES),
    })


@app.get("/partials/repo-sync")
def partial_repo_sync(request: Request):
    if not _page_authenticated(request):
        return RedirectResponse(url="/login", status_code=303)
    st, error = _fetch(tb.get_latest_repos_request)
    return _render_repo_sync(request, st, error)


@app.post("/api/repos/sync")
def api_repos_sync(request: Request, slug: str = Form("")):
    if not _page_authenticated(request):
        return JSONResponse({"error": "not authenticated"}, status_code=401)
    try:
        st = tb.request_repos_sync(slug.strip() or None)
    except tb.TourbillonError as e:
        return _render_repo_sync(request, None, str(e))
    return _render_repo_sync(request, st)
