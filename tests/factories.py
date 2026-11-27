"""Testandmete loojad (test factories): üks koht, kus teha korrektseid vaikeobjekte."""

from booking.models import Court, Member


def make_court(session, name="Väljak 1", hourly_price_cents=2000):
    court = Court(name=name, hourly_price_cents=hourly_price_cents)
    session.add(court)
    session.commit()
    return court


def make_member(session, email="mari@example.com", name="Mari Maasikas", **extra):
    member = Member(email=email, name=name, **extra)
    session.add(member)
    session.commit()
    return member
