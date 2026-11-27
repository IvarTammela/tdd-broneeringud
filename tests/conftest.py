"""Ühised test-fixture'id.

Andmebaas: iga test saab puhta SQLite mälubaasi, skeem luuakse Alembicu migratsioonidega
(sama tee, mida kasutab päris rakendus), nii et migratsioonid on igal testijooksul kontrollitud.
Kell, ID-d ja e-post on mock'id.
"""

from datetime import datetime
from pathlib import Path
from unittest.mock import Mock

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine
from sqlalchemy.pool import StaticPool

from booking.db import make_session_factory

ROOT = Path(__file__).resolve().parent.parent

# Fikseeritud "praegu" kõigile testidele: kolmapäev, 2. detsember 2026 kell 10:00
NOW = datetime(2026, 12, 2, 10, 0)


@pytest.fixture
def engine():
    # StaticPool: kõik ühendused jagavad sama mälubaasi
    engine = create_engine("sqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False})
    config = Config(str(ROOT / "alembic.ini"))
    config.set_main_option("script_location", str(ROOT / "migrations"))
    with engine.begin() as connection:
        config.attributes["connection"] = connection
        command.upgrade(config, "head")
    yield engine
    engine.dispose()


@pytest.fixture
def session(engine):
    factory = make_session_factory(engine)
    with factory() as session:
        yield session


@pytest.fixture
def clock():
    clock = Mock()
    clock.now.return_value = NOW
    return clock


@pytest.fixture
def ids():
    ids = Mock()
    ids.new_id.side_effect = [f"id-{n}" for n in range(1, 100)]
    return ids


@pytest.fixture
def notifier():
    return Mock()
