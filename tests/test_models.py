import pytest

from therapy.models import Provider, normalize_identity_fields, provider_uid as _uid


def _record(**overrides):
    """A representative arztPraxisData record; override individual fields per test."""
    rec = {
        "id": "1",
        "anrede": "Frau",
        "titel": "Dr.",
        "vorname": "Annett",
        "name": "Neugebauer-Kokott",
        "namezusatz": "",
        "geschlecht": "F",
        "email": "praxis@example.de",
        "tel": "0341 1496778",
        "fax": "",
        "handy": "",
        "web": "",
        "strasse": "Stephanstraße",
        "hausnummer": "14",
        "plz": "04103",
        "ort": "Leipzig",
        "lat": 51.3336775149744,
        "lon": 12.3877090187307,
        "distance": 33,
        "geoeffnet": "OPEN",
        "fg": [{"key": "12", "value": "Psychotherapie"}],
        "psy": [{"heading": "Tiefenpsychologisch fundierte Psychotherapie", "values": ["x"]}],
        "tsz": [{"d": "2026-06-25"}],
    }
    rec.update(overrides)
    return rec


def test_from_json_maps_id_to_int_praxis_id():
    p = Provider.from_json(_record(id="42"))
    assert p.praxis_id == 42
    assert isinstance(p.praxis_id, int)


def test_from_json_maps_scalar_fields():
    p = Provider.from_json(_record())
    assert p.name == "Neugebauer-Kokott"
    assert p.vorname == "Annett"
    assert p.email == "praxis@example.de"
    assert p.plz == "04103"
    assert p.ort == "Leipzig"
    assert p.distance_m == 33


def test_from_json_keeps_nested_arrays():
    p = Provider.from_json(_record())
    assert p.fachgebiete == [{"key": "12", "value": "Psychotherapie"}]
    assert p.psy[0]["heading"].startswith("Tiefenpsychologisch")
    assert p.sprechzeiten == [{"d": "2026-06-25"}]


def test_from_json_retains_raw_record_losslessly():
    rec = _record()
    p = Provider.from_json(rec)
    assert p.raw == rec


@pytest.mark.parametrize("overrides, expected", [
    pytest.param({"anrede": "Frau", "titel": "Dr.", "name": "Behrens"},
                 "Sehr geehrte Frau Dr. Behrens,", id="test_salutation_frau_with_doctor_title"),
    pytest.param({"anrede": "Herr", "titel": "", "name": "Heller"},
                 "Sehr geehrter Herr Heller,", id="test_salutation_herr_without_title"),
    pytest.param({"anrede": "Herr", "titel": "", "name": "Merkel", "namezusatz": "von"},
                 "Sehr geehrter Herr von Merkel,",
                 id="test_salutation_includes_namezusatz_before_last_name"),
])
def test_salutation(overrides, expected):
    assert Provider.from_json(_record(**overrides)).salutation == expected


def test_salutation_raises_on_missing_anrede():
    with pytest.raises(ValueError):
        Provider.from_json(_record(anrede="")).salutation


@pytest.mark.parametrize("email, expected", [
    pytest.param("a@b.de", True, id="test_is_emailable_true_when_email_present"),
    pytest.param("   ", False, id="test_is_emailable_false_when_email_blank"),
])
def test_is_emailable(email, expected):
    assert Provider.from_json(_record(email=email)).is_emailable is expected


def test_from_json_handles_missing_optional_coords():
    rec = _record()
    del rec["lat"]
    del rec["lon"]
    p = Provider.from_json(rec)
    assert p.lat is None
    assert p.lon is None


def _kvs_rec(**kw):
    base = {"anrede": "Herr", "titel": "Dr. rer. nat.", "vorname": "Thomas",
            "name": "Guthke", "fachgebiet": "Psychologischer Psychotherapeut",
            "strasse": "Schützenstraße", "hausnummer": "4", "plz": "04103",
            "ort": "Leipzig", "tel": "0341 2258647", "fax": "",
            "leistungen": ["Psychotherapie: Verhaltenstherapie, Erwachsene Einzelbehandlung"]}
    base.update(kw)
    return base


def test_from_kvs_builds_provider_with_source_and_no_email():
    p = Provider.from_kvs(_kvs_rec())
    assert p.source == "kvs"
    assert p.email == ""
    assert p.is_emailable is False
    assert p.name == "Guthke" and p.vorname == "Thomas"
    assert p.tel == "0341 2258647"
    assert p.sources == {"kvs": _kvs_rec()}


def test_from_kvs_salutation_works_for_herr():
    p = Provider.from_kvs(_kvs_rec())
    assert p.salutation == "Sehr geehrter Herr Dr. rer. nat. Guthke,"


def test_provider_uid_matches_identity_for_both_sources():
    kvs = Provider.from_kvs(_kvs_rec())
    # A 116117 record describing the same person+address yields the same uid.
    same = {"id": "1", "anrede": "Herr", "titel": "Dr. rer. nat.", "vorname": "Thomas",
            "name": "Guthke", "plz": "04103", "strasse": "Schützenstraße",
            "hausnummer": "4", "ort": "Leipzig"}
    assert kvs.provider_uid == Provider.from_json(same).provider_uid
    assert kvs.provider_uid == _uid({"name": "Guthke", "vorname": "Thomas",
                                     "titel": "Dr. rer. nat.", "plz": "04103",
                                     "strasse": "Schützenstraße", "hausnummer": "4",
                                     "ort": "Leipzig"})


def test_from_json_sets_source_116117():
    p = Provider.from_json({"id": "1", "anrede": "Frau", "name": "X"})
    assert p.source == "116117"
    assert p.sources == {"116117": {"id": "1", "anrede": "Frau", "name": "X"}}


def _identity_rec(**kw):
    base = {"name": "Behrens", "vorname": "Andrea", "titel": "Dr. rer. med.",
            "plz": "04103", "strasse": "An der Verfassungslinde", "hausnummer": "18",
            "ort": "Leipzig"}
    base.update(kw)
    return base


def test_normalize_lowercases_and_strips():
    # titel is intentionally NOT part of the identity tuple.
    assert normalize_identity_fields(_identity_rec(name="  BEHRENS ")) == (
        "behrens", "andrea", "04103",
        "an der verfassungslinde", "18", "leipzig",
    )


def test_uid_ignores_titel_so_sources_unify():
    # The same therapist appears as "Dr." in 116117 but "Dr. rer. med." in KVS;
    # titel must not affect identity or the two sources never merge.
    assert _uid(_identity_rec(titel="Dr.")) == _uid(_identity_rec(titel="Dr. rer. med."))


def test_uid_is_stable_and_16_hex_chars():
    uid = _uid(_identity_rec())
    assert uid == _uid(_identity_rec(name=" behrens ", ort="LEIPZIG"))
    assert len(uid) == 16
    assert all(c in "0123456789abcdef" for c in uid)


def test_uid_differs_for_different_people_same_address():
    assert _uid(_identity_rec()) != _uid(_identity_rec(name="Mueller", vorname="Karl"))


def test_uid_handles_missing_fields():
    # Missing keys are treated as empty, never raising.
    assert isinstance(_uid({"name": "X"}), str)
