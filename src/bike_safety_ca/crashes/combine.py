"""Join the crash tables of two or more counties into one folder.

A city on a county line (Palo Alto, beside San Mateo County) needs its
neighbours' crashes in its tables. Each county's tables are built on their own
(``python -m bike_safety_ca.crashes``, one ``ccrs_county_code`` each); this
joins the built tables, file by file, so the city's commands read them as one:

    python -m bike_safety_ca.crashes.combine \\
        --tables data/processed/santa_clara_all/crashes \\
        --tables data/processed/san_mateo_all/crashes \\
        --out data/processed/palo_alto_margin/crashes

Every table (``*.parquet``) found in each folder is joined; a table missing from
any folder is left out, and named. Two counties never share a crash, so a crash
id met twice in a joined crash table stops the command: the folders overlap.

Build each county's ``merge`` step with the city's street table (``--streets``)
first: without one, crashes reported by street names alone have no position.
"""

from __future__ import annotations

import argparse
import json
import logging
import re
import shutil
import tempfile
from pathlib import Path
from typing import cast

import geopandas as gpd
import pandas as pd

log = logging.getLogger(__name__)

# The columns that name one crash in a crash table, in the order looked for.
CRASH_IDS = (
    "crash_id",
    "merged_id",
    "ccrs_collision_id",
    "CASE_ID",
    "case_id",
    "COLLISION_ID",
    "collision_id",
)

# A table written in several coordinate systems ends in the system's number
# (``crashes_merged_26910.parquet``); one table, whichever folder holds which.
TAG = re.compile(r"_\d+$")


def _table(path: Path) -> str:
    return TAG.sub("", path.stem)


def _read(path: Path) -> pd.DataFrame:
    """A table as written: with its geometry and coordinate system when it has them."""
    try:
        return gpd.read_parquet(path)
    except ValueError:  # a plain table, with no geometry
        return pd.read_parquet(path)


def _joined(parts: list[pd.DataFrame]) -> pd.DataFrame:
    first = parts[0]
    if isinstance(first, gpd.GeoDataFrame):
        if not all(isinstance(p, gpd.GeoDataFrame) for p in parts):
            raise ValueError("a table has a geometry in one folder and none in another")
        geo = [cast(gpd.GeoDataFrame, p) for p in parts]
        crs = first.crs
        if any(p.crs != crs for p in geo) and (crs is None or any(p.crs is None for p in geo)):
            raise ValueError("a table has a coordinate system in one folder and none in another")
        same = [p if p.crs == crs or crs is None else p.to_crs(crs) for p in geo]
        both = pd.concat(same, ignore_index=True)
        return gpd.GeoDataFrame(both, geometry=first.geometry.name, crs=first.crs)
    return pd.concat(parts, ignore_index=True)


def combine(folders: list[Path], out: Path) -> dict[str, list[int]]:
    """Join the tables in ``folders`` into ``out``; the rows each folder gave, by table."""
    if len(folders) < 2:
        raise ValueError("give two folders of crash tables or more")
    if any(f.resolve() == out.resolve() for f in folders):
        raise ValueError("write the joined tables to a folder of their own")
    if out.exists() and any(out.iterdir()):
        raise ValueError(f"{out} is not empty: write the joined tables to a new folder")
    files = [
        {_table(p): sorted(f.glob(f"{_table(p)}*.parquet")) for p in f.glob("*.parquet")}
        for f in folders
    ]
    if not all(files):
        empty = [str(f) for f, n in zip(folders, files, strict=True) if not n]
        raise ValueError(f"no tables in {', '.join(empty)}")
    shared = set.intersection(*(set(n) for n in files))
    for name in sorted(set.union(*(set(n) for n in files)) - shared):
        log.warning("%s is not in every folder: left out", name)
    # Written to a new folder of this run's own beside ``out`` and moved there only once every table is
    # joined and checked, so a failed join leaves nothing half written.
    out.parent.mkdir(parents=True, exist_ok=True)
    partial = Path(tempfile.mkdtemp(prefix=f"{out.name}.partial-", dir=out.parent))
    counts: dict[str, list[int]] = {}
    try:
        for table in sorted(shared):
            # Each file of the first folder (one per coordinate system), with the same
            # table from each other folder: the file of that name, else any of the table.
            for first in [p for p in files[0][table] if _table(p) == table]:
                parts = [_read(first)]
                for held in files[1:]:
                    same = [p for p in held[table] if p.name == first.name]
                    parts.append(_read((same or [p for p in held[table] if _table(p) == table])[0]))
                both = _joined(parts)
                key = next((k for k in CRASH_IDS if k in both.columns), None)
                if "crashes" in table and key is not None and both[key].duplicated().any():
                    raise ValueError(
                        f"{first.name}: {int(both[key].duplicated().sum())} crashes are in "
                        "more than one folder; the folders overlap"
                    )
                both.to_parquet(partial / first.name, index=False)
                counts[first.name] = [len(p) for p in parts]
        (partial / "combine_manifest.json").write_text(
            json.dumps({"folders": [str(f) for f in folders], "rows": counts}, indent=1)
        )
        if out.exists():
            out.rmdir()  # empty, checked above; another run's tables make this fail
        partial.rename(out)
    except BaseException:
        shutil.rmtree(partial, ignore_errors=True)
        raise
    return counts


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--tables", type=Path, action="append", required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    for name, rows in combine(args.tables, args.out).items():
        log.info("%s: %s rows", name, " + ".join(str(n) for n in rows))


if __name__ == "__main__":
    main()
