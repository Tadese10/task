from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path

import pandas as pd

from .normalize import normalize_company_name, normalize_street, parse_belgian_address


def load_firms_frame(path: Path) -> pd.DataFrame:
    if not path.exists():
        raise FileNotFoundError(f"Missing input parquet: {path}")
    firms = pd.read_parquet(path)
    parsed = firms["address"].apply(parse_belgian_address)
    alt_codes = firms["nace_alt_codes"].apply(
        lambda value: [str(item) for item in value]
        if isinstance(value, Iterable) and not isinstance(value, str)
        else []
    )
    return pd.DataFrame(
        {
            "company_id": firms["company_id"].fillna("").astype(str),
            "company_name": firms["company_name"].fillna("").astype(str),
            "trade_name": firms["trade_name"].fillna("").astype(str),
            "raw_address": firms["address"].fillna("").astype(str),
            "postcode": parsed.apply(lambda x: x.postcode),
            "city": parsed.apply(lambda x: x.city),
            "street": parsed.apply(lambda x: x.street),
            "house_number": parsed.apply(lambda x: x.house_number),
            "normalized_company_name": firms["company_name"].apply(normalize_company_name),
            "normalized_trade_name": firms["trade_name"].apply(normalize_company_name),
            "normalized_street": parsed.apply(lambda x: normalize_street(x.street)),
            "nace_primary_code": firms["nace_primary_code"].fillna("").astype(str),
            "nace_primary_label": firms["nace_primary_label"].fillna("").astype(str),
            "nace_alt_codes": alt_codes,
            "legal_form": firms["legal_form"].fillna("").astype(str),
            "status": firms["status"].fillna("").astype(str),
            "year_started": pd.to_numeric(firms["year_started"], errors="coerce").astype("Int32"),
            "employees_total": pd.to_numeric(firms["employees_total"], errors="coerce").astype("Int32"),
        }
    )


def _first_existing_column(frame: pd.DataFrame, column_names: list[str]) -> pd.Series:
    for column_name in column_names:
        if column_name in frame.columns:
            return frame[column_name]
    return pd.Series([""] * len(frame))


def _normalize_categories(value: object) -> list[str]:
    if isinstance(value, str):
        return [value] if value else []
    if isinstance(value, Iterable):
        return [str(item) for item in value if item]
    return []


def _numeric_column(frame: pd.DataFrame, column_names: list[str]) -> pd.Series:
    return pd.to_numeric(_first_existing_column(frame, column_names), errors="coerce").fillna(0.0)


def load_places_frame(path: Path) -> pd.DataFrame:
    if not path.exists():
        return pd.DataFrame()
    places = pd.read_parquet(path)
    name = _first_existing_column(places, ["name", "primary_name"])
    street = _first_existing_column(places, ["street", "street_name"])
    house_number = _first_existing_column(places, ["house_number", "number"])
    postcode = _first_existing_column(places, ["postcode", "postal_code"])
    locality = _first_existing_column(places, ["locality", "city"])
    categories = places["categories"] if "categories" in places.columns else pd.Series([[]] * len(places), index=places.index)
    return pd.DataFrame(
        {
            "place_id": _first_existing_column(places, ["place_id", "id"]).fillna("").astype(str),
            "name": name.fillna("").astype(str),
            "normalized_name": name.apply(normalize_company_name),
            "street": street.fillna("").astype(str),
            "house_number": house_number.fillna("").astype(str).str.upper(),
            "postcode": postcode.fillna("").astype(str),
            "locality": locality.fillna("").astype(str),
            "normalized_street": street.apply(normalize_street),
            "latitude": _numeric_column(places, ["latitude", "lat"]),
            "longitude": _numeric_column(places, ["longitude", "lon", "lng"]),
            "categories": categories.apply(_normalize_categories),
            "confidence": _numeric_column(places, ["confidence"]),
            "source_file": str(path),
        }
    )


def load_addresses_frame(path: Path) -> pd.DataFrame:
    if not path.exists():
        return pd.DataFrame()
    addresses = pd.read_parquet(path)
    street = _first_existing_column(addresses, ["street", "street_name"])
    house_number = _first_existing_column(addresses, ["house_number", "number"])
    postcode = _first_existing_column(addresses, ["postcode", "postal_code"])
    locality = _first_existing_column(addresses, ["locality", "city"])
    return pd.DataFrame(
        {
            "address_id": _first_existing_column(addresses, ["address_id", "id"]).fillna("").astype(str),
            "street": street.fillna("").astype(str),
            "house_number": house_number.fillna("").astype(str).str.upper(),
            "postcode": postcode.fillna("").astype(str),
            "locality": locality.fillna("").astype(str),
            "normalized_street": street.apply(normalize_street),
            "latitude": _numeric_column(addresses, ["latitude", "lat"]),
            "longitude": _numeric_column(addresses, ["longitude", "lon", "lng"]),
            "source_file": str(path),
        }
    )
