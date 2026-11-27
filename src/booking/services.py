"""Rakenduse teenus: domeenireeglid broneeringute jaoks.

Teenus saab kõik välised sõltuvused (sessioon, kell, ID-generaator, teavitaja) konstruktoris,
seega testides saab need asendada mock'idega ilma koodi muutmata.
"""

from datetime import datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import joinedload

from booking.errors import BookingError, CancellationTooLate, CourtAlreadyBooked
from booking.models import Booking, BookingStatus, Court, Member, Refund
from booking.pricing import price_cents

MIN_HOURS = 1
MAX_HOURS = 3
CANCELLATION_DEADLINE = timedelta(hours=24)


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
        member = self.session.get(Member, member_id)
        booking = Booking(
            id=self.ids.new_id(),
            court_id=court_id,
            member_id=member_id,
            start=start,
            end=end,
            status=BookingStatus.ACTIVE,
            price_cents=price_cents(court.hourly_price_cents, start, hours, member.has_membership),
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

    # --- F2: tühista broneering ---

    def cancel(self, booking_id: str) -> Refund:
        booking = self._load_for_cancellation(booking_id)
        self._check_can_cancel(booking)

        # Staatuse muutus ja tagasimakse on üks tehing: kui midagi läheb valesti,
        # võetakse mõlemad tagasi ja broneering jääb aktiivseks.
        try:
            booking.status = BookingStatus.CANCELLED
            refund = Refund(
                id=self.ids.new_id(),
                booking_id=booking.id,
                amount_cents=booking.price_cents,
                created_at=self.clock.now(),
            )
            self.session.add(refund)
            self.session.commit()
        except Exception:
            self.session.rollback()
            raise

        # E-kiri alles pärast edukat commit'i: kirja ei saadeta tühistamisest, mida ei toimunud.
        self._notify_cancelled(booking, refund)
        return refund

    def _load_for_cancellation(self, booking_id: str) -> Booking:
        # Eager loading: e-kirja jaoks on alati vaja liiget ja väljakut,
        # joinedload toob need sama päringuga (lazy teeks 2 lisapäringut).
        query = (
            select(Booking)
            .where(Booking.id == booking_id)
            .options(joinedload(Booking.member), joinedload(Booking.court))
        )
        booking = self.session.scalar(query)
        if booking is None:
            raise BookingError("Broneeringut ei leitud.")
        return booking

    def _check_can_cancel(self, booking: Booking) -> None:
        if booking.status == BookingStatus.CANCELLED:
            raise BookingError("Broneering on juba tühistatud.")
        if booking.start - self.clock.now() < CANCELLATION_DEADLINE:
            raise CancellationTooLate("Tühistada saab kuni 24 tundi enne algust.")

    def _notify_cancelled(self, booking: Booking, refund: Refund) -> None:
        self.notifier.send(
            booking.member.email,
            "Broneering tühistatud",
            f"Tere, {booking.member.name}!\n\n"
            f"Sinu broneering ({booking.court.name}, {booking.start:%d.%m.%Y %H:%M}) on tühistatud.\n"
            f"Tagastame {refund.amount_cents / 100:.2f} eurot.",
        )
