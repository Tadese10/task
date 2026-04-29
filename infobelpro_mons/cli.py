from __future__ import annotations

from pathlib import Path

import typer

from .clickhouse import execute_sql_file, get_clickhouse_client, replace_table_rows
from .loaders import load_addresses_frame, load_firms_frame, load_places_frame
from .matching import match_firms
from .settings import REPO_ROOT, SETTINGS


app = typer.Typer(add_completion=False)


@app.command()
def init_db() -> None:
    execute_sql_file(REPO_ROOT / "sql" / "init.sql")
    typer.echo("ClickHouse schema is ready.")


@app.command()
def load(
    firms_path: Path = SETTINGS.firms_path,
    overture_dir: Path = SETTINGS.overture_dir,
) -> None:
    init_db()
    firms = load_firms_frame(firms_path)
    places = load_places_frame(overture_dir / "places.parquet")
    addresses = load_addresses_frame(overture_dir / "addresses.parquet")
    replace_table_rows("firms", firms)
    replace_table_rows("overture_places", places)
    replace_table_rows("overture_addresses", addresses)
    typer.echo(f"Loaded {len(firms):,} firms, {len(places):,} places, {len(addresses):,} addresses.")


@app.command("run")
def run_pipeline(
    firms_path: Path = SETTINGS.firms_path,
    overture_dir: Path = SETTINGS.overture_dir,
) -> None:
    load(firms_path=firms_path, overture_dir=overture_dir)
    match()
    summarize()


@app.command()
def match() -> None:
    clickhouse_client = get_clickhouse_client()
    firms = clickhouse_client.query_df("SELECT * FROM firms")
    places = clickhouse_client.query_df("SELECT * FROM overture_places")
    addresses = clickhouse_client.query_df("SELECT * FROM overture_addresses")
    matches = match_firms(firms, places, addresses)
    replace_table_rows("firm_matches", matches)
    typer.echo(f"Wrote {len(matches):,} match rows.")


@app.command()
def summarize() -> None:
    clickhouse_client = get_clickhouse_client()
    summary = clickhouse_client.query_df(
        """
        SELECT confidence_tier, match_type, count() AS firms, round(avg(score), 2) AS avg_score
        FROM firm_matches
        GROUP BY confidence_tier, match_type
        ORDER BY confidence_tier, match_type
        """
    )
    typer.echo(summary.to_string(index=False))


if __name__ == "__main__":
    app()
