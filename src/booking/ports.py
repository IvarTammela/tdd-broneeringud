"""Välised sõltuvused liidestena (ports). Testides asendatakse need mock'idega.

Domeeniloogika ei kutsu kunagi otse datetime.now(), uuid4() ega e-posti serverit,
vaid saab need konstruktoris. Nii on testid deterministlikud ja ei sõltu päris teenustest.
"""

import uuid
from datetime import datetime, timezone
from typing import Protocol


class Clock(Protocol):
    def now(self) -> datetime: ...


class IdProvider(Protocol):
    def new_id(self) -> str: ...


class Notifier(Protocol):
    def send(self, to: str, subject: str, body: str) -> None: ...


class SystemClock:
    def now(self) -> datetime:
        return datetime.now(timezone.utc).replace(tzinfo=None)


class UuidProvider:
    def new_id(self) -> str:
        return str(uuid.uuid4())


class ConsoleNotifier:
    """Arenduskeskkonna "e-post": prindib kirja konsooli. Päris SMTP klient oleks samasuguse liidesega."""

    def send(self, to: str, subject: str, body: str) -> None:
        print(f"[e-kiri] {to}: {subject}\n{body}")
