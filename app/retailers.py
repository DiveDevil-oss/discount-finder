"""Catalogue of supported shops (UK, Poland, Netherlands, US, Canada, Sweden) and their page name on each voucher site.

One line per shop:
    (id, name, website, category, vouchercodes, myvouchercodes, hotukdeals)
None means that voucher site is skipped for the shop. To add a shop, add a line
to SHOPPING or FOOD and check each page loads in a browser, e.g.
vouchercodes.co.uk/<name>, myvouchercodes.co.uk/<name>, hotukdeals.com/vouchers/<name>.
"""

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Retailer:
    id: str
    name: str
    website: str
    category: str
    slugs: dict[str, str | None] = field(default_factory=dict)
    section: str = "shopping"   # "shopping" or "food": the tab it appears on
    country: str = "uk"         # "uk", "pl", "nl", "us", "ca" or "se": the country drop-down


# fmt: off
SHOPPING = [
    ("amazon", "Amazon", "https://www.amazon.co.uk", "Marketplace", "amazon.co.uk", None, "amazon-uk"),
    ("boots", "Boots", "https://www.boots.com", "Health & Beauty", "boots.com", "boots", "boots.com"),
    ("superdrug", "Superdrug", "https://www.superdrug.com", "Health & Beauty", "superdrug.com", "superdrug", "superdrug.com"),
    ("lookfantastic", "Lookfantastic", "https://www.lookfantastic.com", "Health & Beauty", "lookfantastic.com", "lookfantastic", "lookfantastic.com"),
    ("thebodyshop", "The Body Shop", "https://www.thebodyshop.com/en-gb", "Health & Beauty", "thebodyshop.com", None, "thebodyshop.com"),
    ("tkmaxx", "TK Maxx", "https://www.tkmaxx.com/uk/en/", "Fashion", "tkmaxx.com", "tk-maxx", "tkmaxx.com"),
    ("asos", "ASOS", "https://www.asos.com", "Fashion", "asos.com", None, "asos.com"),
    ("next", "Next", "https://www.next.co.uk", "Fashion", "next.co.uk", "next", "next.co.uk"),
    ("hm", "H&M", "https://www2.hm.com/en_gb/", "Fashion", "hm.com", None, "hm.com"),
    ("newlook", "New Look", "https://www.newlook.com/uk", "Fashion", "newlook.com", "new-look", "newlook.com"),
    ("matalan", "Matalan", "https://www.matalan.co.uk", "Fashion", "matalan.co.uk", "matalan", "matalan.co.uk"),
    ("pandora", "Pandora", "https://uk.pandora.net", "Fashion", "pandora.net", None, "pandora.net"),
    ("jdsports", "JD Sports", "https://www.jdsports.co.uk", "Sports", "jdsports.co.uk", "jd-sports", "jdsports.co.uk"),
    ("sportsdirect", "Sports Direct", "https://www.sportsdirect.com", "Sports", "sportsdirect.com", "sports-direct", "sportsdirect.com"),
    ("adidas", "Adidas", "https://www.adidas.co.uk", "Sports", "adidas.co.uk", "adidas", None),
    ("marksandspencer", "Marks & Spencer", "https://www.marksandspencer.com", "Department Stores", "marksandspencer.com", "marks-and-spencer", "marksandspencer.com"),
    ("johnlewis", "John Lewis", "https://www.johnlewis.com", "Department Stores", "johnlewis.com", None, "johnlewis.com"),
    ("debenhams", "Debenhams", "https://www.debenhams.com", "Department Stores", "debenhams.com", None, "debenhams.com"),
    ("very", "Very", "https://www.very.co.uk", "Department Stores", "very.co.uk", None, "very.co.uk"),
    ("argos", "Argos", "https://www.argos.co.uk", "Electricals & Home", "argos.co.uk", "argos", None),
    ("currys", "Currys", "https://www.currys.co.uk", "Electricals & Home", "currys.co.uk", "currys", "currys.co.uk"),
    ("ao", "AO", "https://ao.com", "Electricals & Home", "ao.com", "ao", "ao.com"),
    ("dunelm", "Dunelm", "https://www.dunelm.com", "Electricals & Home", "dunelm.com", None, "dunelm.com"),
    ("bandq", "B&Q", "https://www.diy.com", "Electricals & Home", "diy.com", None, "diy.com"),
    ("halfords", "Halfords", "https://www.halfords.com", "Electricals & Home", "halfords.com", None, "halfords.com"),
    ("waterstones", "Waterstones", "https://www.waterstones.com", "Books & Toys", "waterstones.com", "waterstones", "waterstones.com"),
    ("lego", "LEGO", "https://www.lego.com/en-gb", "Books & Toys", "lego.com", None, "lego.com"),
]

