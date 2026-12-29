from __future__ import annotations

from collections import Counter
from dataclasses import asdict
from pathlib import Path
import json
import sqlite3
import sys
from time import perf_counter
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[1]
WORKSPACE_ROOT = PROJECT_ROOT.parent
sys.path.insert(0, str(WORKSPACE_ROOT))

from micro_cognitive_engine import EngineConfig, MicroCognitiveEngine
from micro_cognitive_engine.core import CognitiveObject, CognitiveResolution, CognitiveUnit
from micro_cognitive_engine.examples.interaction_test import TuringLikeEvaluator
from micro_cognitive_engine.operators import AssociationOperator, InputOperator


TECHNICAL_DOCUMENT = """
X es un motor cognitivo textual.
X transforma patrones en unidades cognitivas.

A produce B cuando una señal activa una asociación.
B genera evidencia cuando la memoria conserva el contexto.

La evidencia refuerza la asociación entre memoria, contexto y respuesta.
"""

PHILOSOPHICAL_DOCUMENT = """
La memoria es una forma de presencia diferida.
El conocimiento parece estable, sin embargo cambia cuando aparece un nuevo contexto.

El puente conecta experiencia y significado.
La mediación permite que una idea una dos conceptos sin reducirlos.

Aunque el recuerdo conserva una imagen, también la transforma.
"""

NARRATIVE_DOCUMENT = """
En la ciudad silenciosa, X aparece como una brújula para ordenar recuerdos.
La plaza guarda memoria de conversaciones antiguas.

El puente une la casa y el río como si conectara experiencia y significado.
Cuando la lluvia borra las huellas, la memoria genera nuevas asociaciones.
"""

QUESTIONS = (
    "¿Qué es X?",
    "¿Cómo se relaciona A con B?",
    "¿Qué contradicción aparece?",
    "¿Qué causa qué?",
    "Resume el documento.",
    "¿Qué idea principal emerge?",
    "¿Qué conceptos dominan?",
    "¿Qué cambió después del segundo documento?",
)


EXPECTED_CONCEPTS = {"x", "memoria", "conocimiento"}
EXPECTED_PROPOSITIONS = (("A", "B"), ("B", "evidencia"))
EXPECTED_IDEA_TERMS = ("puente", "experiencia", "significado", "mediación")
EXPECTED_NEIGHBORHOOD = {"memoria", "asociación", "evidencia", "contexto"}


def run_cognitive_recognition_evaluation(
    output_dir: str | Path | None = None,
    db_path: str | Path | None = None,
) -> dict[str, Any]:
    output_path = Path(output_dir) if output_dir is not None else PROJECT_ROOT / "reports"
    output_path.mkdir(parents=True, exist_ok=True)
    database_path = Path(db_path) if db_path is not None else output_path / "cognitive_evaluation.sqlite"
    if database_path.exists():
        database_path.unlink()

    config = EngineConfig(
        max_chunk_chars=260,
        max_retrieved_chunks=8,
        max_assimilation_batch_size=6,
        similar_candidate_limit=32,
    )
    evaluator = TuringLikeEvaluator()
    stages = []
    all_objects: list[CognitiveObject] = []
    with MicroCognitiveEngine(db_path=database_path, config=config) as engine:
        for source, document in (
            ("technical", TECHNICAL_DOCUMENT),
            ("philosophical", PHILOSOPHICAL_DOCUMENT),
            ("narrative", NARRATIVE_DOCUMENT),
        ):
            started = perf_counter()
            objects = engine.assimilate(document, source=source)
            elapsed_ms = (perf_counter() - started) * 1000
            all_objects.extend(objects)
            stages.append(
                {
                    "source": source,
                    "elapsed_ms": round(elapsed_ms, 3),
                    "objects": len(objects),
                    "units": sum(len(value.cognitive_units) for value in objects),
                    "calibrations_after_stage": _count_rows(database_path, "semantic_calibrations"),
                }
            )

        recognition = _recognition_scores(database_path, all_objects)
        transformation_records = [_ask_with_cognitive_trace(engine, question, evaluator) for question in QUESTIONS]

    v1 = _load_v1(output_path)
    v2 = _v2_summary(transformation_records, recognition)
    comparison = _comparison(v1, v2)
    results = {
        "architecture_summary": {
            "pipeline": (
                "InputOperator",
                "PatternRecognitionOperator",
                "CognitiveRecognitionOperator",
                "AssociationOperator",
                "InterpretationOperator",
                "TransformationOperator",
                "ResponseOperator",
            ),
            "documents": ("technical", "philosophical", "narrative"),
        },
        "assimilation": stages,
        "recognition": recognition,
        "transformation_analysis": transformation_records,
        "comparison_against_v1": comparison,
        "answers": _research_answers(recognition, transformation_records, comparison),
        "failure_cases": _failure_cases(recognition, transformation_records),
        "emergent_behaviors": _emergent_behaviors(recognition),
        "bottleneck_analysis": _bottleneck_analysis(recognition, transformation_records),
    }

    report_path = output_path / "cognitive_evaluation_report.md"
    json_path = output_path / "cognitive_evaluation_results.json"
    json_path.write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
    report_path.write_text(_markdown_report(results), encoding="utf-8")
    results["output_files"] = {"markdown": str(report_path), "json": str(json_path)}
    json_path.write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
    return results


