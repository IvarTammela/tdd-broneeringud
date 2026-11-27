"""F3: Arvuta broneeringu hind.

Reegel: hind arvutatakse tunni kaupa. Tipptunnil (tund algab 17:00–20:00) on tunnihind 1,5-kordne.
Kehtiva liikmesusega liige saab kogu summalt 20% soodustust. Summa ümardatakse sendini.
"""

from datetime import datetime

import pytest

from booking.pricing import price_cents
from booking.services import BookingService
from factories import make_court, make_member


def test_peab_hind_olema_tunnihind_korda_tunnid_kui_aeg_pole_tipptund():
    assert price_cents(2000, datetime(2026, 12, 3, 10, 0), hours=2, has_membership=False) == 4000


def test_peab_tipptunni_hind_olema_poolteist_korda_kallim():
    assert price_cents(2000, datetime(2026, 12, 3, 18, 0), hours=1, has_membership=False) == 3000


def test_peab_arvestama_tipptundi_tunni_kaupa_kui_broneering_algab_enne_tipptundi():
    # 16–17 tavahind, 17–18 tipptund
    assert price_cents(2000, datetime(2026, 12, 3, 16, 0), hours=2, has_membership=False) == 5000


def test_peab_viimane_tipptund_algama_kell_20():
    # 20–21 on tipptund, 21–22 enam mitte
    assert price_cents(2000, datetime(2026, 12, 3, 20, 0), hours=2, has_membership=False) == 5000


def test_peab_liikmele_andma_20_protsenti_soodustust():
    assert price_cents(2000, datetime(2026, 12, 3, 10, 0), hours=1, has_membership=True) == 1600


def test_peab_umardama_sendini():
    # 1333 * 1.5 = 1999.5 -> 2000; 2000 * 0.8 = 1600
    assert price_cents(1333, datetime(2026, 12, 3, 18, 0), hours=1, has_membership=True) == 1600


def test_peab_salvestama_broneeringule_arvutatud_hinna(session, clock, ids, notifier):
    service = BookingService(session, clock=clock, ids=ids, notifier=notifier)
    court = make_court(session, hourly_price_cents=2000)
    member = make_member(session, has_membership=True)

    booking = service.book(court.id, member.id, datetime(2026, 12, 3, 18, 0), hours=1)

    assert booking.price_cents == 2400  # 2000 * 1.5 * 0.8


@pytest.mark.parametrize("hours", [0, -1])
def test_peab_viskama_vea_kui_tunde_pole(hours):
    with pytest.raises(ValueError):
        price_cents(2000, datetime(2026, 12, 3, 10, 0), hours=hours, has_membership=False)
