"""A small hand-made copy of the source file, so unit tests need no download."""
import pandas as pd
import pytest

from credit_risk import transform

COLUMNS = list(transform.RENAME)

# A typical applicant (raw integer codes, as in SouthGermanCredit.asc).
DEFAULTS = {
    "laufkont": 4, "laufzeit": 12, "moral": 2, "verw": 3, "hoehe": 2000, "sparkont": 1, "beszeit": 3,
    "rate": 4, "famges": 3, "buerge": 1, "wohnzeit": 2, "verm": 1, "alter": 35, "weitkred": 3, "wohn": 2,
    "bishkred": 1, "beruf": 3, "pers": 2, "telef": 1, "gastarb": 2, "kredit": 1,
}


def row(**overrides) -> dict:
    r = dict(DEFAULTS)
    r.update(overrides)
    return {k: str(v) for k, v in r.items()}


RAW_ROWS = [
    # 1: no checking account, past delays, long big loan, young -> default
    row(laufkont=1, moral=0, laufzeit=48, hoehe=9000, alter=22, verw=0, beszeit=2, kredit=0),
    # 2: overdrawn account, critical history, repairs -> default
    row(laufkont=2, moral=1, verw=6, laufzeit=24, hoehe=3500, alter=30, kredit=0),
    # 3: no checking account, co-applicant -> default
    row(laufkont=1, buerge=2, laufzeit=30, hoehe=6500, alter=45, verm=4, wohn=3, kredit=0),
    # 4: typical good applicant (all defaults) -> repaid
    row(),
    # 5: healthy account, clean history, new car -> repaid
    row(moral=4, verw=1, hoehe=5000, laufzeit=18, sparkont=5, alter=50, beszeit=5),
    # 6: small account, guarantor, furniture -> repaid
    row(laufkont=3, buerge=3, hoehe=1200, laufzeit=6, alter=62, famges=4),
    # 7: no checking account but clean history -> repaid
    row(laufkont=1, moral=4, hoehe=1500, laufzeit=12, alter=26, famges=2, gastarb=1),
    # 8: business loan, long -> repaid
    row(verw=10, laufzeit=36, hoehe=7000, alter=40, rate=1, weitkred=1),
]


@pytest.fixture
def raw() -> pd.DataFrame:
    return pd.DataFrame(RAW_ROWS)[COLUMNS]


@pytest.fixture
def loans(raw) -> pd.DataFrame:
    return transform.clean(raw)


@pytest.fixture
def big(loans) -> pd.DataFrame:
    """The 8 test loans repeated 10x with new IDs, enough rows for 5-fold CV."""
    parts = []
    for i in range(10):
        p = loans.copy()
        p["loan_id"] = p["loan_id"] + 100 * i
        parts.append(p)
    return pd.concat(parts, ignore_index=True)
