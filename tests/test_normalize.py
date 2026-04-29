from infobelpro_mons.normalize import normalize_company_name, normalize_street, parse_belgian_address


def test_parse_squished_belgian_address() -> None:
    parsed = parse_belgian_address("Rue de Nimy 18, 7000 Mons, Belgium")

    assert parsed.street == "Rue de Nimy"
    assert parsed.house_number == "18"
    assert parsed.postcode == "7000"
    assert parsed.city == "Mons"


def test_company_normalization_removes_accents_and_legal_forms() -> None:
    assert normalize_company_name("Boulangerie Étoile SPRL") == "boulangerie etoile"


def test_street_normalization_removes_common_prefix() -> None:
    assert normalize_street("Rue de la Station") == "de la station"


def test_parse_address_with_internal_postal_box() -> None:
    parsed = parse_belgian_address("chaussee Roi Baudouin 278, Internal Postal Box F, 7030 Mons, Belgium")

    assert parsed.street == "chaussee Roi Baudouin"
    assert parsed.house_number == "278"
    assert parsed.postcode == "7030"
