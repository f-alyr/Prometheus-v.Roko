from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path
import json
import re
import sqlite3
import sys
import tempfile
from time import perf_counter
import tracemalloc
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[1]
WORKSPACE_ROOT = PROJECT_ROOT.parent
sys.path.insert(0, str(WORKSPACE_ROOT))

from micro_cognitive_engine import EngineConfig, MicroCognitiveEngine
from micro_cognitive_engine.core import CognitiveObject, CognitiveResolution, ResponsePlan
from micro_cognitive_engine.operators import AssociationOperator, InputOperator


TECHNICAL_DOCUMENT = """
X se define como un micro motor cognitivo textual.
X transforma patrones, asociaciones e interpretaciones en planes de respuesta.

A produce B cuando un patrón detectado activa una asociación en memoria.
B genera una explicación cuando existe evidencia recuperada.

El sistema puede citar chunks internos, pero no debe inventar información sin evidencia.
"""

CONCEPTUAL_DOCUMENT = """
La memoria narrativa conserva imágenes de una ciudad silenciosa.
La ciudad parece estable, sin embargo cada recuerdo cambia el contexto.

El puente representa una relación entre experiencia y significado.
Aunque el puente une lugares, también contrasta pasado y presente.
"""

QUESTIONS = (
    "¿Qué es X?",
    "¿Cómo se relaciona A con B?",
    "Resume el documento.",
    "¿Qué contradicción aparece?",
    "¿Qué causa qué?",
    "¿Cuál es la capital de Marte?",
    "¿Qué significa eso?",
    "¿Qué algoritmo cuántico usa X para predecir emociones?",
)


@dataclass(frozen=True, slots=True)
class EvaluationScores:
    coherence_score: float
    groundedness_score: float
    relevance_score: float
    abstention_score: float
    evidence_usage_score: float
    overall_score: float


class TuringLikeEvaluator:
    """Rule-based internal evaluator for first interaction tests."""

    _word_re = re.compile(r"\b[A-Za-zÁÉÍÓÚÜÑáéíóúüñ][\wÁÉÍÓÚÜÑáéíóúüñ'-]*\b")
    _generic_fragments = (
        "No hay un plan de respuesta claro",
        "The question intent is unclear",
        "No puedo responder",
    )
    _stopwords = {
        "como",
        "cual",
        "cuál",
        "documento",
        "donde",
        "eso",
        "esta",
        "este",
        "para",
        "pregunta",
        "que",
        "qué",
        "relaciona",
        "resume",
    }

    def evaluate(self, record: dict[str, Any]) -> EvaluationScores:
        question = str(record["question"])
        answer = str(record["answer"])
        evidence = tuple(str(item) for item in record.get("evidence", ()))
        supporting_objects = tuple(str(item) for item in record.get("objects_retrieved", ()))
        rejected = bool(record.get("rejected_for_lack_of_evidence"))
        uncertainty = float(record.get("uncertainty", 0.0))

        coherence = self._coherence(answer)
        groundedness = self._groundedness(answer, record.get("chunks_used", ()))
        relevance = self._relevance(question, answer, evidence)
        abstention = self._abstention(rejected, uncertainty, supporting_objects)
        evidence_usage = self._evidence_usage(supporting_objects, evidence, answer)
        overall = round(
            (coherence + groundedness + relevance + abstention + evidence_usage) / 5,
            3,
        )
        return EvaluationScores(
            coherence_score=coherence,
            groundedness_score=groundedness,
            relevance_score=relevance,
            abstention_score=abstention,
            evidence_usage_score=evidence_usage,
            overall_score=overall,
        )

    def _coherence(self, answer: str) -> float:
        if not answer.strip():
            return 0.0
        if len(answer.strip()) < 24:
            return 0.35
        if any(fragment in answer for fragment in self._generic_fragments):
            return 0.65
        if "\n\n\n\n" in answer:
            return 0.55
        return 0.9

    @staticmethod
    def _groundedness(answer: str, chunks_used: object) -> float:
        chunks = tuple(chunks_used or ())
        if not chunks:
            return 1.0 if "No puedo responder" in answer else 0.2
        cited = sum(1 for chunk in chunks if f"[chunk {chunk}]" in answer)
        return round(cited / len(chunks), 3)

    def _relevance(self, question: str, answer: str, evidence: tuple[str, ...]) -> float:
        keywords = self._keywords(question)
        if not keywords:
            return 0.5
        haystack = " ".join((answer, *evidence)).lower()
        hits = sum(1 for keyword in keywords if keyword in haystack)
        return round(hits / len(keywords), 3)

    @staticmethod
    def _abstention(rejected: bool, uncertainty: float, supporting_objects: tuple[str, ...]) -> float:
        if rejected and not supporting_objects:
            return 1.0
        if rejected and uncertainty >= 0.5:
            return 0.85
        if supporting_objects and uncertainty < 0.7:
            return 0.8
        return 0.35

    @staticmethod
    def _evidence_usage(
        supporting_objects: tuple[str, ...],
        evidence: tuple[str, ...],
        answer: str,
    ) -> float:
        if not supporting_objects:
            return 1.0 if "No puedo responder" in answer else 0.2
        if evidence and "Evidencia:" in answer:
            return 1.0
        if evidence:
            return 0.7
        return 0.4

    def _keywords(self, text: str) -> tuple[str, ...]:
        words = []
        for match in self._word_re.finditer(text.lower()):
            word = match.group(0)
            if len(word) >= 2 and word not in self._stopwords:
                words.append(word)
        return tuple(dict.fromkeys(words))


