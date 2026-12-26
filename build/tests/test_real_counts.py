"""Optional snapshot of the real ledger counts (Plan 05 section 10.3), updated 2026-12-06 for the two new Shu Kuu bottles, and 2026-12-25 when Miyakanbai Hi no Shizuku moved from Sake to Liqueur, and 2026-12-26 for the new Kagura Leap Super Frozen Ruri (Sake 299 to 300, drinks 350 to 351). Skipped when the ledger is absent."""
from pathlib import Path

import pytest

from liquid.pipeline import run

SHIP = Path(__file__).resolve().parents[2]
LEDGER = SHIP.parent / "Drinks Ledger.xlsx"


@pytest.mark.skipif(not LEDGER.exists(), reason="real ledger not available")
def test_real_counts(tmp_path):
    ship = tmp_path / "Ship"
    (ship / "content").mkdir(parents=True)
    res = run(ship, ledger_path=LEDGER, photos_dir=SHIP.parent / "Photos", new_dir=tmp_path / "New", check=True)
    assert res.exit_code == 0, res.issues.errors
    c = res.summary["counts"]
    assert c["drinks"] == 351
    assert c["categories"] == {"Sake": 300, "Fermented Beverages": 19, "Umeshu": 3, "Liqueur": 3, "Wine": 12,
                               "Spirits": 11, "Cocktails": 3}
    assert c["unshelved"] == 0
    assert sum(c["categories"].values()) == 351
