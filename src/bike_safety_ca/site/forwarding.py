"""Where an address of the site's old name, bikesafetyca.org, is now.

Cloudflare forwards the old name with redirect rules. ``rules`` writes them from the same
lists ``forward`` reads, and a test keeps the copy in ``docs/guide.md`` ("Moving to
safercorners.org") the same, so the guide, the rules and the tests cannot disagree. The
free plan has no regular expressions, so the rules use ``starts_with`` and ``concat``.
"""

from __future__ import annotations

import re
from typing import NamedTuple

NEW_HOST = "safercorners.org"
NEW = f"https://{NEW_HOST}"
OLD_HOST = "bikesafetyca.org"
OLD_HOSTS = (OLD_HOST, f"www.{OLD_HOST}")
# Other names of the new site, forwarded to it with the path kept.
ALSO = (f"www.{NEW_HOST}", f"us.{NEW_HOST}")
PLACE = "ca"  # every old page about a place is about one in California
# Old paths that keep their place: these alone, and all that start with one of these.
SAME = ("/", "/sitemap.xml", "/robots.txt")
SAME_STARTS = ("/methods", "/how-to", "/credits", "/deck", "/images")
OLD_NAME = "Bike Safety CA"
NAME = "Safer Corners"


def stays(path: str) -> bool:
    """Whether an old path (no query) is at the same path on the new site."""
    return path in SAME or path.startswith(SAME_STARTS)


def forward(target: str) -> str:
    """The new whole address of an old path, which may end in a query, a fragment or both."""
    path = re.split(r"[?#]", target, maxsplit=1)[0]
    return NEW + ("" if stays(path or "/") else f"/{PLACE}") + target


class Rule(NamedTuple):
    name: str
    when: str  # the rule's expression
    to: str  # its dynamic target; the query string is kept by a tick box beside it


def rules() -> list[Rule]:
    """Cloudflare's redirect rules: two in the old name's zone, one in the new name's."""

    def hosts(names: tuple[str, ...]) -> str:
        return "http.host in {" + " ".join(f'"{n}"' for n in names) + "}"

    path = "http.request.uri.path"
    same = " or ".join(
        [f"{path} in {{" + " ".join(f'"{p}"' for p in SAME) + "}"]
        + [f'starts_with({path}, "{p}")' for p in SAME_STARTS]
    )
    old = hosts(OLD_HOSTS)
    return [
        Rule("Old name: same path", f"({old} and ({same}))", f'concat("{NEW}", {path})'),
        Rule("Old name: places", f"({old} and not ({same}))", f'concat("{NEW}/{PLACE}", {path})'),
        Rule("New site's other names", f"({hosts(ALSO)})", f'concat("{NEW}", {path})'),
    ]


# The old name in a page made before the move. Not in a style rule that compares a link's
# start with it (``build.away``): there it is one of the site's own addresses.
_OLD = re.compile(
    r"""(?<!\[href=")(?<!\[href\^=")(?<![\w@./-])(?P<scheme>https?://)?(?:www\.)?"""
    + re.escape(OLD_HOST)
    + r"""(?![\w-]|\.\w)(?P<path>/[^\s"'<>()\\]*)?"""
)


def renamed(text: str) -> str:
    """``text`` with the site's old name and addresses as they are now. The crash maps, route
    maps and hospital reports in ``output/`` are drawn before the site is built, and some
    say the old name."""

    def now(found: re.Match[str]) -> str:
        there = forward(found["path"]) if found["path"] else NEW
        return there if found["scheme"] else there.removeprefix("https://")

    if OLD_HOST in text:
        text = _OLD.sub(now, text.replace(f"@{OLD_HOST}", f"@{NEW_HOST}"))
    return text.replace(OLD_NAME, NAME)
