from __future__ import annotations

import re
from uuid import uuid5, NAMESPACE_URL
from typing import overload

from micro_cognitive_engine.core.models import CognitiveObject, CognitiveResolution, CognitiveUnit, Pattern


class CognitiveRecognitionOperator:
    """Promotes surface patterns into higher-resolution cognitive units."""

    _word_re = re.compile(r"\b[A-Za-zÁÉÍÓÚÜÑáéíóúüñ][\wÁÉÍÓÚÜÑáéíóúüñ'-]*\b")
    _stopwords = {
        "aunque",
        "como",
        "cuando",
        "donde",
        "esta",
        "este",
        "para",
        "pero",
        "porque",
        "sobre",
        "tiene",
        "entre",
        "with",
        "from",
        "that",
        "this",
    }

    @overload
    def run(self, value: CognitiveObject) -> CognitiveObject:
        ...

    @overload
    def run(self, value: list[CognitiveObject]) -> list[CognitiveObject]:
        ...

    def run(self, value: CognitiveObject | list[CognitiveObject]) -> CognitiveObject | list[CognitiveObject]:
        if isinstance(value, CognitiveObject):
            return self._recognize_object(value)
        return [self._recognize_object(item) for item in value]

    def _recognize_object(self, value: CognitiveObject) -> CognitiveObject:
        units = []
        units.extend(self._concept_units(value))
        units.extend(self._proposition_units(value))
        units.extend(self._term_units(value))
        idea = self._idea_unit(value, tuple(units))
        if idea is not None:
            units.append(idea)
        return value.enrich(cognitive_units=value.cognitive_units + tuple(self._deduplicate(units)))

    def _concept_units(self, value: CognitiveObject) -> list[CognitiveUnit]:
        units = []
        for pattern in value.patterns:
            if pattern.type != "definition":
                continue
            subject = pattern.metadata.get("subject")
            label = str(subject or pattern.value.split("->", 1)[0]).strip()
            units.append(
                self._unit(
                    label=label,
                    resolution=CognitiveResolution.CONCEPT,
                    source_object_id=value.id,
                    evidence=pattern.evidence or (pattern.value,),
                    activation_weight=0.9,
                    semantic_weight=0.85,
                    plasticity=0.25,
                    metadata={"pattern_type": pattern.type, "predicate": pattern.metadata.get("predicate", "")},
                )
            )
        return units

    def _proposition_units(self, value: CognitiveObject) -> list[CognitiveUnit]:
        units = []
        for pattern in value.patterns:
            if pattern.type != "causality":
                continue
            cause = str(pattern.metadata.get("cause", "")).strip()
            effect = str(pattern.metadata.get("effect", "")).strip()
            relation = str(pattern.metadata.get("marker", "causes")).strip()
            label = f"{cause} {relation} {effect}".strip() or pattern.value
            units.append(
                self._unit(
                    label=label,
                    resolution=CognitiveResolution.PROPOSITION,
                    source_object_id=value.id,
                    evidence=pattern.evidence or (pattern.value,),
                    activation_weight=0.88,
                    semantic_weight=0.8,
                    plasticity=0.35,
                    metadata={
                        "pattern_type": pattern.type,
                        "subject": cause,
                        "relation": relation,
                        "object": effect,
                    },
                )
            )
        return units

    def _term_units(self, value: CognitiveObject) -> list[CognitiveUnit]:
        units = []
        seen = {unit.label.lower() for unit in value.cognitive_units}
        for pattern in value.patterns:
            if pattern.type != "candidate_concept":
                continue
            label = pattern.value.strip()
            if not label or label.lower() in seen or len(label) < 3:
                continue
            units.append(
                self._unit(
                    label=label,
                    resolution=CognitiveResolution.TERM,
                    source_object_id=value.id,
                    evidence=pattern.evidence or (label,),
                    activation_weight=0.55 + min(pattern.confidence, 0.4),
                    semantic_weight=0.45,
                    plasticity=0.7,
                    metadata={"pattern_type": pattern.type},
                )
            )
            seen.add(label.lower())
            if len(units) >= 8:
                break
        return units

    def _idea_unit(
        self,
        value: CognitiveObject,
        units: tuple[CognitiveUnit, ...],
    ) -> CognitiveUnit | None:
        labels = tuple(
            dict.fromkeys(
                unit.label
                for unit in units
                if unit.resolution in {CognitiveResolution.CONCEPT, CognitiveResolution.TERM}
            )
        )
        has_connector = any(pattern.type in {"causality", "contrast", "enumeration"} for pattern in value.patterns)
        if len(labels) < 2 or not has_connector:
            return None
        label = " + ".join(labels[:3])
        return self._unit(
            label=label,
            resolution=CognitiveResolution.IDEA,
            source_object_id=value.id,
            evidence=(value.normalized_text or value.raw_text,),
            activation_weight=0.72,
            semantic_weight=0.68,
            plasticity=0.55,
            associations=tuple(unit.id for unit in units if unit.label in labels[:3]),
            metadata={"connected_labels": labels[:3]},
        )

    def _unit(
        self,
        label: str,
        resolution: CognitiveResolution,
        source_object_id: str,
        evidence: tuple[str, ...],
        activation_weight: float,
        semantic_weight: float,
        plasticity: float,
        associations: tuple[str, ...] = (),
        metadata: dict[str, object] | None = None,
    ) -> CognitiveUnit:
        normalized_label = " ".join(label.strip().split())
        unit_id = str(uuid5(NAMESPACE_URL, f"{source_object_id}:{resolution}:{normalized_label.lower()}"))
        return CognitiveUnit(
            id=unit_id,
            label=normalized_label,
            resolution=resolution,
            source_object_id=source_object_id,
            evidence=evidence,
            activation_weight=round(activation_weight, 3),
            semantic_weight=round(semantic_weight, 3),
            plasticity=round(plasticity, 3),
            associations=associations,
            metadata=metadata or {},
        )

    @staticmethod
    def _deduplicate(units: list[CognitiveUnit]) -> tuple[CognitiveUnit, ...]:
        seen = set()
        deduplicated = []
        for unit in units:
            key = (unit.label.lower(), unit.resolution, unit.source_object_id)
            if key in seen:
                continue
            seen.add(key)
            deduplicated.append(unit)
        return tuple(deduplicated)

