import pandas as pd

from infobelpro_mons.matching import match_firms


def test_prefers_high_quality_place_match() -> None:
    firms = pd.DataFrame(
        [
            {
                "company_id": "BE-1",
                "normalized_company_name": "boulangerie etoile",
                "normalized_trade_name": "",
                "postcode": "7000",
                "house_number": "18",
                "normalized_street": "de nimy",
            }
        ]
    )
    places = pd.DataFrame(
        [
            {
                "place_id": "ov-place-1",
                "name": "Boulangerie Etoile",
                "normalized_name": "boulangerie etoile",
                "postcode": "7000",
                "house_number": "18",
                "normalized_street": "de nimy",
                "street": "Rue de Nimy",
                "locality": "Mons",
                "latitude": 50.45,
                "longitude": 3.95,
                "confidence": 0.9,
            }
        ]
    )
    addresses = pd.DataFrame()

    matches = match_firms(firms, places, addresses)

    assert matches.loc[0, "match_type"] == "place"
    assert matches.loc[0, "confidence_tier"] == "exact"
    assert matches.loc[0, "place_id"] == "ov-place-1"


def test_falls_back_to_address_when_place_is_missing() -> None:
    firms = pd.DataFrame(
        [
            {
                "company_id": "BE-2",
                "normalized_company_name": "holding example",
                "normalized_trade_name": "",
                "postcode": "7060",
                "house_number": "4",
                "normalized_street": "du parc",
            }
        ]
    )
    addresses = pd.DataFrame(
        [
            {
                "address_id": "ov-address-1",
                "postcode": "7060",
                "house_number": "4",
                "normalized_street": "du parc",
                "street": "Rue du Parc",
                "locality": "Soignies",
                "latitude": 50.58,
                "longitude": 4.07,
            }
        ]
    )

    matches = match_firms(firms, pd.DataFrame(), addresses)

    assert matches.loc[0, "match_type"] == "address"
    assert matches.loc[0, "address_id"] == "ov-address-1"