def _recognition_scores(database_path: Path, objects: list[CognitiveObject]) -> dict[str, Any]:
    units = [unit for value in objects for unit in value.cognitive_units]
    concepts = [unit for unit in units if unit.resolution == CognitiveResolution.CONCEPT]
    terms = [unit for unit in units if unit.resolution == CognitiveResolution.TERM]
    ideas = [unit for unit in units if unit.resolution == CognitiveResolution.IDEA]
    propositions = [unit for unit in units if unit.resolution == CognitiveResolution.PROPOSITION]
    labels = {unit.label.lower() for unit in units}

    concept_hits = {concept for concept in EXPECTED_CONCEPTS if concept in labels}
    proposition_hits = [
        pair for pair in EXPECTED_PROPOSITIONS if _proposition_present(pair, propositions)
    ]
    idea_hits = [term for term in EXPECTED_IDEA_TERMS if any(term in label for label in labels)]
    neighborhood = _semantic_neighborhood_summary(database_path)
    neighborhood_hits = _neighborhood_hits(neighborhood, units)
    recalibration = _recalibration_summary(database_path)

    return {
        "total_cognitive_objects": len(objects),
        "total_cognitive_units": len(units),
        "units_by_resolution": dict(Counter(unit.resolution.value for unit in units)),
        "concept_detection": {
            "expected": sorted(EXPECTED_CONCEPTS),
            "detected": sorted(concept_hits),
            "score": round(len(concept_hits) / len(EXPECTED_CONCEPTS), 3),
            "samples": _unit_samples(concepts + terms, labels=EXPECTED_CONCEPTS),
        },
        "proposition_detection": {
            "expected": [f"{source}->{target}" for source, target in EXPECTED_PROPOSITIONS],
            "detected": [f"{source}->{target}" for source, target in proposition_hits],
            "score": round(len(proposition_hits) / len(EXPECTED_PROPOSITIONS), 3),
            "samples": _unit_samples(propositions),
        },
        "idea_formation": {
            "expected_terms": list(EXPECTED_IDEA_TERMS),
            "detected_terms": idea_hits,
            "score": round(len(idea_hits) / len(EXPECTED_IDEA_TERMS), 3),
            "samples": _unit_samples(ideas),
        },
        "semantic_neighborhoods": {
            "expected_cluster": sorted(EXPECTED_NEIGHBORHOOD),
            "hits": sorted(neighborhood_hits),
            "score": round(len(neighborhood_hits) / len(EXPECTED_NEIGHBORHOOD), 3),
            "top": neighborhood[:5],
        },
        "recalibration": recalibration,
        "structural_novelty": _structural_novelty(units),
        "duplication_risk": _duplication_risk(units),
    }


