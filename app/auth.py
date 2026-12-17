"""Discord login: only members of one Discord server (optionally with a given role) may use the app.

Settings come from environment variables or a .env file next to README.md:

    DISCORD_CLIENT_ID      from the Discord Developer Portal (OAuth2 page)
    DISCORD_CLIENT_SECRET  same page; keep it secret
    DISCORD_GUILD_ID       your server's ID (right-click the server > Copy Server ID)
    DISCORD_ROLE_IDS       optional, comma-separated: members need one of these roles
    PUBLIC_URL             the address people open, e.g. https://deals.example.com (default http://localhost:8642)
    SESSION_SECRET         a long random string that signs the login cookie
    DISCORD_AUTH=off       turns login off (only for running it on your own PC)
"""

import os
import secrets
import time
from pathlib import Path
from urllib.parse import urlencode

import httpx
from fastapi import APIRouter, Request
from fastapi.responses import FileResponse, JSONResponse, RedirectResponse

API = "https://discord.com/api/v10"
SESSION_DAYS = 3  # after this, people sign in again, so anyone who left the server loses access
STATIC = Path(__file__).parent / "static"


def _load_env_file() -> None:
    env = Path(__file__).parent.parent / ".env"
    if not env.exists():
        return
    for line in env.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            key, value = line.split("=", 1)
            os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


_load_env_file()

ENABLED = os.environ.get("DISCORD_AUTH", "on").lower() not in ("off", "0", "false", "no")
CLIENT_ID = os.environ.get("DISCORD_CLIENT_ID", "")
CLIENT_SECRET = os.environ.get("DISCORD_CLIENT_SECRET", "")
GUILD_ID = os.environ.get("DISCORD_GUILD_ID", "")
ROLE_IDS = {r.strip() for r in os.environ.get("DISCORD_ROLE_IDS", "").split(",") if r.strip()}
PUBLIC_URL = os.environ.get("PUBLIC_URL", "http://localhost:8642").rstrip("/")
REDIRECT_URI = f"{PUBLIC_URL}/auth/callback"
SESSION_SECRET = os.environ.get("SESSION_SECRET") or secrets.token_urlsafe(32)  # random: logins reset on restart
HTTPS = PUBLIC_URL.startswith("https://")
CONFIGURED = bool(CLIENT_ID and CLIENT_SECRET and GUILD_ID)

# Paths anyone may open without signing in.
PUBLIC_PATHS = ("/login", "/auth/", "/static/")

router = APIRouter()


def current_user(request: Request) -> dict | None:
    user = request.session.get("user")
    if user and time.time() - user.get("at", 0) < SESSION_DAYS * 86400:
        return user
    return None


async def require_login(request: Request, call_next):
    """Middleware: send visitors who are not signed in to the login page."""
    path = request.url.path
    if not ENABLED or path.startswith(PUBLIC_PATHS) or current_user(request):
        return await call_next(request)
    if path.startswith("/api/"):
        return JSONResponse({"detail": "Sign in with Discord first"}, status_code=401)
    return RedirectResponse("/login")


def _login_error(reason: str) -> RedirectResponse:
    return RedirectResponse(f"/login?{urlencode({'error': reason})}")


@router.get("/login")
async def login_page(request: Request):
    if not ENABLED or current_user(request):
        return RedirectResponse("/")
    return FileResponse(STATIC / "login.html")


@router.get("/auth/discord")
async def start_login(request: Request):
    if not CONFIGURED:
        return _login_error("setup")
    state = secrets.token_urlsafe(24)
    request.session["oauth_state"] = state
    query = urlencode({
        "client_id": CLIENT_ID,
        "redirect_uri": REDIRECT_URI,
        "response_type": "code",
        "scope": "identify guilds.members.read",
        "state": state,
        "prompt": "none",  # skip Discord's consent screen for people who already agreed once
    })
    return RedirectResponse(f"https://discord.com/oauth2/authorize?{query}")


@router.get("/auth/callback")
async def finish_login(request: Request, code: str = "", state: str = "", error: str = ""):
    expected = request.session.pop("oauth_state", None)
    if error:
        return _login_error("cancelled")
    if not code or not expected or not secrets.compare_digest(state, expected):
        return _login_error("expired")

    async with httpx.AsyncClient(timeout=15) as client:
        token = await client.post(f"{API}/oauth2/token", auth=(CLIENT_ID, CLIENT_SECRET), data={
            "grant_type": "authorization_code", "code": code, "redirect_uri": REDIRECT_URI})
        if token.status_code != 200:
            return _login_error("discord")
        access = token.json()["access_token"]
        member = await client.get(f"{API}/users/@me/guilds/{GUILD_ID}/member",
                                  headers={"Authorization": f"Bearer {access}"})
        # The token is only needed for this one check; drop it so it never sits in a cookie.
        await client.post(f"{API}/oauth2/token/revoke", auth=(CLIENT_ID, CLIENT_SECRET),
                          data={"token": access, "token_type_hint": "access_token"})

    if member.status_code in (403, 404):
        return _login_error("not-member")
    if member.status_code != 200:
        return _login_error("discord")
    data = member.json()
    if ROLE_IDS and not ROLE_IDS & set(data.get("roles", [])):
        return _login_error("no-role")

    u = data["user"]
    avatar = (f"https://cdn.discordapp.com/avatars/{u['id']}/{u['avatar']}.png?size=64"
              if u.get("avatar") else None)
    request.session["user"] = {
        "id": u["id"],
        "name": data.get("nick") or u.get("global_name") or u["username"],
        "avatar": avatar,
        "at": int(time.time()),
    }
    return RedirectResponse("/")


@router.get("/auth/logout")
async def logout(request: Request):
    request.session.clear()
    return RedirectResponse("/login")


@router.get("/api/me")
async def me(request: Request):
    if not ENABLED:
        return {"auth": False}
    return {"auth": True, "user": current_user(request)}
