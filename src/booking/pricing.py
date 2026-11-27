"""F3: hinnaarvutus. Puhas funktsioon: ei kasuta andmebaasi, kella ega muid väliseid sõltuvusi."""

from datetime import datetime, timedelta
from decimal import ROUND_HALF_UP, Decimal

PEAK_HOURS = range(17, 21)  # tunnid, mis algavad kell 17, 18, 19 või 20
PEAK_MULTIPLIER = Decimal("1.5")
MEMBER_DISCOUNT = Decimal("0.20")


def price_cents(hourly_price_cents: int, start: datetime, hours: int, has_membership: bool) -> int:
    """Broneeringu hind sentides. Iga tund hinnatakse eraldi, sest broneering võib ulatuda tipptundi."""
    if hours < 1:
        raise ValueError("Tundide arv peab olema vähemalt 1.")

    hour_starts = (start + timedelta(hours=i) for i in range(hours))
    total = sum(_hour_price(hourly_price_cents, moment) for moment in hour_starts)
    total = _round(total)

    if has_membership:
        total = _round(total * (1 - MEMBER_DISCOUNT))
    return int(total)


def _hour_price(hourly_price_cents: int, moment: datetime) -> Decimal:
    price = Decimal(hourly_price_cents)
    return price * PEAK_MULTIPLIER if moment.hour in PEAK_HOURS else price


def _round(amount: Decimal) -> Decimal:
    # Decimal + ROUND_HALF_UP: 1999.5 -> 2000 (float ja round() annaksid "pankuri ümardusega" 2000/1999 segadust)
    return amount.quantize(Decimal(1), rounding=ROUND_HALF_UP)
