from therapy.identity import normalize_identity_fields, provider_uid


def _rec(**kw):
    base = {"name": "Behrens", "vorname": "Andrea", "titel": "Dr. rer. med.",
            "plz": "04103", "strasse": "An der Verfassungslinde", "hausnummer": "18",
            "ort": "Leipzig"}
    base.update(kw)
    return base


def test_normalize_lowercases_and_strips():
    # titel is intentionally NOT part of the identity tuple.
    assert normalize_identity_fields(_rec(name="  BEHRENS ")) == (
        "behrens", "andrea", "04103",
        "an der verfassungslinde", "18", "leipzig",
    )


def test_uid_ignores_titel_so_sources_unify():
    # The same therapist appears as "Dr." in 116117 but "Dr. rer. med." in KVS;
    # titel must not affect identity or the two sources never merge.
    assert provider_uid(_rec(titel="Dr.")) == provider_uid(_rec(titel="Dr. rer. med."))


def test_uid_is_stable_and_16_hex_chars():
    uid = provider_uid(_rec())
    assert uid == provider_uid(_rec(name=" behrens ", ort="LEIPZIG"))
    assert len(uid) == 16
    assert all(c in "0123456789abcdef" for c in uid)


def test_uid_differs_for_different_people_same_address():
    assert provider_uid(_rec()) != provider_uid(_rec(name="Mueller", vorname="Karl"))


def test_uid_handles_missing_fields():
    # Missing keys are treated as empty, never raising.
    assert isinstance(provider_uid({"name": "X"}), str)