FOOD = [
    ("tesco", "Tesco", "https://www.tesco.com", "Groceries", "tesco.com", "tesco", "tesco.com"),
    ("sainsburys", "Sainsbury's", "https://www.sainsburys.co.uk", "Groceries", "sainsburys.co.uk", "sainsburys", "sainsburys.co.uk"),
    ("deliveroo", "Deliveroo", "https://deliveroo.co.uk", "Takeaway & Delivery", "deliveroo.co.uk", None, "deliveroo.co.uk"),
    ("justeat", "Just Eat", "https://www.just-eat.co.uk", "Takeaway & Delivery", "just-eat.co.uk", "just-eat", "just-eat.co.uk"),
    ("ubereats", "Uber Eats", "https://www.ubereats.com/gb", "Takeaway & Delivery", "ubereats.com", None, "ubereats.com"),
    ("dominos", "Domino's", "https://www.dominos.co.uk", "Takeaway & Delivery", None, None, "dominos.co.uk"),
    ("pizzahut", "Pizza Hut", "https://www.pizzahut.co.uk", "Takeaway & Delivery", "pizzahut.co.uk", "pizza-hut-delivery", "pizzahut.co.uk"),
    ("papajohns", "Papa John's", "https://www.papajohns.co.uk", "Takeaway & Delivery", "papajohns.co.uk", "papa-johns", "papajohns.co.uk"),
    ("kfc", "KFC", "https://www.kfc.co.uk", "Takeaway & Delivery", "kfc.co.uk", "kfc", "kfc.co.uk"),
    ("mcdonalds", "McDonald's", "https://www.mcdonalds.com/gb/en-gb.html", "Takeaway & Delivery", "mcdonalds.co.uk", "mcdonalds", "mcdonalds.co.uk"),
    ("burgerking", "Burger King", "https://www.burgerking.co.uk", "Takeaway & Delivery", "burgerking.co.uk", None, "burgerking.co.uk"),
    ("fiveguys", "Five Guys", "https://fiveguys.co.uk", "Takeaway & Delivery", "fiveguys.co.uk", None, "fiveguys.co.uk"),
    ("greggs", "Greggs", "https://www.greggs.co.uk", "Takeaway & Delivery", "greggs.co.uk", None, "greggs.co.uk"),
    ("nandos", "Nando's", "https://www.nandos.co.uk", "Restaurants", "nandos.co.uk", "nandos", "nandos.co.uk"),
    ("pizzaexpress", "Pizza Express", "https://www.pizzaexpress.com", "Restaurants", "pizzaexpress.com", None, "pizzaexpress.com"),
    ("wagamama", "Wagamama", "https://www.wagamama.com", "Restaurants", "wagamama.com", "wagamama", "wagamama.com"),
    ("zizzi", "Zizzi", "https://www.zizzi.co.uk", "Restaurants", "zizzi.co.uk", "zizzi", "zizzi.co.uk"),
    ("prezzo", "Prezzo", "https://www.prezzo.co.uk", "Restaurants", None, "prezzo", None),
    ("tobycarvery", "Toby Carvery", "https://www.tobycarvery.co.uk", "Restaurants", None, "toby-carvery", None),
    ("frankieandbennys", "Frankie & Benny's", "https://www.frankieandbennys.com", "Restaurants", "frankieandbennys.com", None, "frankieandbennys.com"),
    ("tgifridays", "TGI Fridays", "https://www.tgifridays.co.uk", "Restaurants", "tgifridays.co.uk", None, "tgifridays.co.uk"),
    ("bellaitalia", "Bella Italia", "https://www.bellaitalia.co.uk", "Restaurants", "bellaitalia.co.uk", None, None),
    ("hellofresh", "HelloFresh", "https://www.hellofresh.co.uk", "Meal Kits", "hellofresh.co.uk", "hello-fresh", "hellofresh.co.uk"),
    ("gousto", "Gousto", "https://www.gousto.co.uk", "Meal Kits", "gousto.co.uk", "gousto", "gousto.co.uk"),
    ("ocado", "Ocado", "https://www.ocado.com", "Groceries", "ocado.com", "ocado", "ocado.com"),
    ("asda", "Asda", "https://www.asda.com", "Groceries", "asda.com", "asda", None),
    ("morrisons", "Morrisons", "https://groceries.morrisons.com", "Groceries", "morrisons.com", "morrisons", None),
    ("waitrose", "Waitrose", "https://www.waitrose.com", "Groceries", "waitrose.com", "waitrose", None),
    ("iceland", "Iceland", "https://www.iceland.co.uk", "Groceries", "iceland.co.uk", None, None),
    ("costa", "Costa", "https://www.costa.co.uk", "Coffee, Treats & Wine", "costa.co.uk", None, "costa.co.uk"),
    ("starbucks", "Starbucks", "https://www.starbucks.co.uk", "Coffee, Treats & Wine", "starbucks.co.uk", None, None),
    ("hotelchocolat", "Hotel Chocolat", "https://www.hotelchocolat.com/uk", "Coffee, Treats & Wine", "hotelchocolat.com", None, "hotelchocolat.com"),
    ("thorntons", "Thorntons", "https://www.thorntons.co.uk", "Coffee, Treats & Wine", "thorntons.co.uk", "thorntons", "thorntons.co.uk"),
    ("virginwines", "Virgin Wines", "https://www.virginwines.co.uk", "Coffee, Treats & Wine", "virginwines.co.uk", "virgin-wines", "virginwines.co.uk"),
    ("nakedwines", "Naked Wines", "https://www.nakedwines.co.uk", "Coffee, Treats & Wine", "nakedwines.co.uk", "naked-wines", None),
]
# fmt: on


