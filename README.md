# Inferni Discount Finder

Version: 1.10.0

A small web app that collects **verified** discount codes for popular retailers from public voucher sites
and shows them in one place. Pick a country in the header:

- **United Kingdom**: VoucherCodes, HotUKDeals and MyVoucherCodes
- **Poland**: Pepper.pl
- **Netherlands**: Kortingscode.nl
- **United States**: CouponFollow and Coupons.com
- **Canada**: CouponFollow and Picodi
- **Sweden**: Cuponation and Picodi

- Keep a list of shops on each tab (saved in your browser); each tile shows its verified-code count.
- Only codes a source marks as verified are shown. Turn on **Show deals too** to also list offers that need no code.
- Codes that a source publishes in its page are shown with a **Copy** button.
- Codes a source hides behind a "reveal" button link to that source's page.
- Filter codes by benefit: **Delivery**, **£ off**, **% off**, **Free gifts & extras**.
- Results are cached for 30 minutes; **Refresh** fetches again.

62 UK shops across two tabs:
**Shopping** (Amazon, Boots, ASOS, John Lewis, Currys, Argos and more) and
**Food & Drink** (Deliveroo, Just Eat, Uber Eats, Domino's, Nando's, HelloFresh, Tesco, Ocado and more).
Add more in `app/retailers.py` (one line per shop, in the SHOPPING or FOOD list).

## Cheapest petrol

`/petrol` finds the cheapest fuel near you, counting the cost of driving there. United Kingdom (the government's
Fuel Finder prices), Netherlands (ANWB, unofficial) and Quebec in Canada. Your location is never stored.

## Gigs

`/gigs` finds live music near you in the United Kingdom, free ones first. It reads Eventbrite's public pages, Going Out
Out and The Flash (pubs on the south coast), and open mic nights from
[GigXchange's open list](https://huggingface.co/datasets/gigxchange/uk-open-mic-directory) (CC BY 4.0). Only town names
are sent to these sites, and your location is never stored. Eventbrite's terms don't allow automated reading of its
pages, so visitors from the internet never get its gigs, and using it at home is your own choice.

## Free games

`/games` lists free games, items and early access from [GamerPower](https://www.gamerpower.com) and public codes for
HoYoverse games from [hoyo-codes](https://github.com/seriaati/hoyo-codes). Codes are never redeemed to test them, and
giveaways that hand out one key per person are only linked.

## Run

You need [Python](https://www.python.org/downloads/) 3.11 or newer.

```powershell
Copy-Item .env.example .env
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
.venv\Scripts\python -m uvicorn app.main:app --port 8642
```

In `.env`, set `DISCORD_AUTH=off` to use it on your own PC without signing in (or set up Discord sign-in, below).
Then open http://localhost:8642.

To run it on a server with a small log file: `.venv\Scripts\python serve.py <address> <port>`.
Without sign-in, only do that on a network you trust.

## Discord sign-in

Only members of your Discord server can use the app. Set it up once:

1. Go to https://discord.com/developers/applications, click **New Application** and name it (e.g. Discount Finder).
2. On the **OAuth2** page, copy the **Client ID**, click **Reset Secret** and copy the **Client Secret**.
3. Still on **OAuth2**, under **Redirects**, add `<PUBLIC_URL>/auth/callback`,
   for example `http://localhost:8642/auth/callback` for testing and `https://your-domain/auth/callback` once it is online.
4. In Discord, turn on **Settings > Advanced > Developer Mode**, then right-click your server and **Copy Server ID**.
   To limit it to a role, right-click the role in **Server Settings > Roles** and **Copy Role ID**.
5. Copy `.env.example` to `.env` and fill it in.

No bot is needed: the app asks Discord, at sign-in, whether that account is on the server (and has the role).
People stay signed in for 3 days, then sign in again, so anyone who leaves the server loses access.
Put the app behind **HTTPS** when it is online (set `PUBLIC_URL` to the `https://` address), so the login cookie is protected.

### Online without a login

Set `DISCORD_AUTH=off` and open it with [Tailscale Funnel](https://tailscale.com/docs/features/tailscale-funnel) or a
[Cloudflare Tunnel](https://developers.cloudflare.com/cloudflare-one/networks/connectors/cloudflare-tunnel/). Visitors from the
internet get low limits an hour, set in `app/limits.py`; the home network and your own Tailscale devices have none.
Behind another proxy, check first that it puts the visitor's real address last in `X-Forwarded-For`.

## Please be fair to the sites

It reads public pages, keeps results for 30 minutes and links back to the source. The sites did not make or approve
this app; check their terms before you run it for other people.

## How it works

| Source | What it reads |
|---|---|
| VoucherCodes | The page's Nuxt data payload, which includes codes |
| MyVoucherCodes | Offer cards in the HTML; used for deals only, as it does not mark codes as verified |
| HotUKDeals | Offer cards in the HTML (codes are revealed on their site) |

The scrapers depend on each site's page layout, so a site redesign can break one source;
the app shows which sources failed.

## Licence
MIT, see [LICENSE](LICENSE). Use it, change it and share it.
