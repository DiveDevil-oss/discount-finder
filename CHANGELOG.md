# Changelog

The newest version is at the top. Each version is a git tag.

## 1.2.0 (2026-12-17)

- Cheap gigs page (`/gigs`): free and cheap live music near a UK postcode, town or your own location, with the price and, when the listing says so, the age limit
- 18+ gigs are hidden unless you untick the box. A free carer ticket doesn't make a gig count as free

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
