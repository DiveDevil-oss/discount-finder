from . import couponfollow, couponscom, hotukdeals, kortingscodenl, myvouchercodes, pepperpl, vouchercodes

# key in Retailer.slugs -> scraper module.
# MyVoucherCodes does not mark codes as verified, so it only ever contributes deals.
SOURCES = {
    "vouchercodes": vouchercodes,
    "myvouchercodes": myvouchercodes,
    "hotukdeals": hotukdeals,
    "pepperpl": pepperpl,
    "couponfollow": couponfollow,
    "couponscom": couponscom,
    "kortingscodenl": kortingscodenl,
}
