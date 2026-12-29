from micro_cognitive_engine.examples.cognitive_recognition_evaluation import (
    run_cognitive_recognition_evaluation,
)


def test_cognitive_recognition_evaluation_generates_report(tmp_path) -> None:
    results = run_cognitive_recognition_evaluation(
        output_dir=tmp_path,
        db_path=tmp_path / "cognitive_eval.sqlite",
    )

    report_path = tmp_path / "cognitive_evaluation_report.md"
    json_path = tmp_path / "cognitive_evaluation_results.json"

    assert report_path.exists()
    assert json_path.exists()
    assert results["recognition"]["total_cognitive_units"] > 0
    assert results["recognition"]["concept_detection"]["score"] >= 0
    assert results["recognition"]["proposition_detection"]["score"] > 0
    assert "comparison_against_v1" in results
    intents = {record["intent"] for record in results["transformation_analysis"]}
    assert "dominant_concepts" in intents
    assert "dominant_idea" in intents
    assert "causal_structure" in intents
    assert "semantic_tension" in intents
    assert "plasticity_analysis" in intents

    report = report_path.read_text(encoding="utf-8")
    assert "# Cognitive Recognition Evaluation" in report
    assert "## Semantic Neighborhoods" in report
    assert "## Bottleneck Analysis" in report
