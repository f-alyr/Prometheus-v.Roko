from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class EngineConfig:
    max_chunk_chars: int = 1_000
    max_depth: int = 3
    max_retrieved_chunks: int = 12
    max_assimilation_batch_size: int = 64
    similar_candidate_limit: int = 64
    enable_metrics: bool = True

