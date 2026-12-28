# Changelog

The newest version is at the top. Each version is a git tag.

## 1.10.0 (2026-12-29)

- Free games: every giveaway and code says what is known about its region: locked, not stated, or tested with an Asia account only (HoYoverse codes)

## 1.9.0 (2026-12-23)

- Works under a folder of another website, e.g. /finder/: all links are relative
- A website in front that checks its own logins can say who is asking (X-Inferni-User): the hourly limits then count by person

## 1.8.1 (2026-12-23)

- Works behind a Cloudflare Tunnel too: its visitors get the same limits an hour as those from Tailscale Funnel, each by their own address

## 1.8.0 (2026-12-23)

- Sweden: 55 shops, with codes from Cuponation and Picodi

## 1.7.0 (2026-12-22)

- Canada: second source, Picodi, for 15 shops
- Canada: Uber Eats added

## 1.6.0 (2026-12-22)

- New page Free games: free games, items and early access from GamerPower, and codes for Genshin Impact, Honkai: Star Rail and Zenless Zone Zero. Codes for everyone can be copied; giveaways with a key per person are only linked. No code is redeemed to test it

## 1.5.1 (2026-12-17)

- Gigs page: visitors from the internet don't get Eventbrite gigs, only the other three sites. At home and on Tailscale nothing changes

## 1.5.0 (2026-12-17)

- Can be open to the internet without a login: low limits an hour for each visitor and for everyone together (`app/limits.py`). The home network and Tailscale have no limit
- Visitors from the internet can't force a fresh look at a shop. Search engines are asked to stay out, and the API's own help pages are off

## 1.4.0 (2026-12-17)

- Gigs page: paid gigs are back, with free ones first
- Three more places to find gigs: Going Out Out and The Flash (south coast pubs), and open mic nights all over the UK from GigXchange's open list
- The same gig on two sites is shown once. Gigs without a listed price say so

## 1.3.0 (2026-12-17)

- Free gigs page (`/gigs`): free live music near a UK postcode, town or your own location, with the age limit when the listing says so. 18+ gigs are hidden unless you untick the box

## 1.2.1 (2026-12-17)

- Cheap gigs page removed: Eventbrite's terms don't allow reading its pages this way. It may come back with an official API

## 1.2.0 (2026-12-17)

- Cheap gigs page (`/gigs`), removed again in 1.2.1

## 1.1.2 (2026-12-17)

- Ready to share: the owner's deploy files are gone, README for new users, MIT licence

## 1.1.1 (2026-12-17)

- Number plate lookup removed from the petrol page: set the fuel and consumption by hand

## 1.1.0 (2026-12-17)

- Cheapest petrol page (`/petrol`): stations near a postcode, town or your own location, cheapest first with the drive counted
- Works for the UK, the Netherlands and Quebec. Poland, the US and the rest of Canada have no free price list
- Number plate lookup fills in fuel and consumption: the Netherlands now, the UK once `DVLA_API_KEY` is in `.env`

## 1.0.1 (2026-12-16)

- Can be run by Inferni App Manager

## 1.0.0 (2026-12-15)

- Server start file (`serve.py`): starts without a window, small log
- Five countries: UK, Poland, Netherlands, United States, Canada
- Only verified codes, with a switch to show deals too
- Filters for delivery, money off and free gifts; Food & Drink tab; Amazon
- Full width on ultrawide screens, shop sidebar
- Discord sign-in for server members
