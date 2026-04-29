from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass


LEGAL_SUFFIXES = {
    "sa",
    "sarl",
    "sprl",
    "srl",
    "bv",
    "bvba",
    "asbl",
    "aisbl",
    "scrl",
    "sc",
    "snc",
    "commv",
    "gmbh",
    "ltd",
    "limited",
}

STREET_PREFIXES = (
    "rue",
    "avenue",
    "av",
    "chaussee",
    "ch",
    "boulevard",
    "bd",
    "place",
    "route",
    "chemin",
    "sentier",
    "quai",
    "square",
    "impasse",
)


@dataclass(frozen=True)
class ParsedAddress:
    street: str
    house_number: str
    postcode: str
    city: str
    country: str = "Belgium"


def ascii_fold(value: str | None) -> str:
    if not value:
        return ""
    text = unicodedata.normalize("NFKD", str(value))
    return "".join(ch for ch in text if not unicodedata.combining(ch))


def normalize_text(value: str | None) -> str:
    text = ascii_fold(value).lower()
    text = re.sub(r"['`´’]", " ", text)
    text = re.sub(r"[^a-z0-9]+", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def normalize_company_name(value: str | None) -> str:
    tokens = [token for token in normalize_text(value).split() if token not in LEGAL_SUFFIXES]
    return " ".join(tokens)


def normalize_street(value: str | None) -> str:
    tokens = normalize_text(value).split()
    if tokens and tokens[0] in STREET_PREFIXES:
        tokens = tokens[1:]
    return " ".join(tokens)


def parse_belgian_address(raw: str | None) -> ParsedAddress:
    text = re.sub(r"\s+", " ", (raw or "").replace("\n", " ")).strip(" ,")
    postcode_match = re.search(r"\b(70[0-6][0-9])\b", text)
    postcode = postcode_match.group(1) if postcode_match else ""

    before_postcode = text[: postcode_match.start()].strip(" ,") if postcode_match else text
    before_parts = [part.strip() for part in before_postcode.split(",") if part.strip()]
    if before_parts:
        before_postcode = before_parts[0]
    after_postcode = text[postcode_match.end() :].strip(" ,") if postcode_match else ""
    after_parts = [part.strip() for part in after_postcode.split(",") if part.strip()]
    city = after_parts[0] if after_parts else ""
    country = after_parts[-1] if len(after_parts) > 1 else "Belgium"

    street = before_postcode
    house_number = ""
    number_pattern = r"\d+[a-zA-Z]?(?:[/\-][a-zA-Z0-9]+)?"
    street_number_match = re.match(
        rf"^(?P<street>.*?)[,\s]+(?P<number>{number_pattern})(?:\s+.*)?$",
        before_postcode,
    )
    number_street_match = re.match(rf"^(?P<number>{number_pattern})[,\s]+(?P<street>.+)$", before_postcode)
    if street_number_match:
        street = street_number_match.group("street")
        house_number = street_number_match.group("number")
    elif number_street_match:
        street = number_street_match.group("street")
        house_number = number_street_match.group("number")

    return ParsedAddress(
        street=street.strip(" ,"),
        house_number=house_number.strip().upper(),
        postcode=postcode,
        city=city.strip(" ,"),
        country=country.strip(" ,") or "Belgium",
    )
