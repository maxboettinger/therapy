from __future__ import annotations

import json
from typing import TYPE_CHECKING, Literal

from pydantic import BaseModel, ValidationError

from therapy.config import AnalysisConfig

if TYPE_CHECKING:
    from openai import OpenAI

_OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"

Outcome = Literal[
    "accepted", "appointment_offered", "waitlist", "declined",
    "phone_only", "info_requested", "auto_reply", "unclear",
]
ContactMethod = Literal["email", "phone", "online_form"]
Confidence = Literal["low", "medium", "high"]


class AvailabilitySlot(BaseModel):
    kind: Literal["telephone", "consultation", "appointment_only"]
    weekday: int | None
    start: str | None
    end: str | None
    raw: str


class ResponseAnalysis(BaseModel):
    outcome: Outcome
    accepting_new_patients: bool | None
    appointment_offered: bool
    contact_method: ContactMethod | None
    phone_number: str | None
    availability: list[AvailabilitySlot]
    waitlist: bool
    waitlist_estimate: str | None
    decline_reason: str | None
    requires_action: bool
    next_step: str | None
    language: str
    summary: str
    relevant_excerpt: str
    confidence: Confidence


def _nullable(type_: str, **extra: object) -> dict:
    return {"type": [type_, "null"], **extra}


# Hand-written strict schema: every property required, additionalProperties false,
# nullables expressed as ["<type>", "null"] — matches OpenRouter strict json_schema rules.
RESPONSE_SCHEMA: dict = {
    "type": "object",
    "additionalProperties": False,
    "properties": {
        "outcome": {"type": "string", "enum": list(Outcome.__args__)},
        "accepting_new_patients": _nullable("boolean"),
        "appointment_offered": {"type": "boolean"},
        "contact_method": {
            "type": ["string", "null"], "enum": [*ContactMethod.__args__, None]
        },
        "phone_number": _nullable("string"),
        "availability": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "properties": {
                    "kind": {"type": "string",
                             "enum": ["telephone", "consultation", "appointment_only"]},
                    "weekday": _nullable("integer"),
                    "start": _nullable("string"),
                    "end": _nullable("string"),
                    "raw": {"type": "string"},
                },
                "required": ["kind", "weekday", "start", "end", "raw"],
            },
        },
        "waitlist": {"type": "boolean"},
        "waitlist_estimate": _nullable("string"),
        "decline_reason": _nullable("string"),
        "requires_action": {"type": "boolean"},
        "next_step": _nullable("string"),
        "language": {"type": "string"},
        "summary": {"type": "string"},
        "relevant_excerpt": {"type": "string"},
        "confidence": {"type": "string", "enum": list(Confidence.__args__)},
    },
    "required": [
        "outcome", "accepting_new_patients", "appointment_offered", "contact_method",
        "phone_number", "availability", "waitlist", "waitlist_estimate",
        "decline_reason", "requires_action", "next_step", "language", "summary",
        "relevant_excerpt", "confidence",
    ],
}

_SYSTEM_PROMPT = (
    "You extract structured data from a reply email sent by a German psychotherapy "
    "practice (Psychotherapeut/Praxis) to a patient asking for a therapy placement. "
    "Read the email and fill every field. Extract only what the email actually states; "
    "when something is not stated, use null (or 'unclear' for outcome). Do not invent "
    "phone numbers, times, or reasons. Keep summary and relevant_excerpt faithful to the "
    "original wording (the excerpt must be a verbatim quote). Respond with JSON only."
    " For any phone or office hours the email mentions, fill `availability`: one entry per "
    "weekday+time range with kind 'telephone' (telefonische Erreichbarkeit) or 'consultation', "
    "weekday as 0=Monday..6=Sunday, start/end as 'HH:MM' (24h), and raw as the original text; "
    "use a single entry with kind 'appointment_only' and null weekday/start/end for "
    "'nach Vereinbarung'. Empty list if no times are stated."
)


def build_client(config: AnalysisConfig) -> OpenAI:
    from openai import OpenAI

    return OpenAI(base_url=_OPENROUTER_BASE_URL, api_key=config.openrouter_api_key)


def analyze(client: OpenAI, model: str, body_text: str) -> ResponseAnalysis:
    """Send a reply body to OpenRouter and return validated structured analysis.

    Privacy: routes only to zero-data-retention, non-collecting providers. Raises
    ``ValueError`` if the model returns malformed or schema-invalid JSON.
    """
    completion = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": _SYSTEM_PROMPT},
            {"role": "user", "content": body_text},
        ],
        response_format={
            "type": "json_schema",
            "json_schema": {
                "name": "response_analysis",
                "strict": True,
                "schema": RESPONSE_SCHEMA,
            },
        },
        extra_body={"provider": {"zdr": True, "data_collection": "deny"}},
    )
    content = completion.choices[0].message.content
    try:
        return ResponseAnalysis.model_validate_json(content)
    except (ValidationError, json.JSONDecodeError, TypeError) as e:
        raise ValueError(f"LLM returned invalid analysis JSON: {e}") from e
