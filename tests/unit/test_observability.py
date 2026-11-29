import json
import logging
from datetime import UTC

from fortress.infrastructure.observability.logging import (
    JsonFormatter,
    configure_logging,
)
from fortress.infrastructure.observability.metrics import PipelineTimer


def test_json_formatter_returns_structured_log():
    record = logging.LogRecord(
        name="fortress.test",
        level=logging.INFO,
        pathname=__file__,
        lineno=10,
        msg="Pipeline completed",
        args=(),
        exc_info=None,
    )
    record.context = {
        "pipeline": "psc_eb_silver",
        "records_inserted": 6479,
    }

    result = json.loads(JsonFormatter().format(record))

    assert result["level"] == "INFO"
    assert result["logger"] == "fortress.test"
    assert result["message"] == "Pipeline completed"
    assert result["context"]["pipeline"] == "psc_eb_silver"
    assert result["context"]["records_inserted"] == 6479
    assert "timestamp" in result


def test_json_formatter_supports_records_without_context():
    record = logging.LogRecord(
        name="fortress.test",
        level=logging.WARNING,
        pathname=__file__,
        lineno=20,
        msg="Warning message",
        args=(),
        exc_info=None,
    )

    result = json.loads(JsonFormatter().format(record))

    assert result["message"] == "Warning message"
    assert "context" not in result


def test_configure_logging_does_not_duplicate_handlers():
    logger = configure_logging("fortress.test.observability")
    initial_count = len(logger.handlers)

    configure_logging("fortress.test.observability")

    assert len(logger.handlers) == initial_count
    assert initial_count >= 1


def test_pipeline_timer_measures_execution_time():
    timer = PipelineTimer()

    assert timer.duration_seconds >= 0
    assert timer.started_at.tzinfo == UTC