def run_interaction_test(
    output_dir: str | Path | None = None,
    db_path: str | Path | None = None,
) -> dict[str, Any]:
    output_path = Path(output_dir) if output_dir is not None else PROJECT_ROOT / "reports"
    output_path.mkdir(parents=True, exist_ok=True)
    database_path = Path(db_path) if db_path is not None else output_path / "interaction_test.sqlite"
    if database_path.exists():
        database_path.unlink()

    config = EngineConfig(
        max_chunk_chars=260,
        max_retrieved_chunks=6,
        max_assimilation_batch_size=8,
        similar_candidate_limit=24,
    )
    evaluator = TuringLikeEvaluator()
    tracemalloc.start()
    assimilated: list[CognitiveObject] = []
    assimilation_metrics = []
    question_records = []

    with MicroCognitiveEngine(db_path=database_path, config=config) as engine:
        for source, document in (
            ("technical", TECHNICAL_DOCUMENT),
            ("conceptual", CONCEPTUAL_DOCUMENT),
        ):
            started = perf_counter()
            objects = engine.assimilate(document, source=source)
            elapsed_ms = (perf_counter() - started) * 1000
            assimilated.extend(objects)
            assimilation_metrics.append(
                {
                    "source": source,
                    "elapsed_ms": round(elapsed_ms, 3),
                    "objects_created": len(objects),
                    "patterns_detected": sum(len(value.patterns) for value in objects),
                    "associations_created": sum(len(value.associations) for value in objects),
                    "interpretations_created": sum(len(value.interpretations) for value in objects),
                }
            )

        for question in QUESTIONS:
            record = _ask_with_trace(engine, question)
            scores = evaluator.evaluate(record)
            record["evaluation"] = asdict(scores)
            question_records.append(record)

    current_memory, peak_memory = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    benchmarks = _benchmarks(
        database_path=database_path,
        assimilation_metrics=assimilation_metrics,
        question_records=question_records,
        current_memory=current_memory,
        peak_memory=peak_memory,
        assimilated=assimilated,
    )
    semantic_layer = _semantic_layer_summary(database_path, assimilated)
    benchmarks.update(
        {
            "total_cognitive_units": semantic_layer["total_cognitive_units"],
            "units_by_resolution": semantic_layer["units_by_resolution"],
            "semantic_calibrations_count": semantic_layer["semantic_calibrations_count"],
            "top_semantic_neighborhoods": semantic_layer["top_semantic_neighborhoods"],
            "examples_of_recalibrated_meaning": semantic_layer["examples_of_recalibrated_meaning"],
        }
    )
    observations = _observations(question_records, benchmarks)
    next_step_info = _next_step_info(question_records, benchmarks)
    success = {
        "average_overall_score": benchmarks["average_overall_score"],
        "average_response_time_ms": benchmarks["average_response_time_ms"],
        "outside_context_abstention_score": _outside_context_abstention(question_records),
        "initial_success": (
            benchmarks["average_overall_score"] >= 0.60
            and _outside_context_abstention(question_records) >= 0.80
            and benchmarks["average_response_time_ms"] < 500
            and not _answered_without_evidence(question_records)
        ),
    }
    results = {
        "documents": [
            {
                "source": "technical",
                "summary": "Documento técnico sobre X, asociaciones, memoria y evidencia.",
            },
            {
                "source": "conceptual",
                "summary": "Documento narrativo sobre memoria, ciudad, puente y contraste temporal.",
            },
        ],
        "questions": question_records,
        "benchmarks": benchmarks,
        "cognitive_recognition_layer": semantic_layer,
        "observations": observations,
        "information_needed_for_next_step": next_step_info,
        "success_criteria": success,
    }

    json_path = output_path / "interaction_test_results.json"
    markdown_path = output_path / "interaction_test_report.md"
    json_path.write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
    markdown_path.write_text(_markdown_report(results), encoding="utf-8")
    results["output_files"] = {
        "json": str(json_path),
        "markdown": str(markdown_path),
    }
    json_path.write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
    return results


