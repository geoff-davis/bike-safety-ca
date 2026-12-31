"""The share control (``site/share.py``) and where the build puts it."""

from __future__ import annotations

import html
import re
from pathlib import Path
from urllib.parse import quote

import pytest

from bike_safety_ca.site import build, share


def test_the_control_offers_a_link_an_email_and_a_qr_code() -> None:
    made = share.control("https://example.org/exampleton/", "Exampleton | Bike safety")
    assert made.startswith('<details class="share-it"')
    assert f'<summary>{share.ICON}<span class="share-word">Share</span></summary>' in made
    assert 'value="https://example.org/exampleton/"' in made
    # The email has a subject and the link, and is sent to no one in particular.
    assert (
        'href="mailto:?subject=Exampleton%20%7C%20Bike%20safety&amp;'
        'body=https%3A//example.org/exampleton/"' in made
    )
    # Copy link shows only where the script finds a clipboard it may write to.
    assert '<button type="button" class="share-copy" hidden>Copy link</button>' in made
    assert 'role="img" aria-label="QR code for this page"' in made
    assert "@media print{.share-it{display:none!important}}" in made
    # Drawn here: nothing is fetched from another site.
    assert "src=" not in made and "http" not in made.replace("https://example.org", "").replace(
        "https%3A//example.org", ""
    ).replace("http://www.w3.org/2000/svg", "")


def test_without_an_address_there_is_no_qr_code() -> None:
    made = share.control("", "A page")
    assert "share-qr" not in made.split("<style>")[0] and 'value=""' in made


def test_fill_puts_the_control_in_its_slot_with_the_page_s_title() -> None:
    page = f"<html><head><title>A &amp; B</title></head><body>{share.SLOT}</body></html>"
    filled = share.fill(page, "https://example.org/a")
    assert share.SLOT not in filled and "subject=A%20%26%20B" in filled
    assert share.fill("<html></html>", "https://example.org/a") == "<html></html>"
    with pytest.raises(ValueError, match="more than one slot"):
        share.fill(share.SLOT * 2, "https://example.org/a")


def test_hidden_parts_stay_hidden_and_the_menu_fits_a_narrow_window() -> None:
    # SC-02: the buttons' display rule must not show a hidden Copy link; SC-03: on a
    # narrow window the menu spans the window rather than hanging off the button.
    made = share.control("https://example.org/a", "A")
    assert ".share-it [hidden]{display:none!important}" in made
    assert "typeof navigator.clipboard.writeText==='function'" in made
    assert "@media (max-width:480px){.share-menu{position:fixed;left:12px;right:12px;" in made
    # Wider, a wrapped bar can put the button at the left edge: the open menu is moved
    # back inside the window, on opening and on a resize.
    assert "if(r.left<12)m.style.right=(r.left-12)+'px'" in made
    assert "addEventListener('resize',fit)" in made
    assert "else tell('');fit()}" in made


def test_a_deck_keeps_share_when_stacked_and_leaves_its_keys_alone() -> None:
    # SC-01: the stacked deck hides its slide buttons but not Share; SC-04: a key
    # pressed in the share control does not turn the slide.
    from bike_safety_ca.site import deck

    assert ".on nav.deck>:not(.share-it){display:none}" in deck.STYLE
    assert "if(ev.target.closest&&ev.target.closest('.share-it'))return;" in deck.SCRIPT