def _ask_with_cognitive_trace(
    engine: MicroCognitiveEngine,
    question: str,
    evaluator: TuringLikeEvaluator,
) -> dict[str, Any]:
    started = perf_counter()
    question_objects = InputOperator(source="question").run(question)
    question_objects = [engine.pattern_recognition.run(value) for value in question_objects]
    question_objects = engine.cognitive_recognition.run(question_objects)
    question_objects = engine.interpretation.run(question_objects)
    retrieved = engine._retrieve_relevant(question, question_objects)
    if retrieved:
        retrieved = AssociationOperator(memory=engine.memory).run(retrieved)
    plan = engine.transformation.run(
        question,
        retrieved,
        max_depth=engine.config.max_depth,
        semantic_context=engine._semantic_context_for_question(question),
    )
    response = engine.response.run(plan, retrieved)
    elapsed_ms = (perf_counter() - started) * 1000
    units = [unit for value in retrieved for unit in value.cognitive_units]
    concepts = [unit.label for unit in units if unit.resolution == CognitiveResolution.CONCEPT]
    ideas = [unit.label for unit in units if unit.resolution == CognitiveResolution.IDEA]
    propositions = [unit.label for unit in units if unit.resolution == CognitiveResolution.PROPOSITION]
    neighborhoods = [
        engine.memory.get_neighborhood(unit.id)
        for unit in units[:6]
        if engine.memory.get_neighborhood(unit.id) is not None
    ]
    record = {
        "question": question,
        "intent": plan.intent,
        "operator_selected": plan.answer_strategy,
        "evidence_used": _evidence_from_objects(retrieved),
        "concepts_used": tuple(dict.fromkeys(concepts)),
        "ideas_used": tuple(dict.fromkeys(ideas)),
        "propositions_used": tuple(dict.fromkeys(propositions)),
        "semantic_neighborhoods_used": tuple(item.unit_id for item in neighborhoods),
        "cognitive_query_supported": plan.intent
        in {
            "dominant_concepts",
            "dominant_idea",
            "causal_structure",
            "semantic_tension",
            "plasticity_analysis",
        },
        "response": response,
        "answer": response,
        "uncertainty": plan.uncertainty,
        "retrieved_chunks": len(retrieved),
        "response_time_ms": round(elapsed_ms, 3),
        "objects_retrieved": tuple(value.id for value in retrieved),
        "chunks_used": tuple(
            value.metadata.get("chunk_index")
            for value in retrieved
            if value.metadata.get("chunk_index") is not None
        ),
        "rejected_for_lack_of_evidence": response.startswith("No puedo responder"),
        "evidence": _evidence_from_objects(retrieved),
    }
    record["evaluation"] = asdict(evaluator.evaluate(record))
    return record


def _semantic_neighborhood_summary(database_path: Path) -> list[dict[str, Any]]:
    with sqlite3.connect(database_path) as connection:
        connection.row_factory = sqlite3.Row
        rows = connection.execute(
            """
            SELECT unit_id, related_units, relation_weights, dominant_context, inferred_meaning
            FROM semantic_neighborhoods
            ORDER BY length(related_units) DESC, unit_id ASC
            """
        ).fetchall()
    return [
        {
            "unit_id": row["unit_id"],
            "related_units": tuple(json.loads(row["related_units"])),
            "relation_weights": json.loads(row["relation_weights"]),
            "dominant_context": row["dominant_context"],
            "inferred_meaning": row["inferred_meaning"],
        }
        for row in rows
    ]


def _recalibration_summary(database_path: Path) -> dict[str, Any]:
    with sqlite3.connect(database_path) as connection:
        connection.row_factory = sqlite3.Row
        rows = connection.execute(
            """
            SELECT unit_id, before_weights, after_weights, activated_context,
                   calibration_reason, confidence
            FROM semantic_calibrations
            ORDER BY id ASC
            """
        ).fetchall()
    strengthened = 0
    reasons = Counter()
    examples = []
    for row in rows:
        before = json.loads(row["before_weights"])
        after = json.loads(row["after_weights"])
        if any(after.get(key, 0.0) > before.get(key, 0.0) for key in after):
            strengthened += 1
        reasons[row["calibration_reason"]] += 1
        if len(examples) < 6:
            examples.append(
                {
                    "unit_id": row["unit_id"],
                    "calibration_reason": row["calibration_reason"],
                    "activated_context_count": len(json.loads(row["activated_context"])),
                    "confidence": float(row["confidence"]),
                }
            )
    total = len(rows)
    return {
        "events": total,
        "strengthened_events": strengthened,
        "score": round(strengthened / total, 3) if total else 0.0,
        "reasons": dict(reasons),
        "examples": examples,
    }