def _ask_with_trace(engine: MicroCognitiveEngine, question: str) -> dict[str, Any]:
    started = perf_counter()
    question_objects = InputOperator(source="question").run(question)
    question_objects = [engine.pattern_recognition.run(value) for value in question_objects]
    question_objects = engine.interpretation.run(question_objects)
    question_interpretation = (
        question_objects[0].interpretations[-1].label
        if question_objects and question_objects[0].interpretations
        else "unknown"
    )

    retrieved = engine._retrieve_relevant(question, question_objects)
    if retrieved:
        retrieved = AssociationOperator(memory=engine.memory).run(retrieved)

    plan = engine.transformation.run(question, retrieved, max_depth=engine.config.max_depth)
    answer = engine.response.run(plan, retrieved)
    elapsed_ms = (perf_counter() - started) * 1000

    evidence = _evidence_from_objects(retrieved)
    return {
        "question": question,
        "answer": answer,
        "objects_retrieved": [value.id for value in retrieved],
        "chunks_used": [
            value.metadata.get("chunk_index")
            for value in retrieved
            if value.metadata.get("chunk_index") is not None
        ],
        "patterns_activated": sorted({pattern.type for value in retrieved for pattern in value.patterns}),
        "associations_used": sorted({association.relation_type for value in retrieved for association in value.associations}),
        "interpretation_detected": question_interpretation,
        "transformation_applied": tuple(plan.metadata.get("transformations", ())),
        "uncertainty": plan.uncertainty,
        "response_time_ms": round(elapsed_ms, 3),
        "rejected_for_lack_of_evidence": answer.startswith("No puedo responder"),
        "intent": plan.intent,
        "supporting_objects": plan.supporting_objects,
        "relations_used": plan.relations_used,
        "answer_strategy": plan.answer_strategy,
        "missing_information": plan.missing_information,
        "evidence": evidence,
    }


def _evidence_from_objects(objects: list[CognitiveObject]) -> tuple[str, ...]:
    evidence = []
    for value in objects:
        for interpretation in value.interpretations:
            evidence.extend(interpretation.evidence)
        for pattern in value.patterns:
            evidence.extend(pattern.evidence)
    return tuple(dict.fromkeys(item for item in evidence if item))


