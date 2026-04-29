import pandas as pd

from infobelpro_mons.loaders import load_places_frame


def test_load_places_preserves_scalar_category(tmp_path) -> None:
    path = tmp_path / "places.parquet"
    pd.DataFrame(
        [
            {
                "place_id": "place-1",
                "name": "Cafe Central",
                "street": "Rue de Nimy",
                "house_number": "18",
                "postcode": "7000",
                "locality": "Mons",
                "latitude": 50.45,
                "longitude": 3.95,
                "categories": "restaurant",
                "confidence": 0.9,
            }
        ]
    ).to_parquet(path)

    places = load_places_frame(path)

    assert places.loc[0, "categories"] == ["restaurant"]


def test_load_places_handles_missing_category_column(tmp_path) -> None:
    path = tmp_path / "places.parquet"
    pd.DataFrame(
        [
            {
                "place_id": "place-1",
                "name": "Cafe Central",
                "street": "Rue de Nimy",
                "house_number": "18",
                "postcode": "7000",
                "locality": "Mons",
                "latitude": 50.45,
                "longitude": 3.95,
                "confidence": 0.9,
            }
        ]
    ).to_parquet(path)

    places = load_places_frame(path)

    assert places.loc[0, "categories"] == []
