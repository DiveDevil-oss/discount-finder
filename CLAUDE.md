# Discount Finder

Web app (FastAPI) that collects verified discount codes from public voucher sites. Countries: UK, Poland, Netherlands, US, Canada, Sweden.

- Run: `.venv\Scripts\python -m uvicorn app.main:app --port 8642` → http://localhost:8642. Tests: `.venv\Scripts\python -m unittest` (petrol, gigs, games and limits).
- `app/main.py`: app, scraping, dedupe. `app/retailers.py`: shop lists (restart server after changing it).
- `app/fuel.py`, `app/static/petrol.*`: cheapest petrol page. UK = gov Fuel Finder CSV, NL = ANWB (unofficial, may change), CA = Quebec only. Location goes in POST bodies and is never stored.
- `app/limits.py`: traffic limits for visitors from the internet (Tailscale Funnel or a Cloudflare Tunnel), who need no login. Opening the codes page asks for about 60 shops, so keep `codes` above that.
- Links in the pages stay relative: Inferni Fleet Manager shows them at `/finder/` and sends the person's Discord ID in `X-Inferni-User` (limits count by it).
- `app/gigs.py`, `app/static/gigs.*`: gigs, UK, free first. Eventbrite (town pages, then each event's page); its terms don't allow this, the owner chose to keep it at home and on Tailscale only. Never ask it for visitors from the internet (`request.state.public`).
- `app/gig_sites.py`: the other gig sites (Going Out Out, The Flash, GigXchange's open mic list, CC BY 4.0: keep the credit) and merging doubles. Don't add Lemonrock, Folk and Honey, Skiddle, Ents24 or GigPig: they block bots or forbid copying. GigXchange's live gigs have no prices.
- `app/games.py`, `app/static/games.*`: free games and codes. GamerPower's API wants a visible link to GamerPower.com: keep it. Never redeem a code to test it; one-key-per-person giveaways are only linked. Each source is asked once an hour at most.
- `.env`: Discord OAuth2 (client ID/secret), `PUBLIC_URL`, `DISCORD_AUTH` (`off` = no login, `app/limits.py` guards it). Needs HTTPS when online.
- Made to be shared: no addresses, PC names or personal details here. The owner's deploy script is in the private Inferni Home project.
- Results cached 30 min. Scrapers break when a site's layout changes.
- Bump `?v=` (now 19) in the page when changing JS/CSS.
- Layout must use full width on 2560 ultrawide (4 columns).
