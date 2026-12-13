from __future__ import annotations

import json
import re
import subprocess
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from therapy.config import PatientConfig
from therapy.ets.parse import Slot


@dataclass(frozen=True)
class PiResult:
    status: str                  # "SUCCESS" | "FAILED" | "ABORTED"
    detail: str
    practice: str | None
    slot: str | None
    screenshot: str | None


def render_book_prompt(
    template: str,
    *,
    slot: Slot,
    booking_url: str,
    patient: PatientConfig,
    result_path: str,
    screenshot_path: str,
) -> str:
    """Substitute {{placeholders}} in the pi prompt template. Pure string replacement."""
    replacements = {
        "{{booking_url}}": booking_url,
        "{{slot_practice}}": slot.praxis_name or "",
        "{{slot_datetime}}": slot.slot_datetime or "",
        "{{slot_typ}}": slot.termin_typ or "",
        "{{first_name}}": patient.first_name,
        "{{last_name}}": patient.last_name,
        "{{birthdate}}": patient.birthdate,
        "{{insurance}}": patient.insurance,
        "{{insurance_number}}": patient.insurance_number,
        "{{phone}}": patient.phone,
        "{{email}}": patient.email,
        "{{street}}": patient.street,
        "{{plz}}": patient.plz,
        "{{city}}": patient.city,
        "{{result_path}}": result_path,
        "{{screenshot_path}}": screenshot_path,
    }
    out = template
    for key, value in replacements.items():
        out = out.replace(key, value)
    return out


def _read_pi_result(result_path: Path, stdout: str) -> PiResult:
    if result_path.exists():
        try:
            data = json.loads(result_path.read_text())
            return PiResult(
                status=str(data.get("status", "FAILED")),
                detail=str(data.get("detail", "")),
                practice=data.get("practice"),
                slot=data.get("slot"),
                screenshot=data.get("screenshot"),
            )
        except json.JSONDecodeError:
            pass
    m = re.search(r"BOOKING_RESULT:\s*(SUCCESS|FAILED|ABORTED)", stdout)
    if m:
        return PiResult(m.group(1), "parsed from stdout marker", None, None, None)
    return PiResult("FAILED", "pi produced no result file or marker", None, None, None)


def run_pi(
    slot: Slot,
    booking_url: str,
    *,
    patient: PatientConfig,
    template_path: str,
    log_dir: str,
    cmd: str = "pi",
    timeout: int = 600,
) -> PiResult:
    """Render the prompt, run `pi -p` (which drives Playwright), and read pi's result.
    Never raises: a missing binary, timeout, or unreadable result becomes PiResult(FAILED)."""
    try:
        ts = datetime.now().strftime("%Y%m%dT%H%M%S")
        logs = Path(log_dir)
        logs.mkdir(parents=True, exist_ok=True)
        result_path = logs / f"result-{ts}.json"
        screenshot_path = logs / f"screenshot-{ts}.png"

        prompt = render_book_prompt(
            Path(template_path).read_text(),
            slot=slot, booking_url=booking_url, patient=patient,
            result_path=str(result_path), screenshot_path=str(screenshot_path),
        )
        (logs / f"prompt-{ts}.md").write_text(prompt)

        try:
            proc = subprocess.run([cmd, "-p", prompt], capture_output=True, text=True, timeout=timeout)
        except FileNotFoundError:
            return PiResult("FAILED", f"pi binary not found: {cmd}", None, None, None)
        except subprocess.TimeoutExpired:
            return PiResult("FAILED", f"pi timed out after {timeout}s", None, None, None)

        (logs / f"transcript-{ts}.log").write_text(
            (proc.stdout or "") + "\n---STDERR---\n" + (proc.stderr or "")
        )
        return _read_pi_result(result_path, proc.stdout or "")

    except Exception as e:
        return PiResult("FAILED", f"run_pi failed: {e}", None, None, None)
