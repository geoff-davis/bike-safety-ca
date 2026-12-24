"""Street names outside English: every script keeps its names, and reports match the map."""

from __future__ import annotations

import json
import unicodedata

import geopandas as gpd
import pandas as pd
import pytest
from shapely.geometry import LineString, Point, box

from crash_corners import languages
from crash_corners.junctions import assign_crashes, build_junctions
from crash_corners.languages import ANY, LocalNames
from crash_corners.names import ENGLISH, StreetKeys, StreetNames

# The mapped name and other ways a report may write it.
SAME = [
    ("FINNISH", "Hämeentie", ["HÄMEENTIE", "HAMEENTIE", "Hämeent."]),
    ("FINNISH", "Leevi Madetojan katu", ["LEEVI MADETOJAN KATU", "Leevi Madetojan"]),
    ("SWEDISH", "Kungsgatan", ["KUNGSGATAN", "Kungsg."]),
    ("SWEDISH", "Sankt Eriksgatan", ["S:t Eriksg.", "ST ERIKSGATAN"]),
    ("DANISH", "Nørrebrogade", ["NØRREBROGADE", "Noerrebrogade", "Nørrebrog."]),
    ("DANISH", "H.C. Andersens Boulevard", ["HC ANDERSENS BOULEVARD"]),
    ("NORWEGIAN", "Åsengata", ["ÅSENGATA", "Aasengata", "Åsengt."]),
    ("GERMAN", "Königstraße", ["Königstr.", "KOENIGSTR", "KÖNIGSTRASSE"]),
    ("GERMAN", "Karl-Marx-Straße", ["KARL MARX STR"]),
    ("GERMAN", "Berliner Straße", ["BERLINER STR.", "Berliner"]),
    ("GERMAN", "Straße des 17. Juni", ["STR. DES 17. JUNI"]),
    ("DUTCH", "Kinkerstraat", ["KINKERSTR.", "kinkerstr"]),
    ("DUTCH", "Museumplein", ["Museumpln.", "MUSEUMPLN"]),
    ("DUTCH", "Museum plein", ["Museum pln.", "MUSEUM PLN"]),
    ("DUTCH", "Vondellaan", ["Vondelln.", "VONDELLN"]),
    ("GERMAN", "Hauptstraße", ["Hauptst\u00adr.", "Haupt\u00adstraße", "HAUPT\u200bSTR"]),
    ("FRENCH", "Rue de l'Église", ["R. EGLISE", "R DE L EGLISE", "Église (Rue de l')"]),
    ("FRENCH", "Boulevard Saint-Michel", ["BD ST MICHEL", "bd. St-Michel"]),
    ("SPANISH", "Calle Mayor", ["C/MAYOR", "C/ Mayor", "MAYOR"]),
    ("SPANISH", "Avenida de la Constitución", ["AVDA CONSTITUCION"]),
    ("PORTUGUESE", "Praça da Figueira", ["PC. FIGUEIRA", "PRACA DA FIGUEIRA"]),
    ("ITALIAN", "Corso Buenos Aires", ["C.SO BUENOS AIRES"]),
    ("ITALIAN", "Viale dell'Università", ["V.LE UNIVERSITA'", "VIALE UNIVERSITÀ"]),
    ("POLISH", "Długa", ["UL.DLUGA", "ul. Długa"]),
    ("UKRAINIAN", "вулиця Хрещатик", ["ВУЛ. ХРЕЩАТИК", "Хрещатик"]),
    ("RUSSIAN", "улица Ленина", ["УЛ.ЛЕНИНА", "Ленина ул."]),
    ("RUSSIAN", "Берёзовая улица", ["ул. Березовая"]),
    ("RUSSIAN", "Невский проспект", ["Невский пр-кт", "ПР. НЕВСКИЙ"]),
    ("ANY", "Λεωφόρος Συγγρού", ["ΛΕΩΦΟΡΟΣ ΣΥΓΓΡΟΥ"]),
    ("ANY", "شارع ٢٦ يوليو", ["شارع 26 يوليو"]),
    ("ANY", "中山路１段", ["中山路1段"]),
]
# Streets that must not be taken for each other.
APART = [
    ("FINNISH", "Kirkkokatu", "Kirkkotie"),
    ("FINNISH", "Saarentie", "Säärentie"),
    ("SWEDISH", "Stora torg", "Stora gatan"),
    ("GERMAN", "Berliner Straße", "Berliner Platz"),
    ("FRENCH", "Rue de Paris", "Avenue de Paris"),
    ("FRENCH", "Rue D", "Rue L"),
    ("SPANISH", "Calle Este", "Calle Norte"),
    ("SPANISH", "Calle 5", "Avenida 5"),
    ("SPANISH", "Barrio C", "Calle Barrio"),
    ("PORTUGUESE", "Rua A", "Rua O"),
    ("ANY", "ถนนข้าวสาร", "ถนนขาวสาร"),
    ("ANY", "がけ通り", "かけ通り"),
    ("ANY", "улица Майская", "улица Маиская"),
]
WHOLE = [
    "Λεωφόρος Συγγρού",
    "शिवाजी मार्ग",
    "中山路",
    "شارع الملك",
    "רחוב הרצל",
    "ถนนสุขุมวิท",
    "ガーデン通り",
    "세종대로",
]
RULES = {k: v for k, v in vars(languages).items() if isinstance(v, LocalNames)}