# Poland: one voucher site, Pepper.pl (pepper.pl/kupony/<name>).
#    (id, name, website, category, pepperpl)
# fmt: off
PL_SHOPPING = [
    ("pl-allegro", "Allegro", "https://allegro.pl", "Marketplace", "allegro.pl"),
    ("pl-aliexpress", "AliExpress", "https://pl.aliexpress.com", "Marketplace", "aliexpress.com"),
    ("pl-temu", "Temu", "https://www.temu.com/pl", "Marketplace", "temu.com"),
    ("pl-notino", "Notino", "https://www.notino.pl", "Health & Beauty", "notino.pl"),
    ("pl-hebe", "Hebe", "https://www.hebe.pl", "Health & Beauty", "hebe.pl"),
    ("pl-douglas", "Douglas", "https://www.douglas.pl", "Health & Beauty", "douglas.pl"),
    ("pl-sephora", "Sephora", "https://www.sephora.pl", "Health & Beauty", "sephora.pl"),
    ("pl-zalando", "Zalando", "https://www.zalando.pl", "Fashion", "zalando.pl"),
    ("pl-reserved", "Reserved", "https://www.reserved.com/pl/pl/", "Fashion", "reserved.com"),
    ("pl-sinsay", "Sinsay", "https://www.sinsay.com/pl/pl/", "Fashion", "sin-say.com"),
    ("pl-hm", "H&M", "https://www2.hm.com/pl_pl/", "Fashion", "hm.com"),
    ("pl-answear", "Answear", "https://answear.com/k/ona", "Fashion", "answear.com"),
    ("pl-modivo", "Modivo", "https://modivo.pl", "Fashion", "modivo.pl"),
    ("pl-decathlon", "Decathlon", "https://www.decathlon.pl", "Sports", "decathlon.pl"),
    ("pl-mediaexpert", "Media Expert", "https://www.mediaexpert.pl", "Electricals & Home", "mediaexpert.pl"),
    ("pl-euro", "RTV Euro AGD", "https://www.euro.com.pl", "Electricals & Home", "euro.com.pl"),
    ("pl-xkom", "x-kom", "https://www.x-kom.pl", "Electricals & Home", "x-kom.pl"),
    ("pl-morele", "Morele", "https://www.morele.net", "Electricals & Home", "morele.net"),
    ("pl-ikea", "IKEA", "https://www.ikea.com/pl/pl/", "Electricals & Home", "ikea.com"),
    ("pl-empik", "Empik", "https://www.empik.com", "Books & Toys", "empik.com"),
]
PL_FOOD = [
    ("pl-pyszne", "Pyszne.pl (Just Eat)", "https://www.pyszne.pl", "Takeaway & Delivery", "pyszne.pl"),
    ("pl-glovo", "Glovo", "https://glovoapp.com/pl/", "Takeaway & Delivery", "glovoapp.com"),
    ("pl-wolt", "Wolt", "https://wolt.com/pl/pol", "Takeaway & Delivery", "wolt.com"),
    ("pl-ubereats", "Uber Eats", "https://www.ubereats.com/pl", "Takeaway & Delivery", "ubereats.com"),
    ("pl-mcdonalds", "McDonald's", "https://mcdonalds.pl", "Restaurants", "mcdonalds.pl"),
    ("pl-kfc", "KFC", "https://kfc.pl", "Restaurants", "kfc.pl"),
    ("pl-pizzahut", "Pizza Hut", "https://pizzahut.pl", "Restaurants", "pizzahut.pl"),
    ("pl-frisco", "Frisco", "https://www.frisco.pl", "Groceries", "frisco.pl"),
    ("pl-lidl", "Lidl", "https://www.lidl.pl", "Groceries", "lidl.pl"),
    ("pl-biedronka", "Biedronka", "https://www.biedronka.pl", "Groceries", "biedronka.pl"),
    ("pl-starbucks", "Starbucks", "https://www.starbucks.pl", "Coffee, Treats & Wine", "starbucks.pl"),
]

