import pytest
from outreach.template import load_template, parse_salutation, render


# --- parse_salutation ---

def test_salutation_frau_with_dr():
    result = parse_salutation("Frau Dr. Annett Neugebauer-Kokott")
    assert result == "Sehr geehrte Frau Dr. Neugebauer-Kokott,"


def test_salutation_herr_without_dr():
    result = parse_salutation("Herr Janek Heller")
    assert result == "Sehr geehrter Herr Heller,"


def test_salutation_frau_without_dr():
    result = parse_salutation("Frau Manuela Busse")
    assert result == "Sehr geehrte Frau Busse,"


def test_salutation_herr_with_dr():
    result = parse_salutation("Herr Dr. Uwe Streibhardt")
    assert result == "Sehr geehrter Herr Dr. Streibhardt,"


def test_salutation_unknown_gender_raises():
    with pytest.raises(ValueError, match="Cannot parse salutation"):
        parse_salutation("Dr. Unknown Format")


# --- render ---

def test_render_replaces_anrede():
    template = "{anrede}\n\nIch suche einen Therapieplatz."
    result = render(template, "Frau Dr. Annett Neugebauer-Kokott")
    assert result.startswith("Sehr geehrte Frau Dr. Neugebauer-Kokott,")
    assert "Ich suche einen Therapieplatz." in result


def test_render_leaves_rest_of_template_unchanged():
    template = "{anrede}\n\nFester Text hier."
    result = render(template, "Herr Heller")
    assert "Fester Text hier." in result


# --- load_template ---

def test_load_template_reads_file(tmp_path):
    template_file = tmp_path / "email.txt"
    template_file.write_text("{anrede}\n\nTestinhalt.", encoding="utf-8")
    content = load_template(str(template_file))
    assert "{anrede}" in content
    assert "Testinhalt." in content


def test_load_template_missing_file_raises(tmp_path):
    with pytest.raises(FileNotFoundError):
        load_template(str(tmp_path / "nonexistent.txt"))