@pytest.mark.parametrize(("rules", "mapped", "reports"), SAME)
def test_a_report_matches_the_mapped_name(rules: str, mapped: str, reports: list[str]) -> None:
    key = RULES[rules].road_key
    assert key(mapped)
    assert {r: key(r) for r in reports} == dict.fromkeys(reports, key(mapped))


@pytest.mark.parametrize(("rules", "one", "other"), APART)
def test_two_streets_stay_two(rules: str, one: str, other: str) -> None:
    assert RULES[rules].street_key(one) != RULES[rules].street_key(other)


@pytest.mark.parametrize("name", WHOLE)
def test_any_script_keeps_its_words(name: str) -> None:
    for key in (ANY.street_key(name), ANY.road_key(name)):
        assert len(key.split()) == len(name.split())
    assert ANY.street_key(name) == unicodedata.normalize("NFKC", name).upper()


@pytest.mark.parametrize("rules", RULES)
def test_every_name_has_a_key_that_gives_itself_back(rules: str) -> None:
    names = RULES[rules]
    more = [
        "La Rue Neuve",
        "Rue",
        "Rue de la Place",
        "Grande Rue",
        "Calle C",
        "(Rue)",
        "Ул. 8 Марта",
    ]
    for name in [n for _, mapped, reports in SAME for n in (mapped, *reports)] + more:
        key = names.street_key(name)
        assert key, name
        assert names.street_key(key) == key, name
        assert names.road_key(key) == names.road_key(name), name
        assert names.street_key(unicodedata.normalize("NFD", name)) == key, name


@pytest.mark.parametrize("missing", [None, float("nan"), pd.NA, "", " - "])
def test_a_missing_name_is_no_name(missing: object) -> None:
    assert ANY.road_key(missing) == ANY.street_key(missing) == ""


def test_a_torg_is_not_a_shortened_gatan() -> None:
    assert languages.SWEDISH.street_key("Hötorg") == "HÖTORG"
    assert languages.SWEDISH.road_key("Höt.") != languages.SWEDISH.road_key("Hötorg")


def test_one_street_with_its_type_and_without_joins() -> None:
    names = languages.UKRAINIAN
    keys = [names.street_key(n) for n in ("вулиця Хрещатик", "Хрещатик", "площа Ринок")]
    assert names.joined(keys)[keys[1]] == keys[0]
    assert names.one_name_each("вулиця Хрещатик / Хрещатик") == "вулиця Хрещатик"


def test_streets_that_differ_only_in_accents_are_not_joined() -> None:
    names = languages.SPANISH
    keys = [names.street_key(n) for n in ("Pena", "Peña", "Calle Peña")]
    assert names.road_key(keys[0]) == names.road_key(keys[1])
    assert names.joined(keys) == {keys[0]: keys[0], keys[1]: keys[2], keys[2]: keys[2]}


