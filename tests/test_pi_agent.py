from __future__ import annotations

import json
import subprocess

from therapy.config import PatientConfig
from therapy.ets.parse import Slot


def _patient() -> PatientConfig:
    return PatientConfig(
        first_name="Max", last_name="Muster", birthdate="01.01.1990",
        insurance="TK", insurance_number="A123456789", phone="0341 123",
        email="max@example.de", street="Hauptstr. 1", plz="04103", city="Leipzig",
    )


def test_render_book_prompt_substitutes_all_placeholders():
    from therapy.pi_agent import render_book_prompt
    template = (
        "URL={{booking_url}} P={{slot_practice}} T={{slot_datetime}} "
        "TYP={{slot_typ}} NAME={{first_name}} {{last_name}} DOB={{birthdate}} "
        "KK={{insurance}} VNR={{insurance_number}} TEL={{phone}} MAIL={{email}} "
        "ADR={{street}} {{plz}} {{city}} RES={{result_path}} SHOT={{screenshot_path}}"
    )
    slot = Slot(praxis_name="Dr. Behrens", bsnr="123", slot_datetime="2026-07-10 09:00",
                termin_typ="Erstgespräch", raw={})
    out = render_book_prompt(
        template, slot=slot, booking_url="https://ets/book",
        patient=_patient(), result_path="/l/result.json", screenshot_path="/l/s.png",
    )
    assert "{{" not in out                       # every placeholder replaced
    assert "URL=https://ets/book" in out
    assert "P=Dr. Behrens" in out
    assert "VNR=A123456789" in out
    assert "RES=/l/result.json" in out
    assert "SHOT=/l/s.png" in out


def test_render_book_prompt_handles_missing_slot_fields():
    from therapy.pi_agent import render_book_prompt
    slot = Slot(praxis_name="X", bsnr=None, slot_datetime=None, termin_typ=None, raw={})
    out = render_book_prompt("T={{slot_datetime}} TYP={{slot_typ}}", slot=slot,
                             booking_url="u", patient=_patient(),
                             result_path="r", screenshot_path="s")
    assert out == "T= TYP="


def _slot():
    return Slot(praxis_name="Dr. Behrens", bsnr="1", slot_datetime="2026-07-10 09:00",
                termin_typ="Erst", raw={})


def _template(tmp_path):
    p = tmp_path / "book_prompt.md"
    p.write_text("RES={{result_path}} SHOT={{screenshot_path}} URL={{booking_url}}")
    return str(p)


def test_run_pi_reads_result_file(tmp_path, monkeypatch):
    from therapy import pi_agent

    def fake_run(argv, **kwargs):
        # pi would write the result file; simulate a SUCCESS.
        res = [a for a in argv]  # argv is [cmd, "-p", prompt]
        prompt = res[2]
        # extract the result path we embedded via the template
        result_path = prompt.split("RES=", 1)[1].split(" ", 1)[0]
        with open(result_path, "w") as f:
            json.dump({"status": "SUCCESS", "detail": "ok", "practice": "Dr. Behrens",
                       "slot": "2026-07-10 09:00", "screenshot": "s.png"}, f)
        return subprocess.CompletedProcess(argv, 0, stdout="BOOKING_RESULT: SUCCESS\n", stderr="")

    monkeypatch.setattr(subprocess, "run", fake_run)
    result = pi_agent.run_pi(_slot(), "https://ets/book", patient=_patient(),
                             template_path=_template(tmp_path), log_dir=str(tmp_path / "logs"))
    assert result.status == "SUCCESS"
    assert result.practice == "Dr. Behrens"


def test_run_pi_falls_back_to_stdout_marker(tmp_path, monkeypatch):
    from therapy import pi_agent

    def fake_run(argv, **kwargs):
        return subprocess.CompletedProcess(argv, 0, stdout="blah\nBOOKING_RESULT: ABORTED\n", stderr="")

    monkeypatch.setattr(subprocess, "run", fake_run)
    result = pi_agent.run_pi(_slot(), "u", patient=_patient(),
                             template_path=_template(tmp_path), log_dir=str(tmp_path / "logs"))
    assert result.status == "ABORTED"


def test_run_pi_missing_binary_returns_failed(tmp_path, monkeypatch):
    from therapy import pi_agent

    def fake_run(argv, **kwargs):
        raise FileNotFoundError("no pi")

    monkeypatch.setattr(subprocess, "run", fake_run)
    # Use a distinctive cmd name so the assertion is non-trivially satisfied.
    result = pi_agent.run_pi(_slot(), "u", patient=_patient(),
                             template_path=_template(tmp_path), log_dir=str(tmp_path / "logs"),
                             cmd="nonexistent-pi-xyz")
    assert result.status == "FAILED"
    assert "nonexistent-pi-xyz" in result.detail


def test_run_pi_timeout_returns_failed(tmp_path, monkeypatch):
    from therapy import pi_agent

    def fake_run(argv, **kwargs):
        raise subprocess.TimeoutExpired(cmd=argv, timeout=1)

    monkeypatch.setattr(subprocess, "run", fake_run)
    result = pi_agent.run_pi(_slot(), "u", patient=_patient(),
                             template_path=_template(tmp_path), log_dir=str(tmp_path / "logs"),
                             timeout=1)
    assert result.status == "FAILED"
    assert "timed out" in result.detail
    assert "1s" in result.detail


# --- Fix 1 behavioral tests -------------------------------------------------------


def test_run_pi_nonexistent_template_returns_failed(tmp_path):
    """Template read outside try used to escape run_pi — must now return FAILED, not raise."""
    from therapy import pi_agent

    result = pi_agent.run_pi(
        _slot(), "u", patient=_patient(),
        template_path=str(tmp_path / "does_not_exist.md"),
        log_dir=str(tmp_path / "logs"),
    )
    assert result.status == "FAILED"
    assert result.detail  # some reason is given


def test_run_pi_permission_error_returns_failed(tmp_path, monkeypatch):
    """A PermissionError (OSError, but not FileNotFoundError) must also return FAILED."""
    from therapy import pi_agent

    def fake_run(argv, **kwargs):
        raise PermissionError("not executable")

    monkeypatch.setattr(subprocess, "run", fake_run)
    result = pi_agent.run_pi(
        _slot(), "u", patient=_patient(),
        template_path=_template(tmp_path),
        log_dir=str(tmp_path / "logs"),
    )
    assert result.status == "FAILED"
    assert result.detail  # reason present
