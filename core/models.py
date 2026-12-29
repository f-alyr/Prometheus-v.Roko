from __future__ import annotations

from dataclasses import asdict, dataclass, field, replace
from datetime import UTC, datetime
from enum import StrEnum
import json
from typing import Any, Self
from uuid import uuid4


JsonDict = dict[str, Any]


def utc_now() -> datetime:
    return datetime.now(UTC)


def _json_default(value: object) -> str:
    if isinstance(value, datetime):
        return value.isoformat()
    raise TypeError(f"Object of type {type(value).__name__} is not JSON serializable")


class SerializableDataclass:
    """Mixin for compact dict and JSON serialization."""

    def to_dict(self) -> JsonDict:
        return asdict(self)

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), default=_json_default, ensure_ascii=False)


class CognitiveResolution(StrEnum):
    TOKEN = "token"
    TERM = "term"
    CONCEPT = "concept"
    IDEA = "idea"
    PROPOSITION = "proposition"


@dataclass(frozen=True, slots=True)
class Pattern(SerializableDataclass):
    type: str
    value: str
    evidence: tuple[str, ...] = ()
    confidence: float = 1.0
    span: tuple[int, int] | None = None
    metadata: JsonDict = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class Association(SerializableDataclass):
    source_id: str
    target_id: str
    relation_type: str
    weight: float = 1.0
    evidence: tuple[str, ...] = ()
    confidence: float = 1.0
    metadata: JsonDict = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class Interpretation(SerializableDataclass):
    label: str
    meaning: str
    confidence: float = 1.0
    evidence: tuple[str, ...] = ()
    activated_patterns: tuple[str, ...] = ()
    metadata: JsonDict = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class Transformation(SerializableDataclass):
    kind: str
    content: str
    confidence: float = 1.0
    metadata: JsonDict = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class ResponsePlan(SerializableDataclass):
    intent: str
    thesis: str = ""
    supporting_objects: tuple[str, ...] = ()
    relations_used: tuple[str, ...] = ()
    uncertainty: float = 0.0
    answer_strategy: str = ""
    missing_information: tuple[str, ...] = ()
    message: str = ""
    confidence: float = 1.0
    metadata: JsonDict = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class CognitiveUnit(SerializableDataclass):
    id: str
    label: str
    resolution: CognitiveResolution
    source_object_id: str
    evidence: tuple[str, ...] = ()
    activation_weight: float = 1.0
    semantic_weight: float = 1.0
    plasticity: float = 0.5
    associations: tuple[str, ...] = ()
    metadata: JsonDict = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class SemanticNeighborhood(SerializableDataclass):
    unit_id: str
    related_units: tuple[str, ...] = ()
    relation_weights: dict[str, float] = field(default_factory=dict)
    dominant_context: str = ""
    inferred_meaning: str = ""


@dataclass(frozen=True, slots=True)
class SemanticCalibration(SerializableDataclass):
    before_weights: dict[str, float] = field(default_factory=dict)
    after_weights: dict[str, float] = field(default_factory=dict)
    activated_context: tuple[str, ...] = ()
    calibration_reason: str = ""
    confidence: float = 1.0


@dataclass(frozen=True, slots=True)
class CognitiveObject(SerializableDataclass):
    """A minimal processable knowledge unit enriched by cognitive operators."""

    raw_text: str
    normalized_text: str = ""
    patterns: tuple[Pattern, ...] = ()
    associations: tuple[Association, ...] = ()
    interpretations: tuple[Interpretation, ...] = ()
    transformations: tuple[Transformation, ...] = ()
    response_hints: tuple[ResponsePlan, ...] = ()
    cognitive_units: tuple[CognitiveUnit, ...] = ()
    weight: float = 1.0
    confidence: float = 1.0
    metadata: JsonDict = field(default_factory=dict)
    id: str = field(default_factory=lambda: str(uuid4()))
    created_at: datetime = field(default_factory=utc_now)

    @classmethod
    def from_text(cls, raw_text: str, metadata: JsonDict | None = None) -> Self:
        return cls(raw_text=raw_text, metadata=metadata or {})

    def enrich(self, **changes: Any) -> Self:
        return replace(self, **changes)


# Backward-compatible names from the initial skeleton.
AssociationLink = Association
PipelineResult = CognitiveObject
