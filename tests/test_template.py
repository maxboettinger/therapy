import pytest
from outreach.template import load_template, render


# --- render ---

def test_render_replaces_anrede_with_salutation():
    template = "{anrede}\n\nIch suche einen Therapieplatz."
    result = render(template, "Sehr geehrte Frau Dr. Neugebauer-Kokott,")
    assert result.startswith("Sehr geehrte Frau Dr. Neugebauer-Kokott,")
    assert "Ich suche einen Therapieplatz." in result


def test_render_leaves_rest_of_template_unchanged():
    template = "{anrede}\n\nFester Text hier."
    result = render(template, "Sehr geehrter Herr Heller,")
    assert "Fester Text hier." in result


def test_render_replaces_every_occurrence():
    template = "{anrede} ... {anrede}"
    result = render(template, "Hallo,")
    assert result == "Hallo, ... Hallo,"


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
