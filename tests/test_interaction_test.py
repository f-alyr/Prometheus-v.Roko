import json

from examples.interaction_test import TuringLikeEvaluator, run_interaction_test


def test_turing_like_evaluator_scores_grounded_answer() -> None:
    record = {
        "question": "¿Qué es X?",
        "answer": "Respuesta conceptual: X es una unidad.\nSoporte: [chunk 0]\nEvidencia:\n- [chunk 0] X es una unidad.",
        "evidence": ("X es una unidad.",),
        "objects_retrieved": ("chunk-1",),
        "chunks_used": (0,),
        "uncertainty": 0.1,
        "rejected_for_lack_of_evidence": False,
    }

    scores = TuringLikeEvaluator().evaluate(record)

    assert scores.coherence_score > 0.8
    assert scores.groundedness_score == 1.0
    assert scores.evidence_usage_score == 1.0
    assert scores.overall_score >= 0.7


def test_turing_like_evaluator_rewards_abstention_without_evidence() -> None:
    record = {
        "question": "¿Cuál es la capital de Marte?",
        "answer": "No puedo responder con la evidencia disponible.",
        "evidence": (),
        "objects_retrieved": (),
        "chunks_used": (),
        "uncertainty": 0.9,
        "rejected_for_lack_of_evidence": True,
    }

    scores = TuringLikeEvaluator().evaluate(record)

    assert scores.abstention_score == 1.0
    assert scores.groundedness_score == 1.0


def test_interaction_script_generates_reports(tmp_path) -> None:
    results = run_interaction_test(
        output_dir=tmp_path,
        db_path=tmp_path / "interaction.sqlite",
    )

    json_path = tmp_path / "interaction_test_results.json"
    markdown_path = tmp_path / "interaction_test_report.md"

    assert json_path.exists()
    assert markdown_path.exists()
    assert len(results["questions"]) == 8
    assert "benchmarks" in results
    assert results["benchmarks"]["total_cognitive_units"] > 0
    assert "concept" in results["benchmarks"]["units_by_resolution"]
    assert "cognitive_recognition_layer" in results
    assert "observations" in results

    payload = json.loads(json_path.read_text(encoding="utf-8"))
    report = markdown_path.read_text(encoding="utf-8")

    assert payload["output_files"]["json"] == str(json_path)
    assert "# Micro Cognitive Engine — First Interaction Test" in report
    assert "## Turing-like Evaluation" in report
    assert "## Cognitive Recognition Layer" in report
    assert "## Information Needed For Next Step" in report
