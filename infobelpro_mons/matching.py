from __future__ import annotations

from dataclasses import dataclass

import pandas as pd
from rapidfuzz import fuzz


@dataclass(frozen=True)
class MatchConfig:
    min_place_score: float = 72.0
    min_address_score: float = 80.0


def tier_for(score: float, match_type: str) -> str:
    if match_type == "no_match":
        return "no_match"
    if score >= 92:
        return "exact"
    if score >= 84:
        return "high"
    if score >= 74:
        return "medium"
    return "low"


def _score_address(firm: pd.Series, candidate: pd.Series) -> float:
    if firm["postcode"] and candidate["postcode"] and firm["postcode"] != candidate["postcode"]:
        return 0.0
    street_score = fuzz.token_sort_ratio(firm["normalized_street"], candidate["normalized_street"])
    house_number_score = 100.0 if firm["house_number"] and firm["house_number"] == candidate["house_number"] else 35.0
    return (0.7 * street_score) + (0.3 * house_number_score)


def _score_place(firm: pd.Series, place: pd.Series) -> tuple[float, str]:
    address_score = _score_address(firm, place)
    name_score = max(
        fuzz.token_sort_ratio(firm["normalized_company_name"], place["normalized_name"]),
        fuzz.token_sort_ratio(firm["normalized_trade_name"], place["normalized_name"]) if firm["normalized_trade_name"] else 0,
    )
    overture_conf = float(place.get("confidence", 0.0) or 0.0)
    score = (0.55 * name_score) + (0.35 * address_score) + (0.10 * min(overture_conf * 100, 100))
    evidence = f"name={name_score:.1f};address={address_score:.1f};overture_confidence={overture_conf:.2f}"
    return score, evidence


def _candidate_blocks(candidates: pd.DataFrame) -> dict[tuple[str, str], pd.DataFrame]:
    if candidates.empty:
        return {}
    return {
        key: block.reset_index(drop=True)
        for key, block in candidates.groupby(["postcode", "house_number"], dropna=False)
    }


def match_firms(firms: pd.DataFrame, places: pd.DataFrame, addresses: pd.DataFrame, config: MatchConfig = MatchConfig()) -> pd.DataFrame:
    place_blocks = _candidate_blocks(places)
    address_blocks = _candidate_blocks(addresses)

    rows: list[dict[str, object]] = []
    for _, firm in firms.iterrows():
        key = (firm["postcode"], firm["house_number"])
        best_place = None
        best_place_score = 0.0
        best_place_evidence = ""
        for _, place in place_blocks.get(key, pd.DataFrame()).iterrows():
            score, evidence = _score_place(firm, place)
            if score > best_place_score:
                best_place = place
                best_place_score = score
                best_place_evidence = evidence

        if best_place is not None and best_place_score >= config.min_place_score:
            rows.append(
                {
                    "company_id": firm["company_id"],
                    "match_type": "place",
                    "confidence_tier": tier_for(best_place_score, "place"),
                    "score": round(best_place_score, 3),
                    "place_id": best_place["place_id"],
                    "address_id": None,
                    "latitude": best_place["latitude"],
                    "longitude": best_place["longitude"],
                    "matched_name": best_place["name"],
                    "matched_address": _format_matched_address(best_place),
                    "evidence": best_place_evidence,
                }
            )
            continue

        best_address = None
        best_address_score = 0.0
        for _, address in address_blocks.get(key, pd.DataFrame()).iterrows():
            score = _score_address(firm, address)
            if score > best_address_score:
                best_address = address
                best_address_score = score

        if best_address is not None and best_address_score >= config.min_address_score:
            rows.append(
                {
                    "company_id": firm["company_id"],
                    "match_type": "address",
                    "confidence_tier": tier_for(best_address_score, "address"),
                    "score": round(best_address_score, 3),
                    "place_id": None,
                    "address_id": best_address["address_id"],
                    "latitude": best_address["latitude"],
                    "longitude": best_address["longitude"],
                    "matched_name": None,
                    "matched_address": _format_matched_address(best_address),
                    "evidence": f"address={best_address_score:.1f};no_place_above_threshold",
                }
            )
            continue

        rows.append(
            {
                "company_id": firm["company_id"],
                "match_type": "no_match",
                "confidence_tier": "no_match",
                "score": 0.0,
                "place_id": None,
                "address_id": None,
                "latitude": None,
                "longitude": None,
                "matched_name": None,
                "matched_address": "",
                "evidence": "no candidate in postcode/house-number block above threshold",
            }
        )

    return pd.DataFrame(rows)


def _format_matched_address(row: pd.Series) -> str:
    return " ".join(str(row.get(part, "") or "") for part in ["street", "house_number", "postcode", "locality"]).strip()
