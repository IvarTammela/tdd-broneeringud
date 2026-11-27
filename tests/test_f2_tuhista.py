"""F2: Tühista broneering.

Reegel: broneeringu saab tühistada kuni 24 tundi enne algust. Tühistamisel muutub staatus
CANCELLED, liikmele tekib täies summas tagasimakse ja talle saadetakse e-kiri.
Staatuse muutus ja tagasimakse salvestatakse ühes transaktsioonis: kas mõlemad või mitte kumbki.
Hilisem tühistamine annab vea ja midagi ei muutu.
"""

from datetime import datetime, timedelta

import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from booking.errors import BookingError, CancellationTooLate
from booking.models import Booking, BookingStatus, Refund
from booking.services import BookingService
from conftest import NOW
from factories import make_court, make_member


@pytest.fixture
def service(session, clock, ids, notifier):
    return BookingService(session, clock=clock, ids=ids, notifier=notifier)


def book(service, session, start):
    court = make_court(session, hourly_price_cents=2000)
    member = make_member(session, email="mari@example.com")
    return service.book(court.id, member.id, start, hours=2)


def test_peab_tuhistama_ja_tegema_tagasimakse_kui_algusesse_on_vahemalt_24h(service, session):
    booking = book(service, session, NOW + timedelta(hours=24))

    service.cancel(booking.id)

    assert session.get(Booking, booking.id).status == BookingStatus.CANCELLED
    refund = session.scalars(select(Refund)).one()
    assert refund.booking_id == booking.id
    assert refund.amount_cents == 4000
    assert refund.created_at == NOW


def test_peab_saatma_liikmele_teavituse_tuhistamisel(service, session, notifier):
    booking = book(service, session, NOW + timedelta(days=2))

    service.cancel(booking.id)

    notifier.send.assert_called_once()
    to, subject, body = notifier.send.call_args.args
    assert to == "mari@example.com"
    assert "tühistatud" in subject.lower()
    assert "40.00" in body


def test_peab_viskama_vea_kui_algusesse_on_alla_24h(service, session, notifier):
    booking = book(service, session, NOW + timedelta(hours=23, minutes=59))

    with pytest.raises(CancellationTooLate):
        service.cancel(booking.id)

    assert session.get(Booking, booking.id).status == BookingStatus.ACTIVE
    assert session.scalars(select(Refund)).all() == []
    notifier.send.assert_not_called()


def test_peab_viskama_vea_kui_broneering_on_juba_tuhistatud(service, session):
    booking = book(service, session, NOW + timedelta(days=2))
    service.cancel(booking.id)

    with pytest.raises(BookingError, match="juba tühistatud"):
        service.cancel(booking.id)


def test_peab_viskama_vea_kui_broneeringut_pole(service):
    with pytest.raises(BookingError, match="ei leitud"):
        service.cancel("olematu")


def test_peab_tuhistamise_tagasi_votma_kui_tagasimakset_ei_onnestu_salvestada(service, session, ids):
    booking = book(service, session, NOW + timedelta(days=2))
    ids.new_id.side_effect = RuntimeError("ID teenus maas")

    with pytest.raises(RuntimeError):
        service.cancel(booking.id)

    session.expire_all()
    assert session.get(Booking, booking.id).status == BookingStatus.ACTIVE
    assert session.scalars(select(Refund)).all() == []


def test_peab_vabastama_aja_uuele_broneeringule_parast_tuhistamist(service, session):
    booking = book(service, session, NOW + timedelta(days=2))
    service.cancel(booking.id)

    again = service.book(booking.court_id, booking.member_id, booking.start, hours=1)

    assert again.status == BookingStatus.ACTIVE


def test_peab_andmebaas_lubama_uhe_broneeringu_kohta_ainult_uhe_tagasimakse(service, session):
    booking = book(service, session, NOW + timedelta(days=2))
    session.add_all([
        Refund(id="r1", booking_id=booking.id, amount_cents=1, created_at=NOW),
        Refund(id="r2", booking_id=booking.id, amount_cents=1, created_at=NOW),
    ])
    with pytest.raises(IntegrityError):
        session.commit()
