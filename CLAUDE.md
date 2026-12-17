# Discount Finder

Web app (FastAPI) that collects verified discount codes from public voucher sites. Countries: UK, Poland, Netherlands, US, Canada.

- Run: `.venv\Scripts\python -m uvicorn app.main:app --port 8642` → http://localhost:8642. Tests: `.venv\Scripts\python -m unittest` (petrol and gigs).
- `app/main.py`: app, scraping, dedupe. `app/retailers.py`: shop lists (restart server after changing it).
- `app/fuel.py`, `app/static/petrol.*`: cheapest petrol page. UK = gov Fuel Finder CSV, NL = ANWB (unofficial, may change), CA = Quebec only. Location goes in POST bodies and is never stored.
- `app/gigs.py`, `app/static/gigs.*`: free gigs only, UK, Eventbrite only (town pages, then each event's page for the age limit). Its terms don't allow this; the owner chose to keep it, so an official API is better later. Skiddle has a bot check: don't scrape it.
- `.env`: Discord OAuth2 (client ID/secret), `PUBLIC_URL`, `DISCORD_AUTH` (`off` = no login, local only). Needs HTTPS when online.
- Made to be shared: no addresses, PC names or personal details here. The owner's deploy script is in the private Inferni Home project.
- Results cached 30 min. Scrapers break when a site's layout changes.
- Bump `?v=` (now 13) in the page when changing JS/CSS.
- Layout must use full width on 2560 ultrawide (4 columns).
