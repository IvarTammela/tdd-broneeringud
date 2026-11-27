from datetime import timedelta
from decimal import ROUND_HALF_UP, Decimal


def price_cents(hourly_price_cents, start, hours, has_membership):
    if hours < 1:
        raise ValueError("hours must be positive")
    total = Decimal(0)
    for i in range(hours):
        hour = (start + timedelta(hours=i)).hour
        if 17 <= hour <= 20:
            total += Decimal(hourly_price_cents) * Decimal("1.5")
        else:
            total += Decimal(hourly_price_cents)
    total = total.quantize(Decimal(1), rounding=ROUND_HALF_UP)
    if has_membership:
        total = total * Decimal("0.8")
    return int(total.quantize(Decimal(1), rounding=ROUND_HALF_UP))
