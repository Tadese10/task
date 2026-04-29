from __future__ import annotations

from pathlib import Path

import duckdb
import typer

from .settings import SETTINGS


app = typer.Typer(add_completion=False)


BBOX = {"west": 3.79, "south": 50.31, "east": 4.26, "north": 50.76}
RELEASE = "2026-03-18.0"
HOUSE_NUMBER_PATTERN = r"(\d+[A-Za-z]?(?:[/\-][A-Za-z0-9]+)?)\s*$"


@app.command()
def download_overture_subset(
    release: str = RELEASE,
    out_dir: Path = SETTINGS.overture_dir,
    include_buildings: bool = False,
) -> None:
    """Download the Mons/Soignies Overture subset as normalized local parquet files."""
    out_dir.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect()
    con.install_extension("httpfs")
    con.load_extension("httpfs")
    con.install_extension("spatial")
    con.load_extension("spatial")

    _copy_places(con, release, out_dir / "places.parquet")
    _copy_addresses(con, release, out_dir / "addresses.parquet")
    if include_buildings:
        _copy_buildings(con, release, out_dir / "buildings.parquet")


def _overture_dataset_path(release: str, theme: str, overture_type: str) -> str:
    return f"s3://overturemaps-us-west-2/release/{release}/theme={theme}/type={overture_type}/*.parquet"


def _street_from_freeform(expression: str) -> str:
    return f"trim(regexp_replace({expression}, '\\s+{HOUSE_NUMBER_PATTERN}', ''))"


def _house_number_from_freeform(expression: str) -> str:
    return f"upper(regexp_extract({expression}, '{HOUSE_NUMBER_PATTERN}', 1))"


def _copy_places(con: duckdb.DuckDBPyConnection, release: str, output: Path) -> None:
    address_freeform = "addresses[1].freeform"
    con.execute(
        f"""
        COPY (
            SELECT
                id AS place_id,
                names.primary AS name,
                {_street_from_freeform(address_freeform)} AS street,
                {_house_number_from_freeform(address_freeform)} AS house_number,
                addresses[1].postcode AS postcode,
                addresses[1].locality AS locality,
                ST_Y(geometry) AS latitude,
                ST_X(geometry) AS longitude,
                categories.alternate AS categories,
                confidence,
                bbox
            FROM read_parquet('{_overture_dataset_path(release, "places", "place")}', hive_partitioning=1)
            WHERE bbox.xmin <= {BBOX["east"]}
              AND bbox.xmax >= {BBOX["west"]}
              AND bbox.ymin <= {BBOX["north"]}
              AND bbox.ymax >= {BBOX["south"]}
        ) TO '{output.as_posix()}' (FORMAT PARQUET)
        """
    )


def _copy_addresses(con: duckdb.DuckDBPyConnection, release: str, output: Path) -> None:
    con.execute(
        f"""
        COPY (
            SELECT
                id AS address_id,
                street,
                number AS house_number,
                postcode,
                postal_city AS locality,
                ST_Y(geometry) AS latitude,
                ST_X(geometry) AS longitude,
                bbox
            FROM read_parquet('{_overture_dataset_path(release, "addresses", "address")}', hive_partitioning=1)
            WHERE bbox.xmin <= {BBOX["east"]}
              AND bbox.xmax >= {BBOX["west"]}
              AND bbox.ymin <= {BBOX["north"]}
              AND bbox.ymax >= {BBOX["south"]}
        ) TO '{output.as_posix()}' (FORMAT PARQUET)
        """
    )


def _copy_buildings(con: duckdb.DuckDBPyConnection, release: str, output: Path) -> None:
    con.execute(
        f"""
        COPY (
            SELECT id AS building_id, height, num_floors, geometry, bbox
            FROM read_parquet('{_overture_dataset_path(release, "buildings", "building")}', hive_partitioning=1)
            WHERE bbox.xmin <= {BBOX["east"]}
              AND bbox.xmax >= {BBOX["west"]}
              AND bbox.ymin <= {BBOX["north"]}
              AND bbox.ymax >= {BBOX["south"]}
        ) TO '{output.as_posix()}' (FORMAT PARQUET)
        """
    )


if __name__ == "__main__":
    app()
