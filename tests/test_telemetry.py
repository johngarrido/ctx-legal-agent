"""Unit tests for telemetry, structured JSON logging, PII redaction, and OpenTelemetry tracing."""

import json
import logging
from legal_agent.telemetry import JSONFormatter, redact_pii, sanitize_data, get_tracer


def test_redact_pii_emails_and_phones():
    raw_text = "Contact counsel at john.doe@legal.com or call +1 (555) 123-4567 for CPF 123.456.789-00."
    sanitized = redact_pii(raw_text)

    assert "john.doe@legal.com" not in sanitized
    assert "[REDACTED_EMAIL]" in sanitized
    assert "+1 (555) 123-4567" not in sanitized
    assert "[REDACTED_PHONE]" in sanitized
    assert "123.456.789-00" not in sanitized
    assert "[REDACTED_CPF]" in sanitized


def test_sanitize_data_nested_structures():
    nested = {
        "user_email": "jane@corp.org",
        "contacts": ["+1-800-555-0199"],
        "metadata": {"card": "4111 1111 1111 1111"},
    }
    cleaned = sanitize_data(nested)

    assert cleaned["user_email"] == "[REDACTED_EMAIL]"
    assert cleaned["contacts"][0] == "[REDACTED_PHONE]"
    assert cleaned["metadata"]["card"] == "[REDACTED_CARD]"


def test_json_formatter_outputs_valid_json():
    formatter = JSONFormatter()
    record = logging.LogRecord(
        name="test_logger",
        level=logging.INFO,
        pathname="test.py",
        lineno=10,
        msg="User email is user@example.com",
        args=(),
        exc_info=None,
    )
    record.intent = "Test JSON logging"
    record.outcome = "Pass"

    formatted = formatter.format(record)
    data = json.loads(formatted)

    assert data["level"] == "INFO"
    assert "user@example.com" not in data["message"]
    assert "[REDACTED_EMAIL]" in data["message"]
    assert data["intent"] == "Test JSON logging"
    assert data["outcome"] == "Pass"


def test_opentelemetry_tracer_active():
    tracer = get_tracer()
    with tracer.start_as_current_span("test_span") as span:
        assert span.is_recording()