# United States: CouponFollow (couponfollow.com/site/<domain>) and
# Coupons.com (coupons.com/coupon-codes/<name>).
#    (id, name, website, category, couponfollow, couponscom)
US_SHOPPING = [
    ("us-amazon", "Amazon", "https://www.amazon.com", "Marketplace", "amazon.com", "amazon"),
    ("us-walmart", "Walmart", "https://www.walmart.com", "Marketplace", "walmart.com", "walmart"),
    ("us-target", "Target", "https://www.target.com", "Department Stores", "target.com", "target"),
    ("us-ebay", "eBay", "https://www.ebay.com", "Marketplace", "ebay.com", "ebay"),
    ("us-etsy", "Etsy", "https://www.etsy.com", "Marketplace", "etsy.com", "etsy"),
    ("us-temu", "Temu", "https://www.temu.com", "Marketplace", "temu.com", "temu"),
    ("us-macys", "Macy's", "https://www.macys.com", "Department Stores", "macys.com", "macys"),
    ("us-kohls", "Kohl's", "https://www.kohls.com", "Department Stores", "kohls.com", "kohls"),
    ("us-nordstrom", "Nordstrom", "https://www.nordstrom.com", "Department Stores", "nordstrom.com", "nordstrom"),
    ("us-sephora", "Sephora", "https://www.sephora.com", "Health & Beauty", "sephora.com", "sephora"),
    ("us-ulta", "Ulta Beauty", "https://www.ulta.com", "Health & Beauty", "ulta.com", "ulta"),
    ("us-oldnavy", "Old Navy", "https://oldnavy.gap.com", "Fashion", "oldnavy.com", "old-navy"),
    ("us-gap", "Gap", "https://www.gap.com", "Fashion", "gap.com", "gap"),
    ("us-nike", "Nike", "https://www.nike.com", "Sports", "nike.com", "nike"),
    ("us-adidas", "Adidas", "https://www.adidas.com/us", "Sports", "adidas.com", "adidas"),
    ("us-bestbuy", "Best Buy", "https://www.bestbuy.com", "Electricals & Home", "bestbuy.com", "best-buy"),
    ("us-homedepot", "The Home Depot", "https://www.homedepot.com", "Electricals & Home", "homedepot.com", "homedepot"),
    ("us-lowes", "Lowe's", "https://www.lowes.com", "Electricals & Home", "lowes.com", "lowes"),
    ("us-wayfair", "Wayfair", "https://www.wayfair.com", "Electricals & Home", "wayfair.com", "wayfair"),
    ("us-chewy", "Chewy", "https://www.chewy.com", "Pets", "chewy.com", "chewy"),
]
US_FOOD = [
    ("us-doordash", "DoorDash", "https://www.doordash.com", "Takeaway & Delivery", "doordash.com", "doordash"),
    ("us-ubereats", "Uber Eats", "https://www.ubereats.com/us", "Takeaway & Delivery", "ubereats.com", None),
    ("us-grubhub", "Grubhub", "https://www.grubhub.com", "Takeaway & Delivery", "grubhub.com", "grubhub"),
    ("us-dominos", "Domino's", "https://www.dominos.com", "Restaurants", "dominos.com", "dominos"),
    ("us-papajohns", "Papa Johns", "https://www.papajohns.com", "Restaurants", "papajohns.com", "papa-johns"),
    ("us-pizzahut", "Pizza Hut", "https://www.pizzahut.com", "Restaurants", "pizzahut.com", None),
    ("us-chipotle", "Chipotle", "https://www.chipotle.com", "Restaurants", "chipotle.com", "chipotle"),
    ("us-instacart", "Instacart", "https://www.instacart.com", "Groceries", "instacart.com", "instacart"),
    ("us-factor", "Factor", "https://www.factor75.com", "Meal Kits", "factor75.com", None),
]

