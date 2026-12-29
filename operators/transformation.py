from __future__ import annotations

import re
from typing import Any

from micro_cognitive_engine.core.models import (
    CognitiveObject,
    CognitiveResolution,
    CognitiveUnit,
    ResponsePlan,
    SemanticCalibration,
    SemanticNeighborhood,
    Transformation,
)


class TransformationOperator:
    """Transforms interpreted objects into response-oriented structures."""

    _definition_question_re = re.compile(r"(?:que|qué|what)\s+es\s+(?P<concept>[^?]+)", re.IGNORECASE)
    _relation_question_re = re.compile(
        r"(?:como|cómo|how)\s+se\s+relaciona\s+(?P<a>.+?)\s+con\s+(?P<b>[^?]+)",
        re.IGNORECASE,
    )
    _summary_re = re.compile(r"\b(resume|resumen|summarize|summary)\b", re.IGNORECASE)
    _dominant_concepts_re = re.compile(
        r"\b(conceptos?\s+(dominan|dominante|principales)|dominant\s+concepts?)\b",
        re.IGNORECASE,
    )
    _dominant_idea_re = re.compile(
        r"\b(idea\s+(principal|dominante|emerge)|dominant\s+idea|main\s+idea)\b",
        re.IGNORECASE,
    )
    _causal_structure_re = re.compile(
        r"\b(que\s+causa\s+que|qu[eÃ©]\s+causa\s+qu[eÃ©]|estructura\s+causal|causal\s+structure)\b",
        re.IGNORECASE,
    )
    _semantic_tension_re = re.compile(
        r"\b(contradicci[oÃ³]n|contraste|tensi[oÃ³]n\s+sem[aÃ¡]ntica|semantic\s+tension)\b",
        re.IGNORECASE,
    )
    _plasticity_re = re.compile(
        r"\b(plasticidad|recalibraci[oÃ³]n|qu[eÃ©]\s+cambi[oÃ³]\s+despu[eÃ©]s|what\s+changed)\b",
        re.IGNORECASE,
    )
    _word_re = re.compile(r"\b[A-Za-zÁÉÍÓÚÜÑáéíóúüñ][\wÁÉÍÓÚÜÑáéíóúüñ'-]*\b")

    def run(
        self,
        question: CognitiveObject | str,
        objects: list[CognitiveObject] | None = None,
        max_depth: int = 3,
        semantic_context: dict[str, object] | None = None,
    ) -> CognitiveObject | ResponsePlan:
        if isinstance(question, CognitiveObject) and objects is None:
            return self._enrich_object(question)
        if not isinstance(question, str) or objects is None:
            raise TypeError("run expects either CognitiveObject or (question: str, objects: list[CognitiveObject])")
        if max_depth < 0:
            raise ValueError("max_depth must be zero or greater")
        return self._compose_response_plan(
            question,
            objects,
            depth=0,
            max_depth=max_depth,
            semantic_context=semantic_context or {},
        )

    def _enrich_object(self, value: CognitiveObject) -> CognitiveObject:
        normalized = " ".join(value.raw_text.strip().split())
        latest_interpretation = value.interpretations[-1] if value.interpretations else None
        meaning = latest_interpretation.meaning if latest_interpretation else "No interpretation available."
        label = latest_interpretation.label if latest_interpretation else "unknown"
        transformations = (
            Transformation(
                kind="normalized_text",
                content=normalized,
                metadata={"source_input_id": value.id},
            ),
            Transformation(
                kind="interpretation_summary",
                content=meaning,
                metadata={"label": label},
            ),
        )
        return value.enrich(
            normalized_text=normalized,
            transformations=value.transformations + transformations,
        )

    def _compose_response_plan(
        self,
        question: str,
        objects: list[CognitiveObject],
        depth: int,
        max_depth: int,
        semantic_context: dict[str, object],
    ) -> ResponsePlan:
        if depth >= max_depth:
            return ResponsePlan(
                intent="unknown",
                thesis="No response plan could be composed within max_depth.",
                uncertainty=1.0,
                answer_strategy="stop_at_depth_limit",
                missing_information=("More transformation depth is required.",),
                metadata={"max_depth": max_depth, "depth": depth},
            )

        intent_info = self.question_to_intent(question)
        concept_map = self.document_to_concept_map(objects)
        claim_map = self.evidence_to_claim(objects)
        related_plan = self.related_objects_to_answer_plan(objects)

        intent = intent_info["intent"]
        if intent == "define_concept":
            return self._plan_definition(question, objects, intent_info, concept_map, claim_map, related_plan)
        if intent == "relate_concepts":
            return self._plan_relation(question, objects, intent_info, concept_map, related_plan)
        if intent == "summarize_document":
            return self._plan_summary(question, objects, concept_map, claim_map, related_plan)
        if intent == "dominant_concepts":
            return self._plan_dominant_concepts(question, objects, semantic_context, related_plan)
        if intent == "dominant_idea":
            return self._plan_dominant_idea(question, objects, semantic_context, related_plan)
        if intent == "causal_structure":
            return self._plan_causal_structure(question, objects, semantic_context, related_plan)
        if intent == "semantic_tension":
            return self._plan_semantic_tension(question, objects, semantic_context, related_plan)
        if intent == "plasticity_analysis":
            return self._plan_plasticity_analysis(question, objects, semantic_context, related_plan)

        return ResponsePlan(
            intent=intent,
            thesis="The question intent is unclear from the available rules.",
            supporting_objects=tuple(value.id for value in objects[:3]),
            relations_used=related_plan["relations_used"],
            uncertainty=0.75,
            answer_strategy="ask_for_clarification",
            missing_information=("A clearer question intent is required.",),
            metadata={"question": question, "transformations": ("question_to_intent",)},
        )

    def document_to_concept_map(self, objects: list[CognitiveObject]) -> dict[str, tuple[str, ...]]:
        concept_map: dict[str, set[str]] = {}
        for value in objects:
            for pattern in value.patterns:
                if pattern.type == "candidate_concept":
                    concept_map.setdefault(pattern.value.lower(), set()).add(value.id)
                if pattern.type == "definition":
                    subject = pattern.metadata.get("subject")
                    if isinstance(subject, str):
                        concept_map.setdefault(subject.lower(), set()).add(value.id)
        return {concept: tuple(sorted(ids)) for concept, ids in concept_map.items()}

    def question_to_intent(self, question: str) -> dict[str, Any]:
        normalized = self._normalize(question)
        definition_match = self._definition_question_re.search(normalized)
        if definition_match:
            return {"intent": "define_concept", "concept": self._clean_concept(definition_match.group("concept"))}

        relation_match = self._relation_question_re.search(normalized)
        if relation_match:
            return {
                "intent": "relate_concepts",
                "concept_a": self._clean_concept(relation_match.group("a")),
                "concept_b": self._clean_concept(relation_match.group("b")),
            }

        if self._summary_re.search(normalized):
            return {"intent": "summarize_document"}
        if self._dominant_concepts_re.search(normalized) or (
            "concept" in normalized and ("dominan" in normalized or "principales" in normalized)
        ):
            return {"intent": "dominant_concepts"}
        if self._dominant_idea_re.search(normalized) or (
            "idea" in normalized and ("principal" in normalized or "emerge" in normalized)
        ):
            return {"intent": "dominant_idea"}
        if self._causal_structure_re.search(normalized) or (
            "causa" in normalized and ("que" in normalized or "qué" in normalized)
        ):
            return {"intent": "causal_structure"}
        if self._semantic_tension_re.search(normalized) or any(
            marker in normalized for marker in ("contradic", "contraste", "tension", "tensión")
        ):
            return {"intent": "semantic_tension"}
        if "segundo documento" in normalized:
            return {"intent": "plasticity_analysis"}
        if self._plasticity_re.search(normalized) or (
            ("cambio" in normalized or "cambió" in normalized or "cambio" in normalized)
            and "despues" in normalized
        ):
            return {"intent": "plasticity_analysis"}

        return {"intent": "unknown"}

    def evidence_to_claim(self, objects: list[CognitiveObject]) -> dict[str, tuple[str, ...]]:
        claims: dict[str, list[str]] = {}
        for value in objects:
            for interpretation in value.interpretations:
                if interpretation.label in {"claim", "definition", "evidence"}:
                    claims.setdefault(interpretation.label, []).append(value.id)
        return {label: tuple(ids) for label, ids in claims.items()}

    def related_objects_to_answer_plan(self, objects: list[CognitiveObject]) -> dict[str, tuple[str, ...]]:
        relations = sorted(
            {
                association.relation_type
                for value in objects
                for association in value.associations
            }
        )
        supporting = tuple(value.id for value in objects if value.interpretations or value.associations or value.patterns)
        return {"relations_used": tuple(relations), "supporting_objects": supporting}

    def contrast_to_comparison(self, objects: list[CognitiveObject]) -> dict[str, tuple[str, ...]]:
        evidence = []
        object_ids = []
        for value in objects:
            if self._has_interpretation(value, "contrast") or self._has_pattern(value, "contrast"):
                object_ids.append(value.id)
                evidence.extend(self._object_evidence(value))
        return {"supporting_objects": tuple(object_ids), "evidence": tuple(evidence)}

    def cause_effect_to_explanation(self, objects: list[CognitiveObject]) -> dict[str, tuple[str, ...]]:
        evidence = []
        object_ids = []
        for value in objects:
            if self._has_interpretation(value, "cause_effect") or self._has_pattern(value, "causality"):
                object_ids.append(value.id)
                evidence.extend(self._object_evidence(value))
        return {"supporting_objects": tuple(object_ids), "evidence": tuple(evidence)}

    def _plan_definition(
        self,
        question: str,
        objects: list[CognitiveObject],
        intent_info: dict[str, Any],
        concept_map: dict[str, tuple[str, ...]],
        claim_map: dict[str, tuple[str, ...]],
        related_plan: dict[str, tuple[str, ...]],
    ) -> ResponsePlan:
        concept = intent_info["concept"]
        supporting = self._objects_for_concept(concept, concept_map, objects)
        definition_objects = tuple(
            value.id
            for value in supporting
            if self._has_interpretation(value, "definition") or self._has_pattern(value, "definition")
        )
        supporting_ids = definition_objects or tuple(value.id for value in supporting) or claim_map.get("definition", ())
        thesis = self._definition_thesis(concept, supporting) if supporting else f"No definition for {concept} was found."
        missing = () if supporting_ids else (f"Definition evidence for {concept}",)
        return ResponsePlan(
            intent="define_concept",
            thesis=thesis,
            supporting_objects=supporting_ids,
            relations_used=related_plan["relations_used"],
            uncertainty=0.15 if supporting_ids else 0.85,
            answer_strategy="answer_with_definition_and_supporting_evidence",
            missing_information=missing,
            metadata={
                "question": question,
                "concept": concept,
                "transformations": (
                    "question_to_intent",
                    "document_to_concept_map",
                    "evidence_to_claim",
                    "related_objects_to_answer_plan",
                ),
            },
        )

    def _plan_relation(
        self,
        question: str,
        objects: list[CognitiveObject],
        intent_info: dict[str, Any],
        concept_map: dict[str, tuple[str, ...]],
        related_plan: dict[str, tuple[str, ...]],
    ) -> ResponsePlan:
        concept_a = intent_info["concept_a"]
        concept_b = intent_info["concept_b"]
        a_objects = set(concept_map.get(concept_a.lower(), ()))
        b_objects = set(concept_map.get(concept_b.lower(), ()))
        if not a_objects:
            a_objects = set(self._object_ids_mentioning(concept_a, objects))
        if not b_objects:
            b_objects = set(self._object_ids_mentioning(concept_b, objects))
        supporting_ids = tuple(sorted(a_objects | b_objects))
        direct_relations = self._relations_between(supporting_ids, objects)
        contrast = self.contrast_to_comparison(objects)
        cause_effect = self.cause_effect_to_explanation(objects)
        relations_used = tuple(sorted(set(related_plan["relations_used"] + direct_relations)))
        missing = []
        if not a_objects:
            missing.append(f"Evidence for {concept_a}")
        if not b_objects:
            missing.append(f"Evidence for {concept_b}")
        if not relations_used:
            missing.append("Explicit relation evidence")
        thesis = (
            f"{concept_a} and {concept_b} are connected through {', '.join(relations_used)}."
            if relations_used
            else f"The relationship between {concept_a} and {concept_b} is not explicit in memory."
        )
        return ResponsePlan(
            intent="relate_concepts",
            thesis=thesis,
            supporting_objects=supporting_ids,
            relations_used=relations_used,
            uncertainty=0.25 if supporting_ids and relations_used else 0.8,
            answer_strategy="compare_shared_objects_and_explain_relations",
            missing_information=tuple(missing),
            metadata={
                "question": question,
                "concept_a": concept_a,
                "concept_b": concept_b,
                "contrast": contrast,
                "cause_effect": cause_effect,
                "transformations": (
                    "question_to_intent",
                    "document_to_concept_map",
                    "related_objects_to_answer_plan",
                    "contrast_to_comparison",
                    "cause_effect_to_explanation",
                ),
            },
        )

    def _plan_summary(
        self,
        question: str,
        objects: list[CognitiveObject],
        concept_map: dict[str, tuple[str, ...]],
        claim_map: dict[str, tuple[str, ...]],
        related_plan: dict[str, tuple[str, ...]],
    ) -> ResponsePlan:
        concepts = tuple(sorted(concept_map.keys())[:8])
        labels = tuple(
            sorted(
                {
                    interpretation.label
                    for value in objects
                    for interpretation in value.interpretations
                    if interpretation.label != "unknown"
                }
            )
        )
        thesis = (
            f"The document centers on {', '.join(concepts)}."
            if concepts
            else "The document can be summarized from the available cognitive objects."
        )
        strategy_parts = ["summarize_core_concepts"]
        if labels:
            strategy_parts.append("group_by_interpretation_labels")
        return ResponsePlan(
            intent="summarize_document",
            thesis=thesis,
            supporting_objects=tuple(value.id for value in objects),
            relations_used=related_plan["relations_used"],
            uncertainty=0.2 if objects else 0.9,
            answer_strategy="+".join(strategy_parts),
            missing_information=() if objects else ("Document objects",),
            metadata={
                "question": question,
                "concepts": concepts,
                "claim_map": claim_map,
                "interpretation_labels": labels,
                "transformations": (
                    "question_to_intent",
                    "document_to_concept_map",
                    "evidence_to_claim",
                    "related_objects_to_answer_plan",
                ),
            },
        )

    def _plan_dominant_concepts(
        self,
        question: str,
        objects: list[CognitiveObject],
        semantic_context: dict[str, object],
        related_plan: dict[str, tuple[str, ...]],
    ) -> ResponsePlan:
        units = self._semantic_units(
            semantic_context,
            "dominant_concepts",
            (CognitiveResolution.CONCEPT,),
        )
        if not units:
            units = self._units_from_objects(objects, (CognitiveResolution.CONCEPT, CognitiveResolution.TERM))
        concepts = tuple(dict.fromkeys(unit.label for unit in self._rank_units(units)[:8]))
        supporting = self._supporting_from_units(units, objects)
        thesis = (
            "Dominant concepts: " + ", ".join(concepts) + "."
            if concepts
            else "No dominant concepts were found in the cognitive units."
        )
        return ResponsePlan(
            intent="dominant_concepts",
            thesis=thesis,
            supporting_objects=supporting,
            relations_used=related_plan["relations_used"],
            uncertainty=0.2 if concepts else 0.85,
            answer_strategy="inspect_cognitive_units_by_concept_weight",
            missing_information=() if concepts else ("Cognitive units with concept resolution",),
            metadata={
                "question": question,
                "concepts": concepts,
                "transformations": ("question_to_intent", "cognitive_units_to_dominant_concepts"),
            },
        )

    def _plan_dominant_idea(
        self,
        question: str,
        objects: list[CognitiveObject],
        semantic_context: dict[str, object],
        related_plan: dict[str, tuple[str, ...]],
    ) -> ResponsePlan:
        units = self._semantic_units(semantic_context, "dominant_ideas", (CognitiveResolution.IDEA,))
        if not units:
            units = self._units_from_objects(objects, (CognitiveResolution.IDEA,))
        ideas = tuple(dict.fromkeys(unit.label for unit in self._rank_units(units)[:5]))
        supporting = self._supporting_from_units(units, objects)
        thesis = (
            "Dominant idea: " + ideas[0] + "."
            if ideas
            else "No dominant idea was found among the cognitive units."
        )
        return ResponsePlan(
            intent="dominant_idea",
            thesis=thesis,
            supporting_objects=supporting,
            relations_used=related_plan["relations_used"],
            uncertainty=0.25 if ideas else 0.85,
            answer_strategy="inspect_idea_resolution_units",
            missing_information=() if ideas else ("Cognitive units with idea resolution",),
            metadata={
                "question": question,
                "ideas": ideas,
                "transformations": ("question_to_intent", "cognitive_units_to_dominant_idea"),
            },
        )

    def _plan_causal_structure(
        self,
        question: str,
        objects: list[CognitiveObject],
        semantic_context: dict[str, object],
        related_plan: dict[str, tuple[str, ...]],
    ) -> ResponsePlan:
        propositions = self._semantic_units(semantic_context, "propositions", (CognitiveResolution.PROPOSITION,))
        if not propositions:
            propositions = self._units_from_objects(objects, (CognitiveResolution.PROPOSITION,))
        neighborhoods = self._semantic_neighborhoods(semantic_context, "causal_neighborhoods")
        labels = tuple(dict.fromkeys(unit.label for unit in self._rank_units(propositions)[:6]))
        supporting = self._supporting_from_units(propositions, objects)
        thesis = (
            "Causal structure: " + "; ".join(labels) + "."
            if labels
            else "No causal structure was found in the retrieved cognitive units."
        )
        return ResponsePlan(
            intent="causal_structure",
            thesis=thesis,
            supporting_objects=supporting,
            relations_used=tuple(sorted(set(related_plan["relations_used"] + ("causes",)))),
            uncertainty=0.2 if labels else 0.85,
            answer_strategy="inspect_propositions_and_causal_neighborhoods",
            missing_information=() if labels else ("Proposition units or causal neighborhoods",),
            metadata={
                "question": question,
                "propositions": labels,
                "causal_neighborhoods": tuple(neighborhood.unit_id for neighborhood in neighborhoods),
                "transformations": ("question_to_intent", "propositions_to_causal_structure"),
            },
        )

    def _plan_semantic_tension(
        self,
        question: str,
        objects: list[CognitiveObject],
        semantic_context: dict[str, object],
        related_plan: dict[str, tuple[str, ...]],
    ) -> ResponsePlan:
        neighborhoods = self._semantic_neighborhoods(semantic_context, "semantic_tensions")
        contrast_objects = tuple(
            value.id
            for value in objects
            if self._has_interpretation(value, "contrast") or self._has_pattern(value, "contrast")
        )
        supporting = contrast_objects or tuple(value.id for value in objects if value.cognitive_units)
        meanings = tuple(dict.fromkeys(item.inferred_meaning for item in neighborhoods if item.inferred_meaning))
        thesis = (
            "Semantic tension: " + "; ".join(meanings[:3]) + "."
            if meanings
            else "No semantic tension was found in neighborhoods or contrast evidence."
        )
        return ResponsePlan(
            intent="semantic_tension",
            thesis=thesis,
            supporting_objects=supporting,
            relations_used=tuple(sorted(set(related_plan["relations_used"] + ("contrasts",)))),
            uncertainty=0.25 if meanings or contrast_objects else 0.85,
            answer_strategy="inspect_contrast_neighborhoods",
            missing_information=() if meanings or contrast_objects else ("Semantic tension neighborhoods",),
            metadata={
                "question": question,
                "semantic_tensions": tuple(item.unit_id for item in neighborhoods),
                "inferred_meanings": meanings,
                "transformations": ("question_to_intent", "semantic_neighborhoods_to_tension"),
            },
        )

    def _plan_plasticity_analysis(
        self,
        question: str,
        objects: list[CognitiveObject],
        semantic_context: dict[str, object],
        related_plan: dict[str, tuple[str, ...]],
    ) -> ResponsePlan:
        calibrations = self._semantic_calibrations(semantic_context)
        strengthened = tuple(
            unit_id
            for unit_id, calibration in calibrations
            if any(
                calibration.after_weights.get(key, 0.0) > calibration.before_weights.get(key, 0.0)
                for key in calibration.after_weights
            )
        )
        supporting = tuple(dict.fromkeys(value.id for value in objects if value.cognitive_units))
        thesis = (
            f"Plasticity observed in {len(strengthened)} recalibrated units."
            if strengthened
            else "No plasticity evidence was found in semantic calibrations."
        )
        return ResponsePlan(
            intent="plasticity_analysis",
            thesis=thesis,
            supporting_objects=supporting,
            relations_used=related_plan["relations_used"],
            uncertainty=0.25 if strengthened else 0.9,
            answer_strategy="inspect_semantic_calibration_weight_changes",
            missing_information=() if strengthened else ("Semantic calibration events with increased weights",),
            metadata={
                "question": question,
                "recalibrated_units": strengthened,
                "calibration_reasons": tuple(
                    dict.fromkeys(calibration.calibration_reason for _, calibration in calibrations)
                ),
                "transformations": ("question_to_intent", "semantic_calibrations_to_plasticity_analysis"),
            },
        )

    def _objects_for_concept(
        self,
        concept: str,
        concept_map: dict[str, tuple[str, ...]],
        objects: list[CognitiveObject],
    ) -> tuple[CognitiveObject, ...]:
        concept_lower = concept.lower()
        ids = set(concept_map.get(concept_lower, ()))
        if not ids:
            ids = {
                value.id
                for value in objects
                if concept_lower in (value.normalized_text or value.raw_text).lower()
            }
        return tuple(value for value in objects if value.id in ids)

    @staticmethod
    def _object_ids_mentioning(concept: str, objects: list[CognitiveObject]) -> tuple[str, ...]:
        concept_pattern = re.compile(rf"\b{re.escape(concept.lower())}\b")
        return tuple(
            value.id
            for value in objects
            if concept_pattern.search((value.normalized_text or value.raw_text).lower())
        )

    def _definition_thesis(self, concept: str, objects: tuple[CognitiveObject, ...]) -> str:
        for value in objects:
            for pattern in value.patterns:
                if pattern.type == "definition":
                    predicate = pattern.metadata.get("predicate")
                    if isinstance(predicate, str):
                        return f"{concept} is {predicate}."
                    if pattern.value:
                        return pattern.value
        return f"{concept} is described by the retrieved objects."

    @staticmethod
    def _relations_between(object_ids: tuple[str, ...], objects: list[CognitiveObject]) -> tuple[str, ...]:
        id_set = set(object_ids)
        relations = {
            association.relation_type
            for value in objects
            for association in value.associations
            if association.source_id in id_set or association.target_id in id_set
        }
        return tuple(sorted(relations))

    @staticmethod
    def _units_from_objects(
        objects: list[CognitiveObject],
        resolutions: tuple[CognitiveResolution, ...],
    ) -> tuple[CognitiveUnit, ...]:
        return tuple(
            unit
            for value in objects
            for unit in value.cognitive_units
            if unit.resolution in resolutions
        )

    @classmethod
    def _semantic_units(
        cls,
        semantic_context: dict[str, object],
        key: str,
        resolutions: tuple[CognitiveResolution, ...],
    ) -> tuple[CognitiveUnit, ...]:
        value = semantic_context.get(key, ())
        if not isinstance(value, list | tuple):
            return ()
        return tuple(unit for unit in value if isinstance(unit, CognitiveUnit) and unit.resolution in resolutions)

    @staticmethod
    def _semantic_neighborhoods(
        semantic_context: dict[str, object],
        key: str,
    ) -> tuple[SemanticNeighborhood, ...]:
        value = semantic_context.get(key, ())
        if not isinstance(value, list | tuple):
            return ()
        return tuple(item for item in value if isinstance(item, SemanticNeighborhood))

    @staticmethod
    def _semantic_calibrations(
        semantic_context: dict[str, object],
    ) -> tuple[tuple[str, SemanticCalibration], ...]:
        value = semantic_context.get("calibrations", ())
        if not isinstance(value, list | tuple):
            return ()
        return tuple(
            item
            for item in value
            if (
                isinstance(item, tuple)
                and len(item) == 2
                and isinstance(item[0], str)
                and isinstance(item[1], SemanticCalibration)
            )
        )

    @staticmethod
    def _rank_units(units: tuple[CognitiveUnit, ...]) -> tuple[CognitiveUnit, ...]:
        return tuple(
            sorted(
                units,
                key=lambda unit: (-unit.semantic_weight, -unit.activation_weight, unit.label.lower()),
            )
        )

    @staticmethod
    def _supporting_from_units(
        units: tuple[CognitiveUnit, ...],
        objects: list[CognitiveObject],
    ) -> tuple[str, ...]:
        valid_ids = {value.id for value in objects}
        supporting = tuple(
            dict.fromkeys(unit.source_object_id for unit in units if unit.source_object_id in valid_ids)
        )
        if supporting:
            return supporting
        return tuple(value.id for value in objects if value.cognitive_units)

    @staticmethod
    def _has_interpretation(value: CognitiveObject, label: str) -> bool:
        return any(interpretation.label == label for interpretation in value.interpretations)

    @staticmethod
    def _has_pattern(value: CognitiveObject, pattern_type: str) -> bool:
        return any(pattern.type == pattern_type for pattern in value.patterns)

    @staticmethod
    def _object_evidence(value: CognitiveObject) -> tuple[str, ...]:
        evidence = []
        for interpretation in value.interpretations:
            evidence.extend(interpretation.evidence)
        for pattern in value.patterns:
            evidence.extend(pattern.evidence)
        return tuple(item for item in evidence if item)

    @staticmethod
    def _normalize(text: str) -> str:
        return " ".join(text.strip().lower().strip("¿¡").split())

    @classmethod
    def _clean_concept(cls, text: str) -> str:
        cleaned = " ".join(text.strip().strip("¿?¡!.").split())
        cleaned = re.sub(r"^(el|la|los|las|un|una|the)\s+", "", cleaned, flags=re.IGNORECASE)
        return cleaned