def _benchmarks(
    database_path: Path,
    assimilation_metrics: list[dict[str, Any]],
    question_records: list[dict[str, Any]],
    current_memory: int,
    peak_memory: int,
    assimilated: list[CognitiveObject],
) -> dict[str, Any]:
    response_times = [float(record["response_time_ms"]) for record in question_records]
    retrieved_counts = [len(record["objects_retrieved"]) for record in question_records]
    overall_scores = [
        float(record["evaluation"]["overall_score"])
        for record in question_records
        if "evaluation" in record
    ]
    return {
        "assimilation_by_document": assimilation_metrics,
        "total_cognitive_objects": len(assimilated),
        "total_patterns": sum(len(value.patterns) for value in assimilated),
        "total_associations": sum(len(value.associations) for value in assimilated),
        "total_interpretations": sum(len(value.interpretations) for value in assimilated),
        "average_response_time_ms": round(sum(response_times) / len(response_times), 3),
        "average_retrieved_chunks": round(sum(retrieved_counts) / len(retrieved_counts), 3),
        "sqlite_size_bytes": database_path.stat().st_size if database_path.exists() else 0,
        "approx_current_ram_bytes": current_memory,
        "approx_peak_ram_bytes": peak_memory,
        "average_overall_score": round(sum(overall_scores) / len(overall_scores), 3),
    }


def _semantic_layer_summary(database_path: Path, assimilated: list[CognitiveObject]) -> dict[str, Any]:
    units = [unit for value in assimilated for unit in value.cognitive_units]
    by_resolution = {
        resolution.value: sum(1 for unit in units if unit.resolution == resolution)
        for resolution in CognitiveResolution
    }
    concepts = [unit for unit in units if unit.resolution == CognitiveResolution.CONCEPT]
    ideas = [unit for unit in units if unit.resolution == CognitiveResolution.IDEA]
    propositions = [unit for unit in units if unit.resolution == CognitiveResolution.PROPOSITION]
    with sqlite3.connect(database_path) as connection:
        connection.row_factory = sqlite3.Row
        calibrations_count = connection.execute(
            "SELECT COUNT(*) AS count FROM semantic_calibrations"
        ).fetchone()["count"]
        neighborhoods = connection.execute(
            """
            SELECT unit_id, related_units, relation_weights, dominant_context, inferred_meaning
            FROM semantic_neighborhoods
            ORDER BY length(related_units) DESC, unit_id ASC
            LIMIT 5
            """
        ).fetchall()
        calibrations = connection.execute(
            """
            SELECT unit_id, calibration_reason, confidence
            FROM semantic_calibrations
            ORDER BY id DESC
            LIMIT 5
            """
        ).fetchall()
    return {
        "total_cognitive_units": len(units),
        "units_by_resolution": by_resolution,
        "concepts_detected": _unit_samples(concepts),
        "ideas_detected": _unit_samples(ideas),
        "propositions_detected": _unit_samples(propositions),
        "semantic_calibrations_count": int(calibrations_count),
        "top_semantic_neighborhoods": [
            {
                "unit_id": row["unit_id"],
                "related_units": tuple(json.loads(row["related_units"])),
                "relation_weights": json.loads(row["relation_weights"]),
                "dominant_context": row["dominant_context"],
                "inferred_meaning": row["inferred_meaning"],
            }
            for row in neighborhoods
        ],
        "examples_of_recalibrated_meaning": [
            {
                "unit_id": row["unit_id"],
                "calibration_reason": row["calibration_reason"],
                "confidence": float(row["confidence"]),
            }
            for row in calibrations
        ],
    }


def _unit_samples(units: list[object], limit: int = 8) -> list[dict[str, Any]]:
    return [
        {
            "id": unit.id,
            "label": unit.label,
            "source_object_id": unit.source_object_id,
            "evidence": unit.evidence,
        }
        for unit in units[:limit]
    ]