# Canada: CouponFollow (couponfollow.com/site/<domain>) and Picodi (picodi.com/ca/<name>).
#    (id, name, website, category, couponfollow, picodi). None or left out = not on that site.
CA_SHOPPING = [
    ("ca-amazon", "Amazon.ca", "https://www.amazon.ca", "Marketplace", "amazon.ca", "amazon"),
    ("ca-walmart", "Walmart Canada", "https://www.walmart.ca", "Marketplace", "walmart.ca", "walmart"),
    ("ca-canadiantire", "Canadian Tire", "https://www.canadiantire.ca", "Department Stores", "canadiantire.ca", "canadian-tire"),
    ("ca-simons", "Simons", "https://www.simons.ca", "Department Stores", "simons.ca", "simons"),
    ("ca-well", "Well.ca", "https://well.ca", "Health & Beauty", "well.ca", "wellca"),
    ("ca-lululemon", "Lululemon", "https://shop.lululemon.com/en-ca/", "Fashion", "lululemon.com", "lululemon"),
    ("ca-ardene", "Ardene", "https://www.ardene.com", "Fashion", "ardene.com", "ardene"),
    ("ca-lasenza", "La Senza", "https://www.lasenza.com", "Fashion", "lasenza.com"),
    ("ca-lavieenrose", "La Vie en Rose", "https://www.lavieenrose.com", "Fashion", "lavieenrose.com"),
    ("ca-marks", "Mark's", "https://www.marks.com", "Fashion", "marks.com", "marks"),
    ("ca-sail", "Sail", "https://www.sail.ca", "Sports", "sail.ca", "sail"),
    ("ca-golftown", "Golf Town", "https://www.golftown.com", "Sports", "golftown.com"),
    ("ca-bestbuy", "Best Buy Canada", "https://www.bestbuy.ca", "Electricals & Home", "bestbuy.ca", "best-buy"),
    ("ca-newegg", "Newegg Canada", "https://www.newegg.ca", "Electricals & Home", "newegg.ca", "newegg"),
    ("ca-staples", "Staples Canada", "https://www.staples.ca", "Electricals & Home", "staples.ca", "staples"),
    ("ca-indigo", "Indigo", "https://www.indigo.ca", "Books & Toys", "chapters.indigo.ca", "indigo"),
]
CA_FOOD = [
    ("ca-skip", "SkipTheDishes", "https://www.skipthedishes.com", "Takeaway & Delivery", "skipthedishes.com", "skipthedishes"),
    ("ca-ubereats", "Uber Eats Canada", "https://www.ubereats.com/ca", "Takeaway & Delivery", None, "ubereats"),
    ("ca-doordash", "DoorDash Canada", "https://www.doordash.com/en-CA", "Takeaway & Delivery", "doordash.ca", "doordash"),
    ("ca-dominos", "Domino's Canada", "https://www.dominos.ca", "Restaurants", "dominos.ca", "dominos"),
    ("ca-instacart", "Instacart Canada", "https://www.instacart.ca", "Groceries", "instacart.ca"),
    ("ca-chefsplate", "Chefs Plate", "https://www.chefsplate.com", "Meal Kits", "chefsplate.com"),
    ("ca-davidstea", "DavidsTea", "https://www.davidstea.com", "Coffee, Treats & Wine", "davidstea.com"),
]

