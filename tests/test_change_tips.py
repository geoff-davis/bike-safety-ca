"""The line "Know of a change here, built or planned? Tell us." (``site.change_tips``)."""

from __future__ import annotations

import html
import re
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import pytest

from bike_safety_ca.site import build, change_tips

TO = "info@example.org"
PLACE = "O'Hara St / 1st Ave & Elm, Madeup"


def _mail(said: str) -> tuple[str, str, str]:
    """Whom the line's email is to, its subject and its body."""
    found = re.search(r'href="(mailto:[^"]*)"', said)
    assert found
    parts = urlsplit(html.unescape(found[1]))
    query = parse_qs(parts.query)
    return parts.path, query["subject"][0], query["body"][0]


def test_a_name_with_an_apostrophe_a_slash_and_an_ampersand_arrives_whole() -> None:
    said = change_tips.line(TO, PLACE, "https://example.org/a/b.html", "../")
    to, subject, body = _mail(said)
    assert to == TO and subject == f"Street change: {PLACE}"
    assert body.startswith(f"{PLACE}\r\nhttps://example.org/a/b.html\r\n")
    assert all(q in body for q in ("1. What", "2. When", "3. Is there"))
    assert len(html.unescape(said)) < 1200  # some phones' mail apps cut a long link
    # The link says where, for someone who hears it alone; the address is there to read.
    assert f'aria-label="{html.escape(f"Tell us about a change at {PLACE}, by email")}"' in said
    assert f"</a> at {TO}." in said and 'href="../how-to/street-data.html#tell-us"' in said


@pytest.mark.parametrize("contact", ["", "Ask the city"])
def test_a_site_with_no_email_address_has_no_line(contact: str, tmp_path: Path) -> None:
    assert change_tips.line(contact, PLACE, "x", "../") == ""
    page = tmp_path / "crash-map.html"
    page.write_text("<body>function cornerCard(</body>")
    assert not change_tips.add(page, contact, "Madeup", "../")
    assert page.read_text() == "<body>function cornerCard(</body>"


def test_the_crash_map_is_given_the_line_once_and_a_name_cannot_end_its_script(
    tmp_path: Path,
) -> None:
    page = tmp_path / "crash-map.html"
    page.write_text("<body>function cornerCard(</body></html>")
    assert change_tips.add(page, TO, "</script>Madeup", "../")
    text = page.read_text()
    assert text.count("</script>") == 1 and text.endswith("</script></body></html>")
    assert "@media print{.tell{display:none}}" in text
    # Each map says which of the two it is.
    assert '"biking": "biking map"' in text and '"walking": "walking map"' in text


def test_no_line_on_paper() -> None:
    style = (Path(build.__file__).parent / "style.css").read_text()
    assert "@media print { .tell { display: none; } }" in style


def test_the_rules_are_on_the_page_the_line_leads_to() -> None:
    page = (Path(__file__).parents[1] / "site" / "street-data.md").read_text()
    rules = page[page.index("## Tell us") :]
    for said in ("Nothing is added automatically", "source", "four years", "publish who sent it"):
        assert said in rules
