You are booking a psychotherapy appointment on the German KBV eTerminservice portal.
This books a REAL, IRREVERSIBLE medical appointment. Follow these instructions exactly.

## Task
1. Using the project's installed Playwright (run it headless via `uv run python ...`),
   open this booking URL: {{booking_url}}
2. Select the FIRST available appointment. The slot we detected is:
   - Practice: {{slot_practice}}
   - Time: {{slot_datetime}}
   - Type: {{slot_typ}}
   (If the exact slot is gone, take the first available one instead.)
3. Proceed through the booking flow and fill the form with this patient data:
   - Name: {{first_name}} {{last_name}}
   - Geburtsdatum: {{birthdate}}
   - Krankenkasse: {{insurance}}
   - Versichertennummer: {{insurance_number}}
   - Telefon: {{phone}}
   - E-Mail: {{email}}
   - Adresse: {{street}}, {{plz}} {{city}}
4. CONFIRM the booking.
5. Save a screenshot of the confirmation page to: {{screenshot_path}}

## Hard rules
- Your autonomy is over WHICH slot only. If the form requires data you were NOT given,
  or anything is ambiguous, DO NOT guess — abort WITHOUT confirming and report ABORTED.
- Never book more than one appointment.
- On any error, report FAILED with the reason.

## Reporting (required)
Write a JSON file to {{result_path}} with exactly these keys:
  {"status": "SUCCESS" | "FAILED" | "ABORTED",
   "detail": "<short human explanation>",
   "practice": "<practice name or null>",
   "slot": "<slot date/time or null>",
   "screenshot": "<the screenshot path, or null>"}
Also print `BOOKING_RESULT: <STATUS>` as the very last line of your output.