# Netherlands: Kortingscode.nl (kortingscode.nl/<name>), which publishes most codes in full.
#    (id, name, website, category, kortingscodenl)
NL_SHOPPING = [
    ("nl-bol", "bol", "https://www.bol.com", "Marketplace", "bol-com"),
    ("nl-amazon", "Amazon.nl", "https://www.amazon.nl", "Marketplace", "amazon"),
    ("nl-aliexpress", "AliExpress", "https://nl.aliexpress.com", "Marketplace", "aliexpress"),
    ("nl-temu", "Temu", "https://www.temu.com/nl", "Marketplace", "temu"),
    ("nl-shein", "SHEIN", "https://nl.shein.com", "Marketplace", "shein"),
    ("nl-hema", "HEMA", "https://www.hema.nl", "Department Stores", "hema"),
    ("nl-wehkamp", "Wehkamp", "https://www.wehkamp.nl", "Department Stores", "wehkamp"),
    ("nl-bijenkorf", "de Bijenkorf", "https://www.debijenkorf.nl", "Department Stores", "bijenkorf"),
    ("nl-action", "Action", "https://www.action.com/nl-nl/", "Department Stores", "action"),
    ("nl-kruidvat", "Kruidvat", "https://www.kruidvat.nl", "Health & Beauty", "kruidvat"),
    ("nl-etos", "Etos", "https://www.etos.nl", "Health & Beauty", "etos"),
    ("nl-douglas", "Douglas", "https://www.douglas.nl", "Health & Beauty", "douglas"),
    ("nl-iciparisxl", "ICI PARIS XL", "https://www.iciparisxl.nl", "Health & Beauty", "ici-paris-xl"),
    ("nl-lookfantastic", "Lookfantastic", "https://www.lookfantastic.nl", "Health & Beauty", "lookfantastic"),
    ("nl-zalando", "Zalando", "https://www.zalando.nl", "Fashion", "zalando"),
    ("nl-aboutyou", "ABOUT YOU", "https://www.aboutyou.nl", "Fashion", "about-you"),
    ("nl-hm", "H&M", "https://www2.hm.com/nl_nl/", "Fashion", "h-m"),
    ("nl-thesting", "The Sting", "https://www.thesting.com/nl-nl", "Fashion", "the-sting"),
    ("nl-only", "ONLY", "https://www.only.com/nl-nl", "Fashion", "only"),
    ("nl-nike", "Nike", "https://www.nike.com/nl/", "Sports", "nike"),
    ("nl-adidas", "Adidas", "https://www.adidas.nl", "Sports", "adidas"),
    ("nl-decathlon", "Decathlon", "https://www.decathlon.nl", "Sports", "decathlon"),
    ("nl-coolblue", "Coolblue", "https://www.coolblue.nl", "Electricals & Home", "coolblue"),
    ("nl-mediamarkt", "MediaMarkt", "https://www.mediamarkt.nl", "Electricals & Home", "media-markt"),
    ("nl-gamma", "GAMMA", "https://www.gamma.nl", "Electricals & Home", "gamma"),
    ("nl-praxis", "Praxis", "https://www.praxis.nl", "Electricals & Home", "praxis"),
]
NL_FOOD = [
    ("nl-thuisbezorgd", "Thuisbezorgd.nl (Just Eat)", "https://www.thuisbezorgd.nl", "Takeaway & Delivery", "thuisbezorgd"),
    ("nl-ubereats", "Uber Eats", "https://www.ubereats.com/nl", "Takeaway & Delivery", "ubereats"),
    ("nl-flink", "Flink", "https://www.goflink.com/nl-NL/", "Takeaway & Delivery", "flink"),
    ("nl-dominos", "Domino's", "https://www.dominos.nl", "Restaurants", "dominos-pizza"),
    ("nl-newyorkpizza", "New York Pizza", "https://www.newyorkpizza.nl", "Restaurants", "new-york-pizza"),
    ("nl-mcdonalds", "McDonald's", "https://www.mcdonalds.com/nl/nl-nl.html", "Restaurants", "mcdonalds"),
    ("nl-kfc", "KFC", "https://www.kfc.nl", "Restaurants", "kfc"),
    ("nl-ah", "Albert Heijn", "https://www.ah.nl", "Groceries", "albert-heijn"),
    ("nl-jumbo", "Jumbo", "https://www.jumbo.com", "Groceries", "jumbo"),
    ("nl-lidl", "Lidl", "https://www.lidl.nl", "Groceries", "lidl"),
    ("nl-hellofresh", "HelloFresh", "https://www.hellofresh.nl", "Meal Kits", "hello-fresh"),
    ("nl-factor", "Factor", "https://www.factormeals.nl", "Meal Kits", "factor"),
    ("nl-marleyspoon", "Marley Spoon", "https://marleyspoon.nl", "Meal Kits", "marley-spoon"),
]
# fmt: on