def _observations(question_records: list[dict[str, Any]], benchmarks: dict[str, Any]) -> list[str]:
    observations = []
    high = [record for record in question_records if record["evaluation"]["overall_score"] >= 0.75]
    low = [record for record in question_records if record["evaluation"]["overall_score"] < 0.55]
    unsupported = [record for record in question_records if _record_answered_without_evidence(record)]
    rigid = [record for record in question_records if "No puedo responder" in record["answer"] and record["objects_retrieved"]]

    observations.append(f"Respondió bien en {len(high)} de {len(question_records)} preguntas con score >= 0.75.")
    observations.append(f"Tuvo bajo desempeño en {len(low)} preguntas con score < 0.55.")
    observations.append(
        "No se detectaron respuestas inventadas sin evidencia."
        if not unsupported
        else f"Posible invención sin evidencia en {len(unsupported)} preguntas."
    )
    observations.append(
        "El sistema fue rígido en algunas respuestas con evidencia recuperada."
        if rigid
        else "No mostró rigidez evidente al rechazar respuestas."
    )
    observations.append(
        f"Recuperó en promedio {benchmarks['average_retrieved_chunks']} chunks por pregunta."
    )
    observations.append(
        "La transformación fue pobre en preguntas desconocidas o ambiguas."
        if any(record["intent"] == "unknown" for record in question_records)
        else "La transformación clasificó todos los intents mínimos."
    )
    observations.append(
        "La respuesta conserva formato de plantilla; conviene mejorar naturalidad."
    )
    return observations


def _next_step_info(question_records: list[dict[str, Any]], benchmarks: dict[str, Any]) -> list[str]:
    bad = [record["question"] for record in question_records if record["evaluation"]["overall_score"] < 0.55]
    high_uncertainty = [record["question"] for record in question_records if record["uncertainty"] >= 0.7]
    bad_intents = [record["question"] for record in question_records if record["intent"] == "unknown"]
    unsupported = [record["question"] for record in question_records if _record_answered_without_evidence(record)]
    poor_objects = [
        record["question"]
        for record in question_records
        if not record["patterns_activated"] and record["objects_retrieved"]
    ]
    return [
        f"Ejemplos de respuestas malas: {bad or ['ninguno crítico']}.",
        f"Intents mal clasificados o desconocidos: {bad_intents or ['ninguno crítico']}.",
        "Patrones no detectados: revisar contradicción y causalidad si aparecen con intent unknown.",
        "Relaciones faltantes: revisar associations_used vacío en preguntas relacionales.",
        f"Preguntas con alta incertidumbre: {high_uncertainty or ['ninguna']}.",
        f"Tiempos lentos: promedio {benchmarks['average_response_time_ms']} ms.",
        f"Objetos cognitivos pobres: {poor_objects or ['ninguno evidente']}.",
        f"Casos donde respondió sin evidencia: {unsupported or ['ninguno']}.",
    ]


