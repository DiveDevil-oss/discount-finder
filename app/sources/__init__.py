from . import couponfollow, couponscom, hotukdeals, kortingscodenl, myvouchercodes, pepperpl, picodica, vouchercodes

# key in Retailer.slugs -> scraper module.
# MyVoucherCodes does not mark codes as verified, so it only ever contributes deals.
SOURCES = {
    "vouchercodes": vouchercodes,
    "myvouchercodes": myvouchercodes,
    "hotukdeals": hotukdeals,
    "pepperpl": pepperpl,
    "couponfollow": couponfollow,
    "couponscom": couponscom,
    "picodica": picodica,
    "kortingscodenl": kortingscodenl,
}
