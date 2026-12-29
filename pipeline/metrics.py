from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class EngineMetrics:
    operation: str
    elapsed_ms: float
    objects_processed: int
    objects_retrieved: int = 0

