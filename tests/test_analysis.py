import json
from unittest.mock import MagicMock

import pytest

from therapy.analysis import AvailabilitySlot, ResponseAnalysis, analyze, RESPONSE_SCHEMA


_VALID = {
    "outcome": "declined", "accepting_new_patients": False, "appointment_offered": False,
    "contact_method": "phone", "phone_number": "030 123456",
    "availability": [], "waitlist": True, "waitlist_estimate": "ca. 3 Monate",
    "decline_reason": "keine Kapazitaet", "requires_action": True,
    "next_step": "anrufen", "language": "de", "summary": "Absage mit Warteliste.",
    "relevant_excerpt": "Kein Platz frei.", "confidence": "high",
}


def _fake_client(content):
    client = MagicMock()
    message = MagicMock()
    message.content = content
    choice = MagicMock()
    choice.message = message
    client.chat.completions.create.return_value = MagicMock(choices=[choice])
    return client


def test_analyze_parses_valid_json():
    client = _fake_client(json.dumps(_VALID))
    result = analyze(client, "openai/gpt-4o-mini", "Leider kein Platz.")
    assert isinstance(result, ResponseAnalysis)
    assert result.outcome == "declined"
    assert result.phone_number == "030 123456"
    assert result.waitlist is True


def test_analyze_enforces_privacy_routing():
    client = _fake_client(json.dumps(_VALID))
    analyze(client, "openai/gpt-4o-mini", "body")
    kwargs = client.chat.completions.create.call_args.kwargs
    assert kwargs["extra_body"]["provider"]["zdr"] is True
    assert kwargs["extra_body"]["provider"]["data_collection"] == "deny"
    assert kwargs["response_format"]["type"] == "json_schema"
    assert kwargs["response_format"]["json_schema"]["strict"] is True


def test_analyze_rejects_malformed_json():
    client = _fake_client("not json at all")
    with pytest.raises(ValueError):
        analyze(client, "openai/gpt-4o-mini", "body")


def test_schema_is_strict_and_closed():
    assert RESPONSE_SCHEMA["additionalProperties"] is False
    assert set(RESPONSE_SCHEMA["required"]) == set(RESPONSE_SCHEMA["properties"])


def test_response_analysis_has_structured_availability():
    assert "availability" in ResponseAnalysis.model_fields
    assert "phone_call_times" not in ResponseAnalysis.model_fields


def test_availability_slot_validates():
    s = AvailabilitySlot(kind="telephone", weekday=0, start="12:00", end="13:00", raw="Mo 12-13")
    assert s.kind == "telephone"


def test_schema_lists_availability_as_required_array():
    props = RESPONSE_SCHEMA["properties"]
    assert props["availability"]["type"] == "array"
    assert "availability" in RESPONSE_SCHEMA["required"]
    assert "phone_call_times" not in RESPONSE_SCHEMA["required"]
    assert "phone_call_times" not in props
    item = props["availability"]["items"]
    assert item["additionalProperties"] is False
    assert set(item["required"]) == {"kind", "weekday", "start", "end", "raw"}
