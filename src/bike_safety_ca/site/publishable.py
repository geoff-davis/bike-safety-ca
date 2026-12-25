"""Refuse to upload a site build that holds a city report or a findings deck.

    python -m bike_safety_ca.site.publishable output/site

The reports are built only with ``--reports`` and are kept off the public site.
``make preview`` and ``make publish`` run this just before the upload.
"""

from __future__ import annotations

import argparse
from pathlib import Path

REPORT = "report"  # a city's report, briefing, residents' version and deck are all in here


def private_files(site: Path) -> list[str]:
    """The files of a build that must not be uploaded, by their path in it."""
    return sorted(
        str(p.relative_to(site))
        for p in site.rglob("*")
        if p.is_file() and REPORT in p.relative_to(site).parts[:-1]
    )


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("site", type=Path)
    site: Path = parser.parse_args(argv).site
    if not (site / "index.html").is_file():
        raise SystemExit(f"{site} is not a site build: it has no index.html")
    if held := private_files(site):
        raise SystemExit(
            f"{site} holds {len(held)} report files (such as {held[0]}), which are not public:"
            " build it again without --reports"
        )


if __name__ == "__main__":
    main()
