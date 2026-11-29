"""Execution timing metrics for FORTRESS AI pipelines."""

from dataclasses import dataclass, field
from datetime import UTC, datetime
from time import perf_counter


@dataclass
class PipelineTimer:
    """Measure pipeline execution duration."""

    started_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    _start_counter: float = field(
        default_factory=perf_counter,
        repr=False,
    )

    @property
    def duration_seconds(self) -> float:
        """Return elapsed execution time in seconds."""

        return round(perf_counter() - self._start_counter, 3)
