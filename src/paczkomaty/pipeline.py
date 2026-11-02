"""Caly przebieg od danych do aplikacji: zasieg -> hurtownia dbt -> model -> lokalizacje.

Zakada, ze dzisiejszy zrzut sieci juz jest (paczkomaty.zrzut). Zrodla, ktore zmieniaja sie rzadko, leza
w data/zrodla: ludnosc Kontur (stala), ludnosc powiatow z GUS (raz w roku) i dane OSM (odswiezane co tydzien, zeby nie obciazac Overpass).
Uruchomienie: uv run python -m paczkomaty.pipeline
"""

import shutil
import time
from collections.abc import Callable
from pathlib import Path

import pandas as pd

from paczkomaty import hurtownia, lokalizacje, model
from paczkomaty.dane import agreguj_res8, zapisz_agregaty, zbuduj_heksagony
from paczkomaty.eksport import eksportuj_wyniki
from paczkomaty.gus import pobierz_ludnosc_powiatow
from paczkomaty.ludnosc import pobierz_kontur, wczytaj_kontur
from paczkomaty.osm import pobierz_automaty_osm, pobierz_punkty_osm
from paczkomaty.pokrycie import na_res9

PROJEKT = Path(__file__).resolve().parents[2]
DANE = PROJEKT / "data"
ZRODLA = DANE / "zrodla"
OSM_DNI = 7


def czy_aktualny(plik: Path, dni: float | None) -> bool:
    """Plik istnieje i (jesli podano termin) nie jest starszy niz `dni`."""
    return plik.exists() and (dni is None or time.time() - plik.stat().st_mtime < dni * 86400)


def ludnosc_gus(zrodla: Path, agregaty: Path,
                pobierz: Callable[[], pd.DataFrame] = pobierz_ludnosc_powiatow) -> None:
    """Ludnosc powiatow z GUS: zmienia sie raz w roku, wiec trzymamy ja w zrodlach i nie pytamy BDL
    przy kazdym uruchomieniu (API odrzuca zbyt czeste zapytania z adresow GitHub Actions, HTTP 429)."""
    plik = zrodla / "ludnosc_gus_powiaty.parquet"
    if not plik.exists():
        zrodla.mkdir(parents=True, exist_ok=True)
        pobierz().to_parquet(plik, index=False)
    agregaty.mkdir(parents=True, exist_ok=True)
    shutil.copy(plik, agregaty / plik.name)  # stad czyta hurtownia (dbt)


def przygotuj_zrodla() -> None:
    ZRODLA.mkdir(parents=True, exist_ok=True)
    ludnosc = ZRODLA / "ludnosc_res8.parquet"
    if not czy_aktualny(ludnosc, None):
        wczytaj_kontur(pobierz_kontur(DANE / "surowe" / "kontur_population_PL_20231101.gpkg")).to_parquet(ludnosc)
    if not czy_aktualny(ZRODLA / "osm_automaty.parquet", OSM_DNI):
        pobierz_automaty_osm().to_parquet(ZRODLA / "osm_automaty.parquet", index=False)
    if not czy_aktualny(ZRODLA / "osm_punkty.parquet", OSM_DNI):
        pobierz_punkty_osm().to_parquet(ZRODLA / "osm_punkty.parquet", index=False)
    ludnosc_gus(ZRODLA, DANE / "agregaty")


def przelicz_zasieg() -> Path:
    """Odleglosc mieszkancow do paczkomatow z najnowszego zrzutu -> agregaty/heksagony_res8.parquet."""
    paczkomaty = pd.read_parquet(sorted((DANE / "zrzuty").glob("inpost_????-??-??.parquet"))[-1])
    ludnosc = pd.read_parquet(ZRODLA / "ludnosc_res8.parquet")
    konkurencja = pd.read_parquet(ZRODLA / "osm_automaty.parquet")
    res9 = zbuduj_heksagony(paczkomaty, na_res9(ludnosc))
    return zapisz_agregaty(agreguj_res8(res9, paczkomaty, konkurencja), DANE / "agregaty")


def main() -> None:
    przygotuj_zrodla()
    print(f"zasieg: {przelicz_zasieg().relative_to(PROJEKT)}")
    hurtownia.main()
    model.main()
    lokalizacje.main()
    eksportuj_wyniki()


if __name__ == "__main__":
    main()