# Sweden: Cuponation (cuponation.se/<name>-rabattkod) and Picodi (picodi.com/se/<name>).
#    (id, name, website, category, cuponation, picodi). None or left out = not on that site.
SE_SHOPPING = [
    ("se-amazon", "Amazon.se", "https://www.amazon.se", "Marketplace", "amazon-rabattkod", "amazon"),
    ("se-temu", "Temu", "https://www.temu.com", "Marketplace", "temu-rabattkod", "temu"),
    ("se-shein", "SHEIN", "https://se.shein.com", "Marketplace", "shein-rabattkod", "shein"),
    ("se-aliexpress", "AliExpress", "https://www.aliexpress.com", "Marketplace", "aliexpress-rabattkod", "aliexpress"),
    ("se-ebay", "eBay", "https://www.ebay.com", "Marketplace", "ebay-rabattkod", "ebay"),
    ("se-cdon", "CDON", "https://cdon.se", "Marketplace", "cdon-rabattkod", "cdon"),
    ("se-fyndiq", "Fyndiq", "https://fyndiq.se", "Marketplace", "fyndiq-rabattkod", "fyndiq"),
    ("se-ellos", "Ellos", "https://www.ellos.se", "Department Stores", "ellos-rabattkod", "ellos"),
    ("se-ahlens", "Åhléns", "https://www.ahlens.se", "Department Stores", "ahlens-rabattkod", "ahlens"),
    ("se-apotea", "Apotea", "https://www.apotea.se", "Health & Beauty", "apotea-rabattkod", "apotea"),
    ("se-apotekhjartat", "Apotek Hjärtat", "https://www.apotekhjartat.se", "Health & Beauty", "apotek-hjartat-rabattkod"),
    ("se-kronansapotek", "Kronans Apotek", "https://www.kronansapotek.se", "Health & Beauty", "kronans-apotek-rabattkod", "kronansapotek"),
    ("se-kicks", "KICKS", "https://www.kicks.se", "Health & Beauty", "kicks-rabattkod"),
    ("se-lyko", "Lyko", "https://lyko.com", "Health & Beauty", "lyko-rabattkod", "lyko"),
    ("se-sephora", "Sephora", "https://www.sephora.se", "Health & Beauty", "sephora-rabattkod", "sephora"),
    ("se-boozt", "Boozt", "https://www.boozt.com", "Fashion", "boozt-rabattkod", "boozt"),
    ("se-zalando", "Zalando", "https://www.zalando.se", "Fashion", "zalando-rabattkod", "zalando"),
    ("se-aboutyou", "ABOUT YOU", "https://www.aboutyou.se", "Fashion", "about-you-rabattkod", "about-you"),
    ("se-hm", "H&M", "https://www2.hm.com/sv_se", "Fashion", "hm-rabattkod", "hm"),
    ("se-lindex", "Lindex", "https://www.lindex.com", "Fashion", "lindex-rabattkod", "lindex"),
    ("se-kappahl", "KappAhl", "https://www.kappahl.com", "Fashion", "kappahl-rabattkod", "kappahl"),
    ("se-ginatricot", "Gina Tricot", "https://www.ginatricot.com", "Fashion", "gina-tricot-rabattkod", "ginatricot"),
    ("se-nelly", "Nelly", "https://nelly.com", "Fashion", "nelly-rabattkod", "nelly"),
    ("se-nakd", "NA-KD", "https://www.na-kd.com", "Fashion", "na-kd-rabattkod", "na-kd"),
    ("se-nike", "Nike", "https://www.nike.com/se", "Sports", "nike-rabattkod", "nike"),
    ("se-adidas", "Adidas", "https://www.adidas.se", "Sports", "adidas-rabattkod", "adidas"),
    ("se-stadium", "Stadium", "https://www.stadium.se", "Sports", "stadium-rabattkod", "stadium"),
    ("se-xxl", "XXL", "https://www.xxl.se", "Sports", "xxl-rabattkod", "xxl"),
    ("se-intersport", "Intersport", "https://www.intersport.se", "Sports", "intersport-rabattkod", "intersport"),
    ("se-jdsports", "JD Sports", "https://www.jdsports.se", "Sports", "jd-sports-rabattkod", "jd-sports"),
    ("se-elgiganten", "Elgiganten", "https://www.elgiganten.se", "Electricals & Home", "elgiganten-rabattkod", "elgiganten"),
    ("se-netonnet", "NetOnNet", "https://www.netonnet.se", "Electricals & Home", "netonnet-rabattkod", "netonnet"),
    ("se-webhallen", "Webhallen", "https://www.webhallen.com", "Electricals & Home", "webhallen-rabattkod", "webhallen"),
    ("se-komplett", "Komplett", "https://www.komplett.se", "Electricals & Home", "komplett-rabattkod", "komplett"),
    ("se-power", "POWER", "https://www.power.se", "Electricals & Home", "power-rabattkod"),
    ("se-kjell", "Kjell & Company", "https://www.kjell.com", "Electricals & Home", "kjell-och-company-rabattkod"),
    ("se-clasohlson", "Clas Ohlson", "https://www.clasohlson.com/se", "Electricals & Home", "clasohlson-rabattkod", "clasohlson"),
    ("se-jula", "Jula", "https://www.jula.se", "Electricals & Home", "jula-rabattkod", "jula"),
    ("se-bygghemma", "Bygghemma", "https://www.bygghemma.se", "Electricals & Home", "bygghemma-rabattkod", "bygghemma"),
    ("se-jotex", "Jotex", "https://www.jotex.se", "Electricals & Home", "jotex-rabattkod", "jotex"),
    ("se-royaldesign", "RoyalDesign", "https://royaldesign.se", "Electricals & Home", "royaldesign-rabattkod"),
    ("se-adlibris", "Adlibris", "https://www.adlibris.com/sv", "Books & Toys", "adlibris-rabattkod", "adlibris"),
    ("se-bokus", "Bokus", "https://www.bokus.com", "Books & Toys", "bokus-rabattkod", "bokus"),
    ("se-akademibokhandeln", "Akademibokhandeln", "https://www.akademibokhandeln.se", "Books & Toys", "akademibokhandeln-rabattkod"),
    ("se-lego", "LEGO", "https://www.lego.com/sv-se", "Books & Toys", "lego-rabattkod", "lego"),
    ("se-zooplus", "zooplus", "https://www.zooplus.se", "Pets", "zooplus-rabattkod", "zooplus"),
]

