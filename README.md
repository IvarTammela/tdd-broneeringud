# Spordisaali väljakute broneerimine (TDD + ORM + mock'id)

Testjuhitud arenduse harjutus. Grupp: TAK25, aine: Testjuhitud arendus (ÕV4, ÕV5, ÕV6).

**Stack:** Python 3.12 · pytest · unittest.mock · SQLAlchemy 2 (ORM) · Alembic (migratsioonid) · SQLite

## Domeen

Spordisaalil on mitu väljakut (sulgpall, squash jne). Liikmed broneerivad väljakuid tunni kaupa,
saavad broneeringu tühistada ja maksavad hinda, mis sõltub kellaajast ja liikmesusest.

| # | Funktsionaalsus | Domeenireegel |
|---|---|---|
| F1 | **Broneeri väljak** (`BookingService.book`) | Väljakut saab broneerida 1–3 tunniks, algusega tulevikus, ja ainult kui samal väljakul pole sel ajal teist aktiivset broneeringut. Kohe eelmise lõpus algav broneering on lubatud. |
| F2 | **Tühista broneering** (`BookingService.cancel`) | Tühistada saab kuni 24 h enne algust. Staatus muutub `CANCELLED`, tekib täies summas tagasimakse (ühes transaktsioonis) ja liikmele saadetakse e-kiri. Hiljem tühistamine annab vea ja midagi ei muutu. |
| F3 | **Arvuta hind** (`pricing.price_cents`) | Hind arvutatakse tunni kaupa. Tipptunnil (tund algab 17:00–20:00) on tunnihind 1,5×. Liikmesusega liige saab 20% soodustust. Ümardatakse sendini (`ROUND_HALF_UP`). |

## Paigaldamine

```
python -m venv .venv
.venv\Scripts\activate          # Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
```

## Migratsioonid

Andmebaasi aadress tuleb keskkonnamuutujast `DATABASE_URL` (vaikimisi `sqlite:///broneeringud.db`).

```
alembic upgrade head            # loob puhtale andmebaasile kogu skeemi
alembic downgrade base          # võtab kõik migratsioonid tagasi
alembic history                 # 0001 -> 0002 -> 0003
```

| Migratsioon | Funktsionaalsus | Sisu |
|---|---|---|
| `0001_valjakud_liikmed_broneeringud` | F1 | `courts`, `members`, `bookings`; FK-d, UNIQUE (väljaku nimi, e-post), CHECK (`end > start`, hind ≥ 0), indeksid FK veergudel |
| `0002_tagasimaksed` | F2 | `refunds`; FK broneeringule + UNIQUE `booking_id` (üks tagasimakse broneeringu kohta) |
| `0003_liikmesus` | F3 | `members.has_membership` (vaikimisi `false`) |

Testid loovad iga testi jaoks puhta mälubaasi **samade Alembicu migratsioonidega** (`tests/conftest.py`),
nii et iga testijooks kontrollib ka seda, et migratsioonid töötavad nullist.

## Testid

```
pytest                                  # kõik testid
pytest --cov --cov-report=term-missing  # koos katvusega
```

### Testiraport (viimane jooks)

```
$ pytest --cov --cov-report=term-missing
Name                      Stmts   Miss  Cover   Missing
-------------------------------------------------------
src\booking\__init__.py       0      0   100%
src\booking\db.py            19      2    89%   17, 21
src\booking\errors.py         6      0   100%
src\booking\models.py        36      0   100%
src\booking\ports.py         15     15     0%   7-38
src\booking\pricing.py       19      0   100%
src\booking\services.py      60      0   100%
-------------------------------------------------------
TOTAL                       155     17    89%
26 passed
```

`ports.py` on 0%, sest see sisaldab päris kella, UUID-generaatorit ja e-posti saatjat, mis testides on
asendatud mock'idega (see ongi eesmärk). Domeeniloogika (`services.py`, `pricing.py`) on 100%.

CI (`.github/workflows/ci.yml`) käivitab igal push'il `alembic upgrade head` puhtale baasile ja testid katvusega.

