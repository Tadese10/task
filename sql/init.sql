CREATE DATABASE IF NOT EXISTS infobelpro;

CREATE TABLE IF NOT EXISTS infobelpro.firms
(
    company_id String,
    company_name String,
    trade_name String,
    raw_address String,
    postcode LowCardinality(String),
    city LowCardinality(String),
    street String,
    house_number String,
    normalized_company_name String,
    normalized_trade_name String,
    normalized_street String,
    nace_primary_code LowCardinality(String),
    nace_primary_label String,
    nace_alt_codes Array(String),
    legal_form LowCardinality(String),
    status LowCardinality(String),
    year_started Nullable(Int32),
    employees_total Nullable(Int32),
    loaded_at DateTime DEFAULT now()
)
ENGINE = ReplacingMergeTree(loaded_at)
ORDER BY (postcode, normalized_street, house_number, company_id);

CREATE TABLE IF NOT EXISTS infobelpro.overture_places
(
    place_id String,
    name String,
    normalized_name String,
    street String,
    house_number String,
    postcode LowCardinality(String),
    locality LowCardinality(String),
    normalized_street String,
    latitude Float64,
    longitude Float64,
    categories Array(String),
    confidence Float64,
    source_file String,
    loaded_at DateTime DEFAULT now()
)
ENGINE = ReplacingMergeTree(loaded_at)
ORDER BY (postcode, normalized_street, house_number, normalized_name, place_id);

CREATE TABLE IF NOT EXISTS infobelpro.overture_addresses
(
    address_id String,
    street String,
    house_number String,
    postcode LowCardinality(String),
    locality LowCardinality(String),
    normalized_street String,
    latitude Float64,
    longitude Float64,
    source_file String,
    loaded_at DateTime DEFAULT now()
)
ENGINE = ReplacingMergeTree(loaded_at)
ORDER BY (postcode, normalized_street, house_number, address_id);

CREATE TABLE IF NOT EXISTS infobelpro.firm_matches
(
    company_id String,
    match_type LowCardinality(String),
    confidence_tier LowCardinality(String),
    score Float64,
    place_id Nullable(String),
    address_id Nullable(String),
    latitude Nullable(Float64),
    longitude Nullable(Float64),
    matched_name Nullable(String),
    matched_address String,
    evidence String,
    generated_at DateTime DEFAULT now()
)
ENGINE = ReplacingMergeTree(generated_at)
ORDER BY (confidence_tier, match_type, company_id);

CREATE OR REPLACE VIEW infobelpro.enriched_firms AS
SELECT
    f.company_id,
    f.company_name,
    f.trade_name,
    f.raw_address,
    f.postcode,
    f.city,
    f.nace_primary_code,
    f.nace_primary_label,
    m.match_type,
    m.confidence_tier,
    m.score,
    m.place_id,
    m.address_id,
    m.latitude,
    m.longitude,
    m.matched_name,
    m.matched_address,
    m.evidence
FROM infobelpro.firms AS f
LEFT JOIN infobelpro.firm_matches AS m USING (company_id);