SE_FOOD = [
    ("se-foodora", "foodora", "https://www.foodora.se", "Takeaway & Delivery", "foodora-rabattkod"),
    ("se-ubereats", "Uber Eats", "https://www.ubereats.com/se", "Takeaway & Delivery", "ubereats-rabattkod"),
    ("se-wolt", "Wolt", "https://wolt.com/sv/swe", "Takeaway & Delivery", "wolt-rabattkod"),
    ("se-willys", "Willys", "https://www.willys.se", "Groceries", "willys-rabattkod"),
    ("se-hemkop", "Hemköp", "https://www.hemkop.se", "Groceries", "hemkop-rabattkod"),
    ("se-mathem", "Mathem", "https://www.mathem.se", "Groceries", "mathem-rabattkod"),
    ("se-matsmart", "Matsmart", "https://www.matsmart.se", "Groceries", "matsmart-rabattkod", "matsmart"),
    ("se-hellofresh", "HelloFresh", "https://www.hellofresh.se", "Meal Kits", "hellofresh-rabattkod", "hellofresh"),
    ("se-nespresso", "Nespresso", "https://www.nespresso.com/se/sv", "Coffee, Treats & Wine", "nespresso-rabattkod"),
]


def _build_nl(rows: list[tuple], section: str) -> list[Retailer]:
    return [
        Retailer(id=i, name=n, website=w, category=c, section=section, country="nl",
                 slugs={"kortingscodenl": slug})
        for i, n, w, c, slug in rows
    ]


def _build_us(rows: list[tuple], section: str) -> list[Retailer]:
    return [
        Retailer(id=i, name=n, website=w, category=c, section=section, country="us",
                 slugs={"couponfollow": cf, "couponscom": cc})
        for i, n, w, c, cf, cc in rows
    ]


def _build_se(rows: list[tuple], section: str) -> list[Retailer]:
    return [
        Retailer(id=i, name=n, website=w, category=c, section=section, country="se",
                 slugs={k: v for k, v in zip(("cuponationse", "picodise"), slugs) if v})
        for i, n, w, c, *slugs in rows
    ]


def _build_ca(rows: list[tuple], section: str) -> list[Retailer]:
    return [
        Retailer(id=i, name=n, website=w, category=c, section=section, country="ca",
                 slugs={k: v for k, v in zip(("couponfollow", "picodica"), slugs) if v})
        for i, n, w, c, *slugs in rows
    ]


def _build_pl(rows: list[tuple], section: str) -> list[Retailer]:
    return [
        Retailer(id=i, name=n, website=w, category=c, section=section, country="pl",
                 slugs={"pepperpl": slug})
        for i, n, w, c, slug in rows
    ]


def _build(rows: list[tuple], section: str) -> list[Retailer]:
    return [
        Retailer(id=i, name=n, website=w, category=c, section=section,
                 slugs={"vouchercodes": vc, "myvouchercodes": mvc, "hotukdeals": hud})
        for i, n, w, c, vc, mvc, hud in rows
    ]


RETAILERS: list[Retailer] = (_build(SHOPPING, "shopping") + _build(FOOD, "food")
                             + _build_pl(PL_SHOPPING, "shopping") + _build_pl(PL_FOOD, "food")
                             + _build_nl(NL_SHOPPING, "shopping") + _build_nl(NL_FOOD, "food")
                             + _build_us(US_SHOPPING, "shopping") + _build_us(US_FOOD, "food")
                             + _build_ca(CA_SHOPPING, "shopping") + _build_ca(CA_FOOD, "food")
                             + _build_se(SE_SHOPPING, "shopping") + _build_se(SE_FOOD, "food"))
BY_ID: dict[str, Retailer] = {r.id: r for r in RETAILERS}
