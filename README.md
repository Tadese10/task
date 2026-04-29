# InfobelPro Mons Enrichment

Self-contained vertical slice for enriching Belgian company records with Overture Maps places and addresses.

For a more detailed walkthrough of the input parquet, generated Overture extracts, ClickHouse tables, and command flow, see [DATA_FLOW.md](DATA_FLOW.md).

The pipeline:

1. Loads `data/infobelpro_firms_mons.parquet`.
2. Downloads the Mons / Soignies subset of Overture Maps `places` and `addresses`.
3. Loads all inputs into local ClickHouse.
4. Matches firms to the best Overture place, falling back to address points.
5. Publishes `infobelpro.enriched_firms` for inspection.

## Quick Start

Requirements:

- Docker + Docker Compose
- Python 3.11+
- `uv` recommended, though regular `pip` works too

```powershell
docker compose up -d
uv sync --extra dev
uv run python -m infobelpro_mons.download_overture
uv run python -m infobelpro_mons.cli run
```

Then query the result:

```powershell
curl "http://localhost:8123/?database=infobelpro&user=infobelpro&password=infobelpro" --data-binary "SELECT confidence_tier, match_type, count() FROM enriched_firms GROUP BY confidence_tier, match_type ORDER BY 1, 2"
```

The local ClickHouse credentials are `infobelpro` / `infobelpro`. If ClickHouse reports `AUTHENTICATION_FAILED` after changing credentials, remove the old local ClickHouse volume and start it again:

```powershell
docker compose down -v
docker compose up -d
```

That resets only this project's local ClickHouse data volume.

The supplied input parquet is committed at:

```text
data/infobelpro_firms_mons.parquet
```

Validated local profile:

- Rows: `21,547`
- Columns: `11`
- Parsed postcodes missing: `0`
- Parsed house numbers missing after normalization: `269`

Overture extracts are written to:

```text
data/overture/places.parquet
data/overture/addresses.parquet
```

## Commands

```powershell
uv run python -m infobelpro_mons.download_overture
uv run python -m infobelpro_mons.cli load
uv run python -m infobelpro_mons.cli match
uv run python -m infobelpro_mons.cli summarize
uv run python -m infobelpro_mons.cli run
uv run pytest
```

`uv run python -m infobelpro_mons.cli run` is the cross-platform shortcut for `load`, `match`, and `summarize`.

## Schema Choices

ClickHouse is split into four tables plus one view:

- `firms`: parsed and normalized company records.
- `overture_places`: normalized Overture place candidates.
- `overture_addresses`: normalized address point fallback candidates.
- `firm_matches`: one current best match row per company.
- `enriched_firms`: inspection view joining the original firm to its match.

The tables use `ReplacingMergeTree` because the pipeline is batch-oriented and re-runnable. Re-ingesting a release should replace the current logical row set without requiring mutation-heavy updates. Sort keys start with postcode, normalized street, and house number because those are the matching block keys and the most common debug filters.

I kept places, addresses, and firms separate rather than fully denormalizing them. That makes it easier to inspect source-specific failures, rerun only matching after tuning thresholds, and compare Overture releases later. The output table is denormalized enough for downstream use.

## Matching Design

The matcher is intentionally classical and cheap:

- Parse the squished Belgian address with a small deterministic parser tuned for postcode `7000-7064`.
- Normalize names by accent-folding, lowercasing, removing punctuation, and dropping common legal-form suffixes.
- Normalize streets by removing common French street prefixes such as `Rue`, `Avenue`, and `Chaussee`.
- Block candidates by `(postcode, house_number)`.
- Score Overture places with weighted name similarity, address similarity, and Overture confidence.
- Fall back to Overture address points when no place clears the place threshold.

Confidence tiers are:

- `exact`: score >= 92
- `high`: score >= 84
- `medium`: score >= 74
- `low`: score below 74 but accepted by the configured matcher
- `no_match`: no candidate above threshold

This favors precision over recall. For a customer-facing enrichment product, I would rather expose fewer coordinates with honest tiers than silently attach the wrong venue at a shared street number.

## Overture Download

`infobelpro_mons.download_overture` uses DuckDB `httpfs` and `spatial` against:

```text
s3://overturemaps-us-west-2/release/2026-03-18.0/theme=.../type=.../*.parquet
```

The extraction bbox is:

```text
west=3.79, south=50.31, east=4.26, north=50.76
```

Buildings are optional:

```powershell
uv run python -m infobelpro_mons.download_overture --include-buildings
```

## Results

On the bundled firm parquet and Overture `2026-03-18.0` extract, the pipeline writes one match row for each of the `21,547` firms:

| Confidence tier | Match type | Firms | Average score |
| --- | --- | ---: | ---: |
| `exact` | `address` | 16,617 | 99.88 |
| `exact` | `place` | 1,267 | 98.60 |
| `high` | `address` | 186 | 88.05 |
| `high` | `place` | 317 | 87.89 |
| `medium` | `address` | 146 | 81.43 |
| `medium` | `place` | 575 | 78.62 |
| `low` | `place` | 142 | 72.90 |
| `no_match` | `no_match` | 2,297 | 0.00 |

`uv run python -m infobelpro_mons.cli run` prints the same distribution by `confidence_tier` and `match_type`; the numbers are also available from ClickHouse:

```sql
SELECT confidence_tier, match_type, count() AS firms, round(avg(score), 2) AS avg_score
FROM infobelpro.firm_matches
GROUP BY confidence_tier, match_type
ORDER BY confidence_tier, match_type;
```

Expected failure modes:

- Legal entities that do not operate as public POIs will often only get address matches.
- Multi-tenant addresses can produce ambiguous address-only matches.
- Overture place naming may use brand/trade names while the register uses legal names.
- Address parser misses are likely where unit numbers, boxes, or uncommon Belgian street formats appear.
- NACE categories are currently documented but not used in scoring; this is deliberate scoping.

## Alternatives Considered

- `libpostal`: better international parsing, but heavier to install on a take-home machine. I used a local parser to keep setup predictable, and isolated it so it can be swapped later.
- Splink: useful once there are multiple noisy business registries and training labels. For one authoritative source against Overture, postcode/house-number blocking plus fuzzy scoring is simpler to defend.
- Embeddings or LLM arbitration: promising for hard name/category cases, but unnecessary as the first pass and harder to make reproducible without API keys.
- Doing all matching in ClickHouse SQL: possible, but Python keeps the scoring logic easier to test and iterate.

## Next Work

With another 4 hours:

- Add postcode-level candidate widening for missing house numbers.
- Use NACE labels as a category compatibility signal.
- Write a small HTML or notebook-style audit report with sampled matches per tier.

With another week:

- Add libpostal in Docker for robust Belgian address parsing.
- Persist candidate pairs, not just winners, for explainability.
- Calibrate thresholds using a hand-labeled validation set.

With another quarter:

- Bring in Splink or another ER layer for multi-source graph resolution.
- Track Overture release diffs and match churn.
- Add production observability around low-confidence spikes and source drift.