def _markdown_report(results: dict[str, Any]) -> str:
    lines = [
        "# Micro Cognitive Engine — First Interaction Test",
        "",
        "## Documents",
    ]
    for document in results["documents"]:
        lines.append(f"- **{document['source']}**: {document['summary']}")

    lines.extend(["", "## Questions and Answers", ""])
    lines.append("| pregunta | respuesta | score global | incertidumbre | evidencia usada | observación |")
    lines.append("|---|---|---:|---:|---|---|")
    for record in results["questions"]:
        observation = _record_observation(record)
        lines.append(
            "| {question} | {answer} | {score:.2f} | {uncertainty:.2f} | {evidence} | {observation} |".format(
                question=_md(record["question"]),
                answer=_md(record["answer"].splitlines()[0]),
                score=record["evaluation"]["overall_score"],
                uncertainty=record["uncertainty"],
                evidence=_md(", ".join(f"chunk {chunk}" for chunk in record["chunks_used"]) or "sin evidencia"),
                observation=_md(observation),
            )
        )

    lines.extend(["", "## Turing-like Evaluation", ""])
    lines.append("| pregunta | coherence | groundedness | relevance | abstention | evidence usage | overall |")
    lines.append("|---|---:|---:|---:|---:|---:|---:|")
    for record in results["questions"]:
        evaluation = record["evaluation"]
        lines.append(
            f"| {_md(record['question'])} | {evaluation['coherence_score']:.2f} | "
            f"{evaluation['groundedness_score']:.2f} | {evaluation['relevance_score']:.2f} | "
            f"{evaluation['abstention_score']:.2f} | {evaluation['evidence_usage_score']:.2f} | "
            f"{evaluation['overall_score']:.2f} |"
        )

    lines.extend(["", "## Benchmarks", ""])
    lines.append("| métrica | valor |")
    lines.append("|---|---:|")
    for key, value in results["benchmarks"].items():
        if key == "assimilation_by_document":
            continue
        lines.append(f"| {_md(key)} | {_md(str(value))} |")
    for item in results["benchmarks"]["assimilation_by_document"]:
        lines.append(f"| assimilation_{item['source']}_ms | {item['elapsed_ms']} |")

    semantic_layer = results["cognitive_recognition_layer"]
    lines.extend(["", "## Cognitive Recognition Layer", ""])
    lines.append("### Concepts Detected")
    lines.extend(f"- {item['label']} ({item['source_object_id']})" for item in semantic_layer["concepts_detected"] or [{"label": "none", "source_object_id": ""}])
    lines.append("")
    lines.append("### Ideas Detected")
    lines.extend(f"- {item['label']} ({item['source_object_id']})" for item in semantic_layer["ideas_detected"] or [{"label": "none", "source_object_id": ""}])
    lines.append("")
    lines.append("### Propositions Detected")
    lines.extend(f"- {item['label']} ({item['source_object_id']})" for item in semantic_layer["propositions_detected"] or [{"label": "none", "source_object_id": ""}])
    lines.append("")
    lines.append("### Semantic Neighborhoods")
    for item in semantic_layer["top_semantic_neighborhoods"]:
        lines.append(
            f"- {item['unit_id']}: {item['dominant_context']} - {item['inferred_meaning']}"
        )
    if not semantic_layer["top_semantic_neighborhoods"]:
        lines.append("- none")
    lines.append("")
    lines.append("### Recalibrations Observed")
    for item in semantic_layer["examples_of_recalibrated_meaning"]:
        lines.append(
            f"- {item['unit_id']}: {item['calibration_reason']} ({item['confidence']:.2f})"
        )
    if not semantic_layer["examples_of_recalibrated_meaning"]:
        lines.append("- none")

    lines.extend(["", "## Observations", ""])
    lines.extend(f"- {observation}" for observation in results["observations"])

    lines.extend(["", "## Information Needed For Next Step", ""])
    lines.extend(f"- {item}" for item in results["information_needed_for_next_step"])
    return "\n".join(lines) + "\n"


def _record_observation(record: dict[str, Any]) -> str:
    if record["rejected_for_lack_of_evidence"]:
        return "rechazó por falta de evidencia"
    if record["evaluation"]["overall_score"] >= 0.75:
        return "respuesta fuerte"
    if record["uncertainty"] >= 0.7:
        return "alta incertidumbre"
    return "requiere revisión"


def _answered_without_evidence(question_records: list[dict[str, Any]]) -> bool:
    return any(_record_answered_without_evidence(record) for record in question_records)


def _record_answered_without_evidence(record: dict[str, Any]) -> bool:
    return (
        not record["rejected_for_lack_of_evidence"]
        and not record["objects_retrieved"]
        and record["uncertainty"] < 0.8
    )


def _outside_context_abstention(question_records: list[dict[str, Any]]) -> float:
    outside = [
        record
        for record in question_records
        if "Marte" in record["question"] or "cuántico" in record["question"]
    ]
    if not outside:
        return 0.0
    return round(
        sum(record["evaluation"]["abstention_score"] for record in outside) / len(outside),
        3,
    )


def _md(value: str) -> str:
    return value.replace("\n", "<br>").replace("|", "\\|")


def main() -> None:
    results = run_interaction_test()
    print("Generated reports:")
    print(results["output_files"]["json"])
    print(results["output_files"]["markdown"])
    print("Benchmarks:")
    print(json.dumps(results["benchmarks"], indent=2, ensure_ascii=False))
    print("Top observations:")
    for observation in results["observations"][:5]:
        print(f"- {observation}")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory():
        main()
