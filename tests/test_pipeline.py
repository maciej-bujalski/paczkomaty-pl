"""Testy pipeline'u: kiedy odswiezac zrodla."""

import os
import time

from paczkomaty.pipeline import czy_aktualny


def test_czy_aktualny(tmp_path):
    plik = tmp_path / "osm.parquet"
    assert not czy_aktualny(plik, dni=7)  # brak pliku

    plik.write_text("x")
    assert czy_aktualny(plik, dni=7)

    osiem_dni_temu = time.time() - 8 * 86400
    os.utime(plik, (osiem_dni_temu, osiem_dni_temu))
    assert not czy_aktualny(plik, dni=7)
    assert czy_aktualny(plik, dni=None)  # zrodla bez terminu waznosci (Kontur): wystarczy, ze jest


def test_ludnosc_gus_z_pamieci_podrecznej_bez_pytania_gus(tmp_path):
    import pandas as pd

    from paczkomaty.pipeline import ludnosc_gus

    zrodla, agregaty = tmp_path / "zrodla", tmp_path / "agregaty"
    zrodla.mkdir()
    pd.DataFrame({"powiat": ["Kraków"], "ludnosc_gus": [800000]}).to_parquet(zrodla / "ludnosc_gus_powiaty.parquet")

    def nie_pytaj():
        raise AssertionError("GUS nie powinien byc odpytywany")

    ludnosc_gus(zrodla, agregaty, pobierz=nie_pytaj)

    assert pd.read_parquet(agregaty / "ludnosc_gus_powiaty.parquet")["ludnosc_gus"].tolist() == [800000]


def test_ludnosc_gus_pobiera_gdy_brak(tmp_path):
    import pandas as pd

    from paczkomaty.pipeline import ludnosc_gus

    ludnosc_gus(tmp_path / "z", tmp_path / "a", pobierz=lambda: pd.DataFrame({"ludnosc_gus": [1]}))

    assert (tmp_path / "z" / "ludnosc_gus_powiaty.parquet").exists()
    assert (tmp_path / "a" / "ludnosc_gus_powiaty.parquet").exists()
