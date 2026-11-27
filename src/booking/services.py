"""Rakenduse teenus: domeenireeglid broneeringute jaoks.

Teenus saab kõik välised sõltuvused (sessioon, kell, ID-generaator, teavitaja) konstruktoris,
seega testides saab need asendada mock'idega ilma koodi muutmata.
"""

from datetime import datetime, timedelta

from sqlalchemy import select

from booking.errors import BookingError, CourtAlreadyBooked
from booking.models import Booking, BookingStatus, Court

MIN_HOURS = 1
MAX_HOURS = 3


class BookingService:
    def __init__(self, session, clock, ids, notifier):
        self.session = session
        self.clock = clock
        self.ids = ids
        self.notifier = notifier

    # --- F1: broneeri väljak ---

    def book(self, court_id: int, member_id: int, start: datetime, hours: int) -> Booking:
        self._validate_time(start, hours)
        end = start + timedelta(hours=hours)
        if self._has_overlap(court_id, start, end):
            raise CourtAlreadyBooked("Väljak on sel ajal juba broneeritud.")

        court = self.session.get(Court, court_id)
        booking = Booking(
            id=self.ids.new_id(),
            court_id=court_id,
            member_id=member_id,
            start=start,
            end=end,
            status=BookingStatus.ACTIVE,
            price_cents=court.hourly_price_cents * hours,
        )
        self.session.add(booking)
        self.session.commit()
        return booking

    def _validate_time(self, start: datetime, hours: int) -> None:
        if not MIN_HOURS <= hours <= MAX_HOURS:
            raise BookingError(f"Broneeringu kestus peab olema {MIN_HOURS}–{MAX_HOURS} tundi.")
        if start < self.clock.now():
            raise BookingError("Broneeringu algus ei saa olla minevikus.")

    def _has_overlap(self, court_id: int, start: datetime, end: datetime) -> bool:
        # Kaks ajavahemikku kattuvad, kui kumbki algab enne teise lõppu.
        # Piirjuht: 12–14 ja 14–15 ei kattu (14 < 14 on väär).
        query = select(Booking.id).where(
            Booking.court_id == court_id,
            Booking.status == BookingStatus.ACTIVE,
            Booking.start < end,
            Booking.end > start,
        )
        return self.session.scalar(query.limit(1)) is not None