def _comparison(v1: dict[str, Any], v2: dict[str, Any]) -> dict[str, Any]:
    v1_overall = float(v1.get("average_overall_score", 0.0))
    v2_overall = float(v2["average_overall_score"])
    improvement = ((v2_overall - v1_overall) / v1_overall * 100) if v1_overall else 0.0
    return {
        "v1": v1,
        "v2": v2,
        "improvement_percentage": round(improvement, 3),
        "interpretation": (
            "CognitiveRecognition improves measured structure."
            if improvement > 0
            else "CognitiveRecognition did not improve aggregate answer score; inspect structural metrics."
        ),
    }


def _v2_summary(records: list[dict[str, Any]], recognition: dict[str, Any]) -> dict[str, Any]:
    return {
        "average_overall_score": _average(record["evaluation"]["overall_score"] for record in records),
        "average_response_time": _average(record["response_time_ms"] for record in records),
        "retrieved_chunks": _average(record["retrieved_chunks"] for record in records),
        "cognitive_units_used": _average(
            len(record["concepts_used"]) + len(record["ideas_used"]) + len(record["propositions_used"])
            for record in records
        ),
        "semantic_neighborhoods_used": _average(len(record["semantic_neighborhoods_used"]) for record in records),
        "recognition_overall": _average(
            (
                recognition["concept_detection"]["score"],
                recognition["proposition_detection"]["score"],
                recognition["idea_formation"]["score"],
                recognition["semantic_neighborhoods"]["score"],
                recognition["recalibration"]["score"],
            )
        ),
    }


def _load_v1(output_path: Path) -> dict[str, Any]:
    path = output_path / "interaction_test_results.json"
    if not path.exists():
        return {
            "average_overall_score": 0.0,
            "average_response_time": 0.0,
            "retrieved_chunks": 0.0,
            "source": "missing_v1_report",
        }
    payload = json.loads(path.read_text(encoding="utf-8"))
    benchmarks = payload.get("benchmarks", {})
    return {
        "average_overall_score": float(benchmarks.get("average_overall_score", 0.0)),
        "average_response_time": float(benchmarks.get("average_response_time_ms", 0.0)),
        "retrieved_chunks": float(benchmarks.get("average_retrieved_chunks", 0.0)),
        "source": str(path),
    }


def _research_answers(
    recognition: dict[str, Any],
    records: list[dict[str, Any]],
    comparison: dict[str, Any],
) -> dict[str, str]:
    recognition_average = comparison["v2"]["recognition_overall"]
    failures = _failure_cases(recognition, records)
    return {
        "does_cognitive_recognition_add_value": (
            "Yes, structurally: it creates units, propositions, ideas, neighborhoods, and calibration events."
            if recognition_average >= 0.55
            else "Only partially: structural objects exist, but recognition scores are weak."
        ),
        "current_bottleneck_operator": _bottleneck_analysis(recognition, records)["primary_bottleneck"],
        "does_plasticity_occur": (
            "Yes, semantic calibration events strengthened relation weights."
            if recognition["recalibration"]["score"] > 0
            else "No meaningful weight changes were observed."
        ),
        "are_there_emergent_associations": (
            "Yes, semantic neighborhoods connect units beyond the original surface patterns."
            if recognition["semantic_neighborhoods"]["top"]
            else "No semantic neighborhoods were observed."
        ),
        "did_answers_improve": comparison["interpretation"],
        "next_module_to_evolve": (
            "CognitiveRecognition term filtering and TransformationOperator intent mapping."
            if failures
            else "Semantic calibration scoring."
        ),
    }


