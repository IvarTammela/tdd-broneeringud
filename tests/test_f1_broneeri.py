"""F1: Broneeri väljak.

Reegel: väljakut saab broneerida 1–3 tunniks, algusega tulevikus, ja ainult siis,
kui samal väljakul pole sel ajal teist aktiivset broneeringut.
"""

from datetime import datetime, timedelta

import pytest
from sqlalchemy.exc import IntegrityError

from booking.errors import BookingError, CourtAlreadyBooked
from booking.models import Booking, BookingStatus, Court
from booking.services import BookingService
from factories import make_court, make_member

START = datetime(2026, 12, 3, 12, 0)  # homme kell 12


@pytest.fixture
def service(session, clock, ids, notifier):
    return BookingService(session, clock=clock, ids=ids, notifier=notifier)


def test_peab_looma_broneeringu_kui_valjak_on_vaba(service, session):
    court = make_court(session)
    member = make_member(session)

    booking = service.book(court.id, member.id, START, hours=2)

    assert booking.id == "id-1"
    assert booking.status == BookingStatus.ACTIVE
    assert booking.end == START + timedelta(hours=2)
    assert session.get(Booking, "id-1") is not None


def test_peab_viskama_vea_kui_aeg_kattub_olemasoleva_broneeringuga(service, session):
    court = make_court(session)
    member = make_member(session)
    service.book(court.id, member.id, START, hours=2)  # 12–14

    with pytest.raises(CourtAlreadyBooked):
        service.book(court.id, member.id, START + timedelta(hours=1), hours=2)  # 13–15


def test_peab_lubama_broneerida_kohe_eelmise_broneeringu_lopus(service, session):
    court = make_court(session)
    member = make_member(session)
    service.book(court.id, member.id, START, hours=2)  # 12–14

    booking = service.book(court.id, member.id, START + timedelta(hours=2), hours=1)  # 14–15

    assert booking.start == START + timedelta(hours=2)


def test_peab_lubama_sama_aega_teisel_valjakul(service, session):
    first = make_court(session, name="Väljak 1")
    second = make_court(session, name="Väljak 2")
    member = make_member(session)
    service.book(first.id, member.id, START, hours=2)

    booking = service.book(second.id, member.id, START, hours=2)

    assert booking.court_id == second.id


def test_peab_viskama_vea_kui_algus_on_minevikus(service, session, clock):
    court = make_court(session)
    member = make_member(session)

    with pytest.raises(BookingError, match="minevikus"):
        service.book(court.id, member.id, clock.now() - timedelta(hours=1), hours=1)


@pytest.mark.parametrize("hours", [0, 4])
def test_peab_viskama_vea_kui_kestus_pole_1_kuni_3_tundi(service, session, hours):
    court = make_court(session)
    member = make_member(session)

    with pytest.raises(BookingError, match="1–3"):
        service.book(court.id, member.id, START, hours=hours)


def test_peab_andmebaas_keelduma_broneeringust_olematule_valjakule(session):
    member = make_member(session)
    session.add(Booking(id="x", court_id=999, member_id=member.id, start=START,
                        end=START + timedelta(hours=1), status=BookingStatus.ACTIVE, price_cents=0))
    with pytest.raises(IntegrityError):
        session.commit()


def test_peab_andmebaas_keelduma_kahest_sama_nimega_valjakust(session):
    make_court(session, name="Väljak 1")
    session.add(Court(name="Väljak 1", hourly_price_cents=1000))
    with pytest.raises(IntegrityError):
        session.commit()
