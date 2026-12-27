"""Walking maps in every city's settings, and city pages that say they have one."""

import json
from pathlib import Path

import pytest
import yaml
from test_few_crashes import CORNERS, _outputs, _ranking

from bike_safety_ca.config import load
from bike_safety_ca.site import build as site

ROOT = Path(__file__).parents[1]


def test_every_city_on_the_site_has_walking_turned_on() -> None:
    held = yaml.safe_load((ROOT / "site/cities.yaml").read_text())
    configs = {c["id"]: load(ROOT / "site" / c["config"]) for c in held["cities"]}
    assert len(configs) == 22
    assert [city for city, config in configs.items() if not config.walking] == []


@pytest.mark.parametrize("walking", [False, True])
def test_a_city_page_says_walking_only_with_a_walking_map(tmp_path: Path, walking: bool) -> None:
    config = _outputs(tmp_path)
    folder = tmp_path / "out" / "exampleton"
    _ranking(CORNERS[:2]).to_csv(folder / "ranking" / "intersection_ranking.csv", index=False)
    data = f"const DATA={json.dumps([{'si': None, 'y': 2020, 'sv': '4', 'la': True}] * 13)};"
    page = "<html><head></head><body>map<script>{}</script></body></html>"
    here = 'const BWHERE="biking";' if walking else ""
    (folder / "exampleton-crash-map.html").write_text(page.format(data + here))
    if walking:
        (folder / "exampleton-crash-map-walking.html").write_text(
            page.format(data + 'const BWHERE="walking";')
        )
    site.build(site.load(config, tmp_path), tmp_path / "site", thumbnails=False)
    text = (tmp_path / "site" / "exampleton" / "index.html").read_text()
    head = text[: text.index("</head>")]
    title = "Exampleton: biking and walking crashes" if walking else "Exampleton"
    assert f"<title>{title} | " in head and "<h1>Exampleton</h1>" in text
    assert ("Where people biking and walking are hurt in Exampleton" in head) is walking
    if not walking:
        assert "walking" not in head.lower()