def _failure_cases(recognition: dict[str, Any], records: list[dict[str, Any]]) -> list[str]:
    failures = []
    if recognition["concept_detection"]["score"] < 1.0:
        failures.append("Concept detection missed expected explicit concepts.")
    if recognition["idea_formation"]["score"] < 0.75:
        failures.append("Idea formation is too lexical and misses mediation/analogy.")
    if recognition["duplication_risk"] > 0.6:
        failures.append("Many cognitive units duplicate candidate concepts instead of adding structure.")
    failures.extend(
        f"Low-score transformation question: {record['question']}"
        for record in records
        if record["evaluation"]["overall_score"] < 0.55
    )
    return failures


def _emergent_behaviors(recognition: dict[str, Any]) -> list[str]:
    behaviors = []
    if recognition["semantic_neighborhoods"]["top"]:
        behaviors.append("Semantic neighborhoods formed around repeated causal and contrastive contexts.")
    if recognition["recalibration"]["reasons"]:
        behaviors.append(f"Calibration reasons observed: {recognition['recalibration']['reasons']}.")
    if recognition["structural_novelty"] > 0:
        behaviors.append("The layer generated idea/proposition units beyond surface terms.")
    return behaviors or ["No emergent structural behavior observed."]


def _bottleneck_analysis(recognition: dict[str, Any], records: list[dict[str, Any]]) -> dict[str, Any]:
    unknown_intents = [record["question"] for record in records if record["intent"] == "unknown"]
    term_count = recognition["units_by_resolution"].get("term", 0)
    structured = recognition["units_by_resolution"].get("idea", 0) + recognition["units_by_resolution"].get("proposition", 0)
    if unknown_intents:
        bottleneck = "TransformationOperator.question_to_intent"
    elif term_count > structured * 4:
        bottleneck = "CognitiveRecognitionOperator.term_filtering"
    else:
        bottleneck = "SemanticCalibration.weight_model"
    return {
        "primary_bottleneck": bottleneck,
        "unknown_intents": unknown_intents,
        "term_to_structured_ratio": round(term_count / max(structured, 1), 3),
    }


def _markdown_report(results: dict[str, Any]) -> str:
    recognition = results["recognition"]
    comparison = results["comparison_against_v1"]
    lines = [
        "# Cognitive Recognition Evaluation",
        "",
        "## Architecture Summary",
        "- Pipeline: " + " -> ".join(results["architecture_summary"]["pipeline"]),
        "- Goal: evaluate structural intelligence, not linguistic fluency.",
        "",
        "## Concept Detection",
        f"- Score: {recognition['concept_detection']['score']}",
        f"- Detected: {', '.join(recognition['concept_detection']['detected']) or 'none'}",
        "",
        "## Proposition Detection",
        f"- Score: {recognition['proposition_detection']['score']}",
        f"- Detected: {', '.join(recognition['proposition_detection']['detected']) or 'none'}",
        "",
        "## Idea Formation",
        f"- Score: {recognition['idea_formation']['score']}",
        f"- Detected terms: {', '.join(recognition['idea_formation']['detected_terms']) or 'none'}",
        "",
        "## Semantic Neighborhoods",
        f"- Score: {recognition['semantic_neighborhoods']['score']}",
    ]
    for item in recognition["semantic_neighborhoods"]["top"][:5]:
        lines.append(f"- {item['unit_id']}: {item['dominant_context']} - {item['inferred_meaning']}")
    lines.extend([
        "",
        "## Recalibration Events",
        f"- Events: {recognition['recalibration']['events']}",
        f"- Strengthened events: {recognition['recalibration']['strengthened_events']}",
        f"- Score: {recognition['recalibration']['score']}",
        f"- Reasons: {recognition['recalibration']['reasons']}",
        "",
        "## Transformation Analysis",
        "| question | intent | units used | neighborhoods | uncertainty | score |",
        "|---|---|---:|---:|---:|---:|",
    ])
    for record in results["transformation_analysis"]:
        unit_count = len(record["concepts_used"]) + len(record["ideas_used"]) + len(record["propositions_used"])
        lines.append(
            f"| {_md(record['question'])} | {record['intent']} | {unit_count} | "
            f"{len(record['semantic_neighborhoods_used'])} | {record['uncertainty']:.2f} | "
            f"{record['evaluation']['overall_score']:.2f} |"
        )
    lines.extend([
        "",
        "## Comparison Against Previous Version",
        f"- V1 average_overall_score: {comparison['v1']['average_overall_score']}",
        f"- V2 average_overall_score: {comparison['v2']['average_overall_score']}",
        f"- V1 average_response_time: {comparison['v1']['average_response_time']}",
        f"- V2 average_response_time: {comparison['v2']['average_response_time']}",
        f"- Improvement percentage: {comparison['improvement_percentage']}%",
        f"- Interpretation: {comparison['interpretation']}",
        "",
        "## Failure Cases",
    ])
    lines.extend(f"- {item}" for item in results["failure_cases"])
    lines.extend(["", "## Emergent Behaviors"])
    lines.extend(f"- {item}" for item in results["emergent_behaviors"])
    lines.extend(["", "## Bottleneck Analysis"])
    lines.append(f"- Primary bottleneck: {results['bottleneck_analysis']['primary_bottleneck']}")
    lines.append(f"- Unknown intents: {results['bottleneck_analysis']['unknown_intents']}")
    lines.append(f"- Term-to-structured ratio: {results['bottleneck_analysis']['term_to_structured_ratio']}")
    lines.extend(["", "## Explicit Answers"])
    for key, value in results["answers"].items():
        lines.append(f"- **{key}**: {value}")
    return "\n".join(lines) + "\n"