def test_a_page_with_a_message_offers_it_to_city_staff_and_others_do_not() -> None:
    # A city page's message says what the page offers, with no corners named and nothing
    # asked (Geoff, 2026-12-17), opened in the sender's email app to edit.
    from urllib.parse import unquote

    subject, said = share.city_letter("Town & Co", comparison=True, schools=False)
    assert subject == "A bike safety map of Town & Co that may be useful"
    page = (
        f"<html><head><title>Town | Site</title>{share.letter_tag(said, subject)}</head>"
        f"<body>{share.SLOT}</body></html>"
    )
    made = share.fill(page, "https://example.org/town/")
    found = re.search(
        r'<a class="share-staff" href="([^"]+)">Share this page with city staff</a>', made
    )
    assert found
    href = html.unescape(found.group(1))
    assert href.startswith("mailto:?subject=" + quote(subject) + "&body=")
    body = unquote(href.split("&body=", 1)[1])
    assert body == (
        "Hello,\n\nI came across safercorners.org, which maps reported bike crashes in Town & Co"
        " using the state's public crash records. I thought it might be useful in your work on"
        " street safety.\n\nThe Town & Co page shows where bike crashes have been reported and"
        " which intersections have had more crashes than similar ones.\n\n"
        "https://example.org/town/\n\nIf anything on it looks"
        " wrong or out of date, the people who run it would like to know:"
        " info@safercorners.org.\n\nThank you for your work on safer streets in Town & Co.\n"
    )
    assert "children are likely to take to school" in share.city_letter("T", True, True)[1]
    # Only what the page has: no comparison or school routes claimed without them.
    assert (
        "The T page shows where bike crashes have been reported.\n"
        in share.city_letter("T", False, False)[1]
    )
    assert (
        "reported, which intersections have had more crashes than similar ones, and the routes"
        in share.city_letter("T", True, True)[1]
    )
    # The page's own small link (for phones, whose Share skips the menu) opens the same.
    here = share.fill(page.replace(share.SLOT, share.SLOT + share.STAFF_SLOT), "https://e.org/")
    assert (
        f'<a class="share-staff-here" href="{html.escape(share.staff_href("https://e.org/", subject, said))}">'
        in here
    )
    assert share.STAFF_SLOT not in here
    # With no address the link's paragraph goes.
    assert share.LINK not in share.letter(said, "") and "\n\n\n" not in share.letter(said, "")
    plain = share.fill(
        page.replace(share.letter_tag(said, subject), "").replace(
            share.SLOT, share.SLOT + share.STAFF_SLOT
        ),
        "https://example.org/",
    )
    assert "share-staff" not in plain and "Email the link" in plain
    assert share.STAFF_SLOT not in plain


def test_the_build_fills_a_page_with_only_the_link_to_the_message(tmp_path: Path) -> None:
    # ET-02: a page with the on-page link's slot and no Share slot is still filled.
    page = tmp_path / "a" / "index.html"
    page.parent.mkdir()
    said = share.letter_tag("Two corners.")
    page.write_text(
        f"<html><head><title>T</title>{said}</head><body>{share.STAFF_SLOT}</body></html>"
    )
    build.add_share(tmp_path, "https://example.org")
    text = page.read_text()
    assert share.STAFF_SLOT not in text and 'class="share-staff-here"' in text


def test_a_report_has_no_share_control_and_no_public_address(tmp_path: Path) -> None:
    """Reports are private: an address on the site for one would open nothing."""
    text = (
        '<html><head><title>T</title><meta property="og:title" content="T"></head>'
        f"<body>{share.SLOT}{share.STAFF_SLOT}</body></html>"
    )
    reports = [
        f"town/report/{x}"
        for x in ("index.html", "advocate.html", "briefing.html", "slides/index.html")
    ]
    public = ["town/index.html", "town/deck/index.html", "report/index.html"]
    for rel in reports + public:
        (tmp_path / rel).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / rel).write_text(text)
    build.add_share(tmp_path, "https://example.org")
    build.add_addresses(tmp_path, "https://example.org")
    listed = build.sitemap(tmp_path, "https://example.org")
    for rel in reports:
        page = (tmp_path / rel).read_text()
        assert "example.org" not in page and "share" not in page
    assert "/town/report" not in listed
    # Every other page keeps its control and its address, one named "report" too.
    for rel in public:
        page = (tmp_path / rel).read_text()
        assert 'class="share-it"' in page and 'rel="canonical"' in page
        assert build.address("https://example.org", rel) in listed
