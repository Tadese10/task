# Architecture

```text
data/infobelpro_firms_mons.parquet
        |
        v
Python loader: parse address, normalize names/streets
        |
        v
ClickHouse infobelpro.firms

Overture S3 release 2026-03-18.0
        |
        v
DuckDB httpfs + spatial bbox extraction
        |
        v
data/overture/{places,addresses}.parquet
        |
        v
ClickHouse overture_places / overture_addresses

firms + Overture candidates
        |
        v
Python matcher: postcode + house-number blocking, fuzzy name/address scoring
        |
        v
ClickHouse firm_matches and enriched_firms view
```

The intentionally small design keeps the matching logic debuggable. ClickHouse stores the inspectable input, candidates, and output; Python owns normalization and scoring where iteration is faster.

