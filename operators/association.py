from __future__ import annotations

import re
from typing import overload

from micro_cognitive_engine.core.models import Association, CognitiveObject, Pattern
from micro_cognitive_engine.memory.sqlite_store import SQLiteMemoryStore


class AssociationOperator:
    """Connects cognitive objects to each other and to lightweight memory."""

    _word_re = re.compile(r"\b[A-Za-zÁÉÍÓÚÜÑáéíóúüñ][\wÁÉÍÓÚÜÑáéíóúüñ'-]*\b")
    _stopwords = {
        "aunque",
        "como",
        "con",
        "cuando",
        "donde",
        "esta",
        "este",
        "esto",
        "para",
        "pero",
        "porque",
        "sobre",
        "that",
        "this",
        "with",
        "from",
        "into",
        "what",
        "when",
        "where",
        "which",
    }

    def __init__(
        self,
        memory: SQLiteMemoryStore | None = None,
        similarity_threshold: float = 0.2,
    ) -> None:
        self._memory = memory
        self.similarity_threshold = similarity_threshold

    @overload
    def run(self, value: CognitiveObject) -> CognitiveObject:
        ...

    @overload
    def run(self, value: list[CognitiveObject]) -> list[CognitiveObject]:
        ...

    def run(self, value: CognitiveObject | list[CognitiveObject]) -> CognitiveObject | list[CognitiveObject]:
        if isinstance(value, CognitiveObject):
            return self._associate_single(value)
        return self._associate_many(value)

    def _associate_single(self, value: CognitiveObject) -> CognitiveObject:
        associations = self._pattern_associations(value)
        associations.extend(self._memory_associations(value))
        return value.enrich(associations=value.associations + tuple(associations))

    def _associate_many(self, values: list[CognitiveObject]) -> list[CognitiveObject]:
        associations_by_id: dict[str, list[Association]] = {value.id: [] for value in values}
        keywords_by_id = {value.id: self.extract_keywords(value) for value in values}
        concepts_by_id = {value.id: self._candidate_concepts(value) for value in values}

        for value in values:
            associations_by_id[value.id].extend(self._pattern_associations(value))
            associations_by_id[value.id].extend(self._memory_associations(value))

        for index, source in enumerate(values):
            for target in values[index + 1 :]:
                source_keywords = keywords_by_id[source.id]
                target_keywords = keywords_by_id[target.id]
                shared_keywords = tuple(sorted(source_keywords & target_keywords))
                jaccard = self.jaccard_similarity(source_keywords, target_keywords)

                if jaccard >= self.similarity_threshold:
                    self._add_bidirectional(
                        associations_by_id,
                        source,
                        target,
                        relation_type="similar_to",
                        weight=jaccard,
                        evidence=shared_keywords,
                    )

                if shared_keywords:
                    self._add_bidirectional(
                        associations_by_id,
                        source,
                        target,
                        relation_type="mentions",
                        weight=min(0.45 + (0.08 * len(shared_keywords)), 0.85),
                        evidence=shared_keywords[:6],
                    )

                shared_concepts = tuple(sorted(concepts_by_id[source.id] & concepts_by_id[target.id]))
                if shared_concepts:
                    self._add_bidirectional(
                        associations_by_id,
                        source,
                        target,
                        relation_type="related_to",
                        weight=min(0.6 + (0.1 * len(shared_concepts)), 0.95),
                        evidence=shared_concepts[:6],
                    )

                if self._has_pattern(source, "contrast") or self._has_pattern(target, "contrast"):
                    if shared_keywords or shared_concepts:
                        self._add_bidirectional(
                            associations_by_id,
                            source,
                            target,
                            relation_type="contrasts",
                            weight=0.65,
                            evidence=(shared_keywords + shared_concepts)[:6],
                        )

                self._add_pattern_links(source, target, associations_by_id)
                self._add_pattern_links(target, source, associations_by_id)

        enriched = []
        for value in values:
            associations = tuple(self._deduplicate(value.associations + tuple(associations_by_id[value.id])))
            enriched.append(value.enrich(associations=associations))
            if self._memory is not None:
                for association in associations_by_id[value.id]:
                    self._memory.remember_association(association)
        return enriched

    def extract_keywords(self, value: CognitiveObject) -> set[str]:
        text = value.normalized_text or value.raw_text
        keywords = {
            match.group(0).lower()
            for match in self._word_re.finditer(text)
            if len(match.group(0)) >= 4 and match.group(0).lower() not in self._stopwords
        }
        keywords.update(concept.lower() for concept in self._candidate_concepts(value))
        return keywords

    @staticmethod
    def jaccard_similarity(source: set[str], target: set[str]) -> float:
        if not source and not target:
            return 0.0
        union = source | target
        if not union:
            return 0.0
        return len(source & target) / len(union)

    def _pattern_associations(self, value: CognitiveObject) -> list[Association]:
        associations: list[Association] = []
        for pattern in value.patterns:
            relation_type = self._relation_from_pattern(pattern)
            if relation_type is None:
                continue
            associations.append(
                Association(
                    source_id=value.id,
                    target_id=value.id,
                    relation_type=relation_type,
                    weight=pattern.confidence,
                    evidence=pattern.evidence or (pattern.value,),
                    confidence=pattern.confidence,
                    metadata={"pattern_type": pattern.type, "pattern_value": pattern.value},
                )
            )
        return associations

    def _memory_associations(self, value: CognitiveObject) -> list[Association]:
        if self._memory is None:
            return []

        associations: list[Association] = []
        for keyword in self.extract_keywords(value):
            associations.extend(self._memory.find_associations(keyword))
        associations.extend(self._memory.find_associations(value.id))
        return associations

    def _add_pattern_links(
        self,
        source: CognitiveObject,
        target: CognitiveObject,
        associations_by_id: dict[str, list[Association]],
    ) -> None:
        target_text = (target.normalized_text or target.raw_text).lower()
        for pattern in source.patterns:
            relation_type = self._relation_from_pattern(pattern)
            if relation_type not in {"defines", "causes"}:
                continue

            evidence_terms = self._pattern_terms(pattern)
            matched_terms = tuple(term for term in evidence_terms if term.lower() in target_text)
            if not matched_terms:
                continue

            associations_by_id[source.id].append(
                Association(
                    source_id=source.id,
                    target_id=target.id,
                    relation_type=relation_type,
                    weight=pattern.confidence,
                    evidence=matched_terms,
                    confidence=pattern.confidence,
                    metadata={"pattern_type": pattern.type},
                )
            )

    @staticmethod
    def _add_bidirectional(
        associations_by_id: dict[str, list[Association]],
        source: CognitiveObject,
        target: CognitiveObject,
        relation_type: str,
        weight: float,
        evidence: tuple[str, ...],
    ) -> None:
        associations_by_id[source.id].append(
            Association(
                source_id=source.id,
                target_id=target.id,
                relation_type=relation_type,
                weight=weight,
                evidence=evidence,
                confidence=weight,
            )
        )
        associations_by_id[target.id].append(
            Association(
                source_id=target.id,
                target_id=source.id,
                relation_type=relation_type,
                weight=weight,
                evidence=evidence,
                confidence=weight,
            )
        )

    @staticmethod
    def _relation_from_pattern(pattern: Pattern) -> str | None:
        return {
            "definition": "defines",
            "causality": "causes",
            "contrast": "contrasts",
            "candidate_concept": "mentions",
        }.get(pattern.type)

    @staticmethod
    def _pattern_terms(pattern: Pattern) -> tuple[str, ...]:
        terms = []
        for key in ("subject", "predicate", "cause", "effect"):
            value = pattern.metadata.get(key)
            if isinstance(value, str):
                terms.append(value)
        if not terms:
            terms.append(pattern.value)
        return tuple(terms)

    @staticmethod
    def _candidate_concepts(value: CognitiveObject) -> set[str]:
        return {
            pattern.value
            for pattern in value.patterns
            if pattern.type == "candidate_concept" and pattern.value
        }

    @staticmethod
    def _has_pattern(value: CognitiveObject, pattern_type: str) -> bool:
        return any(pattern.type == pattern_type for pattern in value.patterns)

    @staticmethod
    def _deduplicate(associations: tuple[Association, ...]) -> tuple[Association, ...]:
        seen: set[tuple[str, str, str, tuple[str, ...]]] = set()
        deduplicated: list[Association] = []
        for association in associations:
            key = (
                association.source_id,
                association.target_id,
                association.relation_type,
                association.evidence,
            )
            if key in seen:
                continue
            seen.add(key)
            deduplicated.append(association)
        return tuple(deduplicated)
