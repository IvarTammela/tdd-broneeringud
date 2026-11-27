from datetime import timedelta

from sqlalchemy import select

from booking.errors import BookingError, CourtAlreadyBooked
from booking.models import Booking, BookingStatus, Court


class BookingService:
    def __init__(self, session, clock, ids, notifier):
        self.session = session
        self.clock = clock
        self.ids = ids
        self.notifier = notifier

    def book(self, court_id, member_id, start, hours):
        if hours < 1 or hours > 3:
            raise BookingError("Broneeringu kestus peab olema 1–3 tundi.")
        if start < self.clock.now():
            raise BookingError("Broneeringu algus ei saa olla minevikus.")
        end = start + timedelta(hours=hours)
        overlapping = self.session.scalars(
            select(Booking).where(
                Booking.court_id == court_id,
                Booking.status == BookingStatus.ACTIVE,
                Booking.start < end,
                Booking.end > start,
            )
        ).first()
        if overlapping:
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