def test_english_reads_accents_unless_told_not_to() -> None:
    assert ENGLISH.street_key("Peña Road") == ENGLISH.street_key("PENA RD") == "PENA ROAD"
    assert ENGLISH.corridor("Peña Road") == "Pena"
    assert StreetNames(read_accents=False).road_key("Peña Road") == "PE A"


def _placed(
    streets: list[tuple[str, list[tuple[float, float]], list[int]]],
    reports: list[tuple[str, str, float]],
    names: StreetKeys,
) -> list[str]:
    """The corner each report goes to, from (street, cross street, metres along the first)."""
    ways = gpd.GeoDataFrame(
        {
            "osm_id": range(len(streets)),
            "name": [name for name, _, _ in streets],
            "highway": "residential",
            "lanes": None,
            "node_ids": [json.dumps(nodes) for _, _, nodes in streets],
        },
        geometry=[LineString(line) for _, line, _ in streets],
        crs=32636,
    )
    crashes = gpd.GeoDataFrame(
        {
            "crash_id": list(range(len(reports))),
            "street": [street for street, _, _ in reports],
            "cross_street": [cross for _, cross, _ in reports],
            "at_intersection": True,
            "off_point_m": pd.array([None] * len(reports), dtype="Float64"),
        },
        geometry=[Point(x, 0) for _, _, x in reports],
        crs=32636,
    )
    corners, keys = build_junctions(ways, box(-50, -100, 350, 100), names=names)
    assert len(corners) == 2
    hits = assign_crashes(crashes, corners.geometry, keys, names=names)
    return [corners.name[i] for i in hits.site.sort_index()]


def _grid(along: str, first: str, second: str):
    """A street with two others across it, 100 m apart."""
    return [
        (along, [(0, 0), (100, 0), (200, 0), (300, 0)], [1, 2, 3, 4]),
        (first, [(100, -90), (100, 0), (100, 90)], [5, 2, 6]),
        (second, [(200, -90), (200, 0), (200, 90)], [7, 3, 8]),
    ]


def test_crashes_go_to_the_corner_they_name_not_the_nearer_one() -> None:
    german = _grid("Königstraße", "Müllerstraße", "Schloßweg")
    reports = [("KOENIGSTR.", "MUELLERSTR.", 160.0), ("Königstr.", "SCHLOSSWEG", 140.0)]
    assert _placed(german, reports, languages.GERMAN) == [
        "Königstraße / Müllerstraße",
        "Königstraße / Schloßweg",
    ]


@pytest.mark.parametrize(
    ("rules", "along", "far", "near", "report"),
    [
        ("DUTCH", "Kerkstraat", "Museumplein", "Vondellaan", ("KERKSTR", "Museumpln.")),
        ("GERMAN", "Hauptstraße", "Schloßweg", "Ringweg", ("Hauptst\u00adr.", "SCHLOSSWEG")),
    ],
)
def test_a_short_ending_still_places_the_crash(
    rules: str, along: str, far: str, near: str, report: tuple[str, str]
) -> None:
    corner = _placed(_grid(along, far, near), [(*report, 160.0)], RULES[rules])
    assert corner == [f"{along} / {far}"]


def test_english_rules_cannot_place_by_ukrainian_names() -> None:
    ukrainian = _grid("вулиця Довга", "вулиця Перша", "вулиця Друга")
    reports = [("ВУЛ. ДОВГА", "ДРУГА", 145.0)]
    assert _placed(ukrainian, reports, languages.UKRAINIAN) == ["вулиця Довга / вулиця Друга"]
    assert _placed(ukrainian, reports, ENGLISH) == []


def test_the_naming_rules_must_be_given() -> None:
    with pytest.raises(TypeError, match="names"):
        build_junctions(gpd.GeoDataFrame(), box(0, 0, 1, 1))  # type: ignore[call-arg]