def _proposition_present(pair: tuple[str, str], propositions: list[CognitiveUnit]) -> bool:
    source, target = pair
    return any(source.lower() in unit.label.lower() and target.lower() in unit.label.lower() for unit in propositions)


def _neighborhood_hits(neighborhoods: list[dict[str, Any]], units: list[CognitiveUnit]) -> set[str]:
    id_to_label = {unit.id: unit.label.lower() for unit in units}
    hits = set()
    for item in neighborhoods:
        labels = {id_to_label.get(item["unit_id"], "")}
        labels.update(id_to_label.get(related, "") for related in item["related_units"])
        joined = " ".join(labels)
        hits.update(term for term in EXPECTED_NEIGHBORHOOD if term in joined)
    return hits


def _structural_novelty(units: list[CognitiveUnit]) -> float:
    structured = sum(1 for unit in units if unit.resolution in {CognitiveResolution.IDEA, CognitiveResolution.PROPOSITION})
    return round(structured / len(units), 3) if units else 0.0


def _duplication_risk(units: list[CognitiveUnit]) -> float:
    terms = sum(1 for unit in units if unit.resolution == CognitiveResolution.TERM)
    return round(terms / len(units), 3) if units else 0.0


def _unit_samples(units: list[CognitiveUnit], labels: set[str] | None = None, limit: int = 8) -> list[dict[str, Any]]:
    filtered = [
        unit for unit in units if labels is None or any(label in unit.label.lower() for label in labels)
    ]
    return [
        {
            "id": unit.id,
            "label": unit.label,
            "resolution": unit.resolution.value,
            "evidence": unit.evidence,
            "source_object_id": unit.source_object_id,
        }
        for unit in filtered[:limit]
    ]


def _evidence_from_objects(objects: list[CognitiveObject]) -> tuple[str, ...]:
    evidence = []
    for value in objects:
        for unit in value.cognitive_units:
            evidence.extend(unit.evidence)
        for interpretation in value.interpretations:
            evidence.extend(interpretation.evidence)
    return tuple(dict.fromkeys(item for item in evidence if item))


def _average(values: Any) -> float:
    items = list(values)
    return round(sum(float(item) for item in items) / len(items), 3) if items else 0.0


def _count_rows(database_path: Path, table: str) -> int:
    if not database_path.exists():
        return 0
    with sqlite3.connect(database_path) as connection:
        return int(connection.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0])


def _md(value: str) -> str:
    return value.replace("\n", "<br>").replace("|", "\\|")


def main() -> None:
    results = run_cognitive_recognition_evaluation()
    print("Generated cognitive recognition evaluation:")
    print(results["output_files"]["markdown"])
    print(results["output_files"]["json"])
    print("Recognition summary:")
    print(json.dumps(results["recognition"], indent=2, ensure_ascii=False))
    print("Comparison:")
    print(json.dumps(results["comparison_against_v1"], indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