### Mock'id

| Väline sõltuvus | Liides (`ports.py`) | Testis |
|---|---|---|
| Kellaaeg | `Clock.now()` | `Mock`, mis tagastab alati 02.12.2026 10:00 → testid ei sõltu tänasest päevast |
| ID-d (UUID) | `IdProvider.new_id()` | `Mock` järjestikuste ID-dega `id-1`, `id-2`… → ennustatavad ID-d |
| E-post | `Notifier.send()` | `Mock`; kontrollitakse, kellele ja mis sisuga kiri saadeti, ja et vea korral kirja ei saadeta |

Domeeniloogikat (`BookingService`, `price_cents`) **ei mockita**. Andmebaas on päris SQLite mälus,
sest ORM-i seosed, piirangud ja transaktsioonid on osa testitavast käitumisest.
Üks test asendab ID-teenuse veaga (`side_effect = RuntimeError`), et tõestada transaktsiooni tagasivõtmist.

Testide nimed on kujul `test_peab_<käitumine>_kui_<tingimus>`.
Testandmed tehakse `tests/factories.py` abil (`make_court`, `make_member`).

## ORM-i valikud

- **Skeem peegeldab domeeni:** eraldi tabelid väljakute, liikmete, broneeringute ja tagasimaksete jaoks.
- **Piirangud andmebaasis:** FK-d, UNIQUE väljaku nimel, e-postil ja `refunds.booking_id`-l, CHECK hinnal ja ajal.
  SQLite'is lülitatakse FK kontroll sisse `PRAGMA foreign_keys=ON` (`db.py`). Testid kontrollivad, et DB keeldub vigastest andmetest.
- **Transaktsioon:** F2 muudab kahte tabelit (`bookings.status` + uus `refunds` rida). Mõlemad ühes commit'is;
  vea korral `rollback()`. E-kiri saadetakse alles pärast edukat commit'i.
- **Lazy vs eager:** vaikimisi on seosed lazy (F1 ei vaja liiget ega väljakut objektina). F2 laeb broneeringu
  `joinedload(Booking.member, Booking.court)`-iga, sest e-kirja jaoks on mõlemat alati vaja: üks päring kolme asemel.
- **Raha** on täisarvuna sentides, arvutus `Decimal`-iga – ujukomavigu pole.

## Git-protsess

Iga funktsionaalsus on eraldi harus, igas harus `red:` → `green:` → `refactor:` commit,
merge `main`'i merge-commit'iga (`--no-ff`). Harusid ei kustutata.

```
git log --oneline --graph --all
```

```
*   Merge feature/hinna-arvutus: F3 arvuta hind
|\
| * refactor: hinnareeglid nimetatud konstantideks, ...
| * green: price_cents tunnipõhise tipptunni ja liikmesoodustusega, migratsioon 0003
| * red: tipptunni ja liikmesoodustusega hinnaarvutus
|/
*   Merge feature/tuhista-broneering: F2 tühista broneering
|\
| * refactor: tühistamise kontroll, laadimine (joinedload) ja teavitus eraldi meetoditesse
| * green: Refund mudel, migratsioon 0002 ja BookingService.cancel transaktsiooniga
| * red: tühistamine 24h enne algust teeb tagasimakse ja saadab e-kirja, hiljem annab vea
|/
*   Merge feature/broneeri-valjak: F1 broneeri väljak
...
```

## Struktuur

```
src/booking/
  db.py         ühendus, Base, SQLite FK sisselülitus
  models.py     Court, Member, Booking, Refund
  services.py   BookingService (F1 book, F2 cancel)
  pricing.py    F3 price_cents
  ports.py      Clock, IdProvider, Notifier + päris teostused
  errors.py     BookingError, CourtAlreadyBooked, CancellationTooLate
migrations/versions/   0001, 0002, 0003
tests/          conftest.py (fixture'id, mock'id), factories.py, test_f1_*, test_f2_*, test_f3_*
```
