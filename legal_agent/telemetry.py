"""Observability, structured JSON logging, PII redaction, and OpenTelemetry tracing."""

import json
import logging
import re
from typing import Any, Dict, Optional

from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor, ConsoleSpanExporter

# -----------------------------------------------------------------------------
# 1. OpenTelemetry Setup
# -----------------------------------------------------------------------------
provider = TracerProvider()
processor = SimpleSpanProcessor(ConsoleSpanExporter())
if not provider._active_span_processor._span_processors:  # pylint: disable=protected-access
    provider.add_span_processor(processor)

trace.set_tracer_provider(provider)
tracer = trace.get_tracer("legal_agent.telemetry")


def get_tracer():
    """Returns the OpenTelemetry tracer instance."""
    return tracer


# -----------------------------------------------------------------------------
# 2. PII Redaction Mechanism
# -----------------------------------------------------------------------------
PII_PATTERNS = [
    # Email
    (re.compile(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}"), "[REDACTED_EMAIL]"),
    # Credit Card (evaluated before general phone pattern)
    (re.compile(r"\b(?:\d[ -]*?){13,16}\b"), "[REDACTED_CARD]"),
    # Brazilian CPF / SSN style identifiers
    (re.compile(r"\b\d{3}\.\d{3}\.\d{3}-\d{2}\b"), "[REDACTED_CPF]"),
    (re.compile(r"\b\d{3}-\d{2}-\d{4}\b"), "[REDACTED_SSN]"),
    # Phone numbers
    (re.compile(r"\b(?:\+\d{1,3}[-.\s]?)?\(?\d{2,4}\)?[-.\s]?\d{3,5}[-.\s]?\d{4}\b|\+\d{1,3}-\d{3}-\d{3}-\d{4}"), "[REDACTED_PHONE]"),
]


def redact_pii(text: Optional[str]) -> str:
    """Redacts personally identifiable information (PII) from text strings.

    Args:
        text: Input string potentially containing PII.

    Returns:
        String with PII replaced by redaction placeholders.
    """
    if not text:
        return ""

    sanitized = text
    for pattern, replacement in PII_PATTERNS:
        sanitized = pattern.sub(replacement, sanitized)
    return sanitized


def sanitize_data(data: Any) -> Any:
    """Recursively redacts PII from dictionaries, lists, and strings."""
    if isinstance(data, str):
        return redact_pii(data)
    elif isinstance(data, dict):
        return {key: sanitize_data(val) for key, val in data.items()}
    elif isinstance(data, list):
        return [sanitize_data(item) for item in data]
    return data


# -----------------------------------------------------------------------------
# 3. Structured JSON Formatter
# -----------------------------------------------------------------------------
class JSONFormatter(logging.Formatter):
    """Custom logging formatter that outputs log records as structured JSON."""

    def format(self, record: logging.LogRecord) -> str:
        log_object: Dict[str, Any] = {
            "timestamp": self.formatTime(record, self.datefmt),
            "level": record.levelname,
            "logger": record.name,
            "message": redact_pii(record.getMessage()),
        }

        # Include structured extra fields if present
        for attr in ("intent", "outcome", "trace_id", "user_id", "agent_name", "tool_name", "error_code"):
            if hasattr(record, attr):
                val = getattr(record, attr)
                log_object[attr] = sanitize_data(val)

        return json.dumps(log_object)


def setup_logger(name: str = "legal_agent") -> logging.Logger:
    """Configures and returns a logger with structured JSON formatting."""
    logger = logging.getLogger(name)
    logger.setLevel(logging.INFO)

    if not logger.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(JSONFormatter())
        logger.addHandler(handler)

    return logger


logger = setup_logger("legal_agent.telemetry")
