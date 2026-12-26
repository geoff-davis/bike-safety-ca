"""Where the reports point readers: the project, and the pages that explain its methods."""

from __future__ import annotations

REPO = "https://github.com/geoff-davis/bike-safety-ca"


def doc(name: str) -> str:
    """The address of a page in the project's ``docs/`` on GitHub."""
    return f"{REPO}/blob/main/docs/{name}"


MODEL_DOC = doc("forecasting_model.md")
WALKING_DOC = doc("walking_model.md")
# The site's plain-language page on the crash map, as its source reads on GitHub.
CRASH_DOC = f"{REPO}/blob/main/site/methods/crashes.md"
SHOWN = REPO.removeprefix("https://")  # how the address reads on paper
# Readers do not know the project's name: the line says what the address leads to.
MADE_WITH = f"*Source code, free and open source: [{SHOWN}]({REPO}).*"
