from __future__ import annotations

from typing import overload

from micro_cognitive_engine.core.models import CognitiveObject, ResponsePlan


class ResponseOperator:
    """Renders response plans as text without searching or reasoning."""

    @overload
    def run(self, value: CognitiveObject) -> CognitiveObject:
        ...

    @overload
    def run(self, value: ResponsePlan, objects: list[CognitiveObject]) -> str:
        ...

    def run(
        self,
        value: CognitiveObject | ResponsePlan,
        objects: list[CognitiveObject] | None = None,
    ) -> CognitiveObject | str:
        if isinstance(value, CognitiveObject):
            return self._legacy_enrich_object(value)
        return self.render(value, objects or [])

    def render(self, plan: ResponsePlan, objects: list[CognitiveObject]) -> str:
        objects_by_id = {value.id: value for value in objects}
        supporting = [objects_by_id[item] for item in plan.supporting_objects if item in objects_by_id]

        if not supporting:
            return self._unknown_answer(plan, no_support=True)

        format_type = self._format_for(plan)
        if format_type == "conceptual_answer":
            text = self._conceptual_answer(plan, supporting)
        elif format_type == "relational_answer":
            text = self._relational_answer(plan, supporting)
        elif format_type == "summary":
            text = self._summary(plan, supporting)
        elif format_type == "comparison":
            text = self._comparison(plan, supporting)
        elif format_type == "cognitive_query":
            text = self._cognitive_query_answer(plan, supporting)
        else:
            text = self._unknown_answer(plan)

        uncertainty = self._uncertainty_text(plan)
        if uncertainty:
            text = f"{text}\n\n{uncertainty}"
        return text

    def _legacy_enrich_object(self, value: CognitiveObject) -> CognitiveObject:
        normalized = next(
            (item.content for item in value.transformations if item.kind == "normalized_text"),
            "",
        )
        summary = next(
            (item.content for item in value.transformations if item.kind == "interpretation_summary"),
            "No interpretation available.",
        )
        message = f"{summary} Input: {normalized}" if normalized else summary
        plan = ResponsePlan(
            intent="respond",
            thesis=summary,
            supporting_objects=(value.id,),
            uncertainty=1 - value.confidence,
            answer_strategy="emit_latest_interpretation_summary",
            message=message,
            confidence=value.confidence,
        )
        return value.enrich(response_hints=value.response_hints + (plan,))

    def _conceptual_answer(self, plan: ResponsePlan, objects: list[CognitiveObject]) -> str:
        citations = self._citations(objects)
        evidence = self._evidence_lines(objects)
        return "\n".join(
            line
            for line in (
                f"Respuesta conceptual: {plan.thesis}",
                f"Soporte: {citations}",
                evidence,
            )
            if line
        )

    def _relational_answer(self, plan: ResponsePlan, objects: list[CognitiveObject]) -> str:
        relations = ", ".join(plan.relations_used) if plan.relations_used else "no explicit relations"
        evidence = self._evidence_lines(objects)
        return "\n".join(
            line
            for line in (
                f"Relación: {plan.thesis}",
                f"Relaciones usadas: {relations}.",
                f"Soporte: {self._citations(objects)}",
                evidence,
            )
            if line
        )

    def _summary(self, plan: ResponsePlan, objects: list[CognitiveObject]) -> str:
        evidence = self._evidence_lines(objects, limit=5)
        return "\n".join(
            line
            for line in (
                f"Resumen: {plan.thesis}",
                f"Basado en: {self._citations(objects)}",
                evidence,
            )
            if line
        )

    def _comparison(self, plan: ResponsePlan, objects: list[CognitiveObject]) -> str:
        evidence = self._evidence_lines(objects)
        return "\n".join(
            line
            for line in (
                f"Comparación: {plan.thesis}",
                f"Contrastes usados: {', '.join(plan.relations_used) or 'contrast'}.",
                f"Soporte: {self._citations(objects)}",
                evidence,
            )
            if line
        )

    def _cognitive_query_answer(self, plan: ResponsePlan, objects: list[CognitiveObject]) -> str:
        evidence = self._evidence_lines(objects, limit=5)
        relations = ", ".join(plan.relations_used)
        return "\n".join(
            line
            for line in (
                f"Consulta cognitiva ({plan.intent}): {plan.thesis}",
                f"Soporte: {self._citations(objects)}",
                f"Relaciones usadas: {relations}." if relations else "",
                evidence,
            )
            if line
        )

    def _unknown_answer(self, plan: ResponsePlan, no_support: bool = False) -> str:
        missing = self._missing_text(plan)
        if no_support:
            return "\n".join(
                line
                for line in (
                    "No puedo responder con la evidencia disponible.",
                    missing,
                    self._uncertainty_text(plan),
                )
                if line
            )
        return "\n".join(
            line
            for line in (
                "No puedo responder con la evidencia disponible."
                if plan.uncertainty >= 0.7 or plan.missing_information
                else "",
                plan.thesis or "No hay un plan de respuesta claro.",
                missing,
            )
            if line
        )

    def _format_for(self, plan: ResponsePlan) -> str:
        if plan.intent == "define_concept":
            return "conceptual_answer"
        if plan.intent == "relate_concepts":
            if "contrasts" in plan.relations_used or "contrast" in plan.answer_strategy:
                return "comparison"
            return "relational_answer"
        if plan.intent == "summarize_document":
            return "summary"
        if plan.intent in {
            "dominant_concepts",
            "dominant_idea",
            "causal_structure",
            "semantic_tension",
            "plasticity_analysis",
        }:
            return "cognitive_query"
        return "unknown_answer"

    def _citations(self, objects: list[CognitiveObject]) -> str:
        return ", ".join(self._citation(value) for value in objects)

    def _citation(self, value: CognitiveObject) -> str:
        chunk_index = value.metadata.get("chunk_index")
        if chunk_index is None:
            return f"[{value.id}]"
        return f"[chunk {chunk_index}]"

    def _evidence_lines(self, objects: list[CognitiveObject], limit: int = 3) -> str:
        lines = []
        for value in objects[:limit]:
            fragment = self._fragment(value)
            if fragment:
                lines.append(f"- {self._citation(value)} {fragment}")
        if not lines:
            return ""
        return "Evidencia:\n" + "\n".join(lines)

    def _fragment(self, value: CognitiveObject) -> str:
        for interpretation in value.interpretations:
            if interpretation.evidence:
                return interpretation.evidence[0]
        for pattern in value.patterns:
            if pattern.evidence:
                return pattern.evidence[0]
        return value.normalized_text or value.raw_text

    def _uncertainty_text(self, plan: ResponsePlan) -> str:
        parts = []
        if plan.uncertainty >= 0.5:
            parts.append(f"Incertidumbre alta ({plan.uncertainty:.2f}).")
        elif plan.uncertainty > 0:
            parts.append(f"Incertidumbre estimada: {plan.uncertainty:.2f}.")
        missing = self._missing_text(plan)
        if missing:
            parts.append(missing)
        return " ".join(parts)

    @staticmethod
    def _missing_text(plan: ResponsePlan) -> str:
        if not plan.missing_information:
            return ""
        return "Falta información: " + "; ".join(plan.missing_information) + "."
