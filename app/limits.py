"""Low traffic limits for visitors from the internet. The home network and the owner's Tailscale devices have none.

Counts are kept in memory for the running hour only; addresses are never written down.
"""

import ipaddress
import re
import time

from fastapi import Request
from fastapi.responses import JSONResponse

HOUR = 3600
MAX_BODY = 10_000  # bytes; a search is far smaller
# requests an hour: (one visitor, everyone from the internet together)
LIMITS = {"all": (400, 3000),    # everything, pages and pictures too
          "codes": (150, 1000),  # one shop each; opening the codes page asks for about 60
          "search": (10, 60)}    # petrol and gigs: these ask other sites the most
TAILNET = ipaddress.ip_network("100.64.0.0/10"), ipaddress.ip_network("fd7a:115c:a1e0::/48")


def visitor(request: Request) -> str | None:
    """Who is asking from the internet, or None for someone at home or on the owner's Tailscale.

    Tailscale passes the real address on in X-Forwarded-For and marks visitors from the internet (Funnel).
    The last address is the one Tailscale added; anything before it could be made up.
    Everything through a Cloudflare Tunnel is from the internet too. Cloudflare sets CF-Connecting-IP itself; it is not
    believed on a Funnel request, where the visitor could have written it.
    A website in front of this one that checks its own logins says who is asking in X-Inferni-User (a Discord ID). Those
    count as internet visitors, each by their own ID. The header only ever adds limits, and it is not believed on a
    Funnel or tunnel request.
    """
    funnel = "tailscale-funnel-request" in request.headers
    tunnel = not funnel and ("cf-connecting-ip" in request.headers or "cf-ray" in request.headers)
    public = funnel or tunnel
    if not public and "x-inferni-user" in request.headers:
        user = request.headers["x-inferni-user"]
        return f"user {user}" if re.fullmatch(r"[0-9]{15,22}", user) else "unknown"
    told = request.headers.get("cf-connecting-ip" if tunnel else "x-forwarded-for", "").split(",")[-1].strip()
    try:
        address = ipaddress.ip_address(told or (request.client.host if request.client else ""))
    except ValueError:
        return "unknown"
    address = getattr(address, "ipv4_mapped", None) or address
    if not public and (address.is_private or address.is_loopback or any(address in net for net in TAILNET)):
        return None
    if address.version == 6:  # one home has a whole /64
        return str(ipaddress.ip_network((address, 64), strict=False))
    return str(address)


class Counter:
    def __init__(self, limits=None, clock=time.time):
        self.limits, self.clock = limits or LIMITS, clock
        self.hour, self.seen = None, {}

    def allows(self, who: str, kinds: list[str]) -> bool:
        """Count this request, unless it is over a limit."""
        hour = int(self.clock() // HOUR)
        if hour != self.hour:
            self.hour, self.seen = hour, {}
        for kind in kinds:
            one, everyone = self.limits[kind]
            if self.seen.get((kind, who), 0) >= one or self.seen.get((kind, None), 0) >= everyone:
                return False
        for kind in kinds:
            for key in ((kind, who), (kind, None)):
                self.seen[key] = self.seen.get(key, 0) + 1
        return True

    def wait(self) -> int:
        return HOUR - int(self.clock() % HOUR)


counter = Counter()


async def limit_traffic(request: Request, call_next):
    """Middleware: refuse visitors from the internet who ask too much."""
    who = visitor(request)
    request.state.public = who is not None
    if who is None:
        return await call_next(request)
    path = request.url.path
    kinds = ["all"]
    if path.startswith("/api/offers/"):
        kinds.append("codes")
    elif path in ("/api/fuel", "/api/gigs"):
        kinds.append("search")
    if not counter.allows(who, kinds):
        wait = counter.wait()
        return JSONResponse({"detail": f"That's the limit for now. Try again in {(wait + 59) // 60} minutes."},
                            status_code=429, headers={"Retry-After": str(wait)})
    if request.method not in ("GET", "HEAD"):
        size = request.headers.get("content-length", "")
        if not (size.isascii() and size.isdigit() and int(size) <= MAX_BODY):
            return JSONResponse({"detail": "That's too much text."}, status_code=413)
    return await call_next(request)
