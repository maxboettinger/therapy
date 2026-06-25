import pytest

from outreach.models import Provider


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


def test_salutation_frau_with_doctor_title():
    p = Provider.from_json(_record(anrede="Frau", titel="Dr.", name="Behrens"))
    assert p.salutation == "Sehr geehrte Frau Dr. Behrens,"


def test_salutation_herr_without_title():
    p = Provider.from_json(_record(anrede="Herr", titel="", name="Heller"))
    assert p.salutation == "Sehr geehrter Herr Heller,"


def test_salutation_includes_namezusatz_before_last_name():
    p = Provider.from_json(_record(anrede="Herr", titel="", name="Merkel", namezusatz="von"))
    assert p.salutation == "Sehr geehrter Herr von Merkel,"


def test_salutation_raises_on_missing_anrede():
    with pytest.raises(ValueError):
        Provider.from_json(_record(anrede="")).salutation


def test_is_emailable_true_when_email_present():
    assert Provider.from_json(_record(email="a@b.de")).is_emailable is True


def test_is_emailable_false_when_email_blank():
    assert Provider.from_json(_record(email="   ")).is_emailable is False


def test_from_json_handles_missing_optional_coords():
    rec = _record()
    del rec["lat"]
    del rec["lon"]
    p = Provider.from_json(rec)
    assert p.lat is None
    assert p.lon is None
