from __future__ import annotations

import re
from typing import overload

from micro_cognitive_engine.core.models import CognitiveObject, Interpretation, Pattern


class InterpretationOperator:
    """Assigns functional meaning to patterns and associations."""

    _strong_claim_re = re.compile(
        r"\b(es|son|debe|siempre|nunca|demuestra|confirma|requiere|garantiza)\b",
        re.IGNORECASE,
    )

    @overload
    def run(self, value: CognitiveObject) -> CognitiveObject:
        ...

    @overload
    def run(self, value: list[CognitiveObject]) -> list[CognitiveObject]:
        ...

    def run(self, value: CognitiveObject | list[CognitiveObject]) -> CognitiveObject | list[CognitiveObject]:
        if isinstance(value, CognitiveObject):
            return self._interpret_object(value)
        return [self._interpret_object(item) for item in value]

    def _interpret_object(self, value: CognitiveObject) -> CognitiveObject:
        interpretation = self._build_interpretation(value)
        return value.enrich(
            interpretations=value.interpretations + (interpretation,),
            confidence=min(value.confidence, interpretation.confidence),
        )

    def _build_interpretation(self, value: CognitiveObject) -> Interpretation:
        pattern_types = {pattern.type for pattern in value.patterns}
        relation_types = {association.relation_type for association in value.associations}

        if "definition" in pattern_types or "defines" in relation_types:
            return self._from_patterns(
                label="definition",
                meaning="The object states or supports a concept definition.",
                confidence=0.88,
                patterns=value.patterns,
                activated=("definition",),
            )

        if "causality" in pattern_types or "causes" in relation_types:
            return self._from_patterns(
                label="cause_effect",
                meaning="The object describes a cause and effect relation.",
                confidence=0.86,
                patterns=value.patterns,
                activated=("causality",),
            )

        if "contrast" in pattern_types or "contrasts" in relation_types:
            return self._from_patterns(
                label="contrast",
                meaning="The object contrasts two ideas or conditions.",
                confidence=0.82,
                patterns=value.patterns,
                activated=("contrast",),
            )

        if "question" in pattern_types:
            return self._from_patterns(
                label="question",
                meaning="The object requests information or clarification.",
                confidence=0.84,
                patterns=value.patterns,
                activated=("question",),
            )

        if "instruction" in pattern_types:
            return self._from_patterns(
                label="instruction",
                meaning="The object requests or prescribes an action.",
                confidence=0.83,
                patterns=value.patterns,
                activated=("instruction",),
            )

        if self._is_claim(value):
            pattern_types = tuple(sorted(pattern_types)) or ("strong_statement",)
            return Interpretation(
                label="claim",
                meaning="The object asserts a proposition.",
                confidence=0.72,
                evidence=(self._clean(value.normalized_text or value.raw_text),),
                activated_patterns=pattern_types,
            )

        if relation_types or {"mentions", "related_to", "similar_to"} & relation_types:
            return Interpretation(
                label="evidence",
                meaning="The object provides supporting or related evidence.",
                confidence=0.68,
                evidence=self._association_evidence(value),
                activated_patterns=tuple(sorted(pattern_types)),
                metadata={"activated_relations": tuple(sorted(relation_types))},
            )

        return Interpretation(
            label="unknown",
            meaning="No functional interpretation was recognized.",
            confidence=0.45,
            evidence=(),
            activated_patterns=tuple(sorted(pattern_types)),
        )

    def _from_patterns(
        self,
        label: str,
        meaning: str,
        confidence: float,
        patterns: tuple[Pattern, ...],
        activated: tuple[str, ...],
        fallback_evidence: tuple[str, ...] = (),
    ) -> Interpretation:
        evidence = self._pattern_evidence(patterns, activated) or fallback_evidence
        active = tuple(pattern.type for pattern in patterns if pattern.type in set(activated))
        return Interpretation(
            label=label,
            meaning=meaning,
            confidence=confidence,
            evidence=evidence,
            activated_patterns=active or activated,
        )

    def _is_claim(self, value: CognitiveObject) -> bool:
        text = value.normalized_text or value.raw_text
        if not text.strip() or "question" in {pattern.type for pattern in value.patterns}:
            return False
        return bool(self._strong_claim_re.search(text)) or text.strip().endswith(".")

    @staticmethod
    def _pattern_evidence(patterns: tuple[Pattern, ...], activated: tuple[str, ...]) -> tuple[str, ...]:
        activated_set = set(activated)
        evidence: list[str] = []
        for pattern in patterns:
            if pattern.type not in activated_set:
                continue
            evidence.extend(pattern.evidence or (pattern.value,))
        return tuple(item for item in evidence if item)

    @staticmethod
    def _association_evidence(value: CognitiveObject) -> tuple[str, ...]:
        evidence: list[str] = []
        for association in value.associations:
            evidence.extend(association.evidence)
        return tuple(item for item in evidence if item)

    @staticmethod
    def _clean(text: str) -> str:
        return " ".join(text.strip().split())
