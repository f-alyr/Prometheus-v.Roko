from micro_cognitive_engine.core import (
    CognitiveObject,
    CognitiveResolution,
    CognitiveUnit,
    SemanticCalibration,
    SemanticNeighborhood,
)
from micro_cognitive_engine.operators import ResponseOperator, TransformationOperator


def test_transformation_detects_cognitive_query_intents() -> None:
    operator = TransformationOperator()

    assert operator.question_to_intent("Que conceptos dominan?")["intent"] == "dominant_concepts"
    assert operator.question_to_intent("Que idea principal emerge?")["intent"] == "dominant_idea"
    assert operator.question_to_intent("Que causa que?")["intent"] == "causal_structure"
    assert operator.question_to_intent("Que contradiccion aparece?")["intent"] == "semantic_tension"
    assert operator.question_to_intent("Que cambio despues del segundo documento?")["intent"] == "plasticity_analysis"


def test_transformation_plans_dominant_concepts_from_cognitive_units() -> None:
    obj = CognitiveObject(
        id="chunk-memory",
        raw_text="La memoria es persistencia.",
        normalized_text="la memoria es persistencia.",
        cognitive_units=(
            CognitiveUnit(
                id="unit-memory",
                label="memoria",
                resolution=CognitiveResolution.CONCEPT,
                source_object_id="chunk-memory",
                evidence=("La memoria es persistencia.",),
                activation_weight=0.8,
                semantic_weight=0.9,
            ),
        ),
    )

    plan = TransformationOperator().run("Que conceptos dominan?", [obj], max_depth=3)

    assert plan.intent == "dominant_concepts"
    assert "memoria" in plan.thesis
    assert plan.supporting_objects == ("chunk-memory",)
    assert plan.uncertainty < 0.3


def test_transformation_uses_semantic_context_for_tension_and_plasticity() -> None:
    obj = CognitiveObject(
        id="chunk-tension",
        raw_text="El conocimiento parece estable, sin embargo cambia.",
        normalized_text="el conocimiento parece estable, sin embargo cambia.",
        cognitive_units=(
            CognitiveUnit(
                id="unit-knowledge",
                label="conocimiento",
                resolution=CognitiveResolution.CONCEPT,
                source_object_id="chunk-tension",
                evidence=("El conocimiento parece estable, sin embargo cambia.",),
            ),
        ),
    )
    context = {
        "semantic_tensions": [
            SemanticNeighborhood(
                unit_id="unit-knowledge",
                related_units=("unit-context",),
                relation_weights={"unit-context": 0.4},
                dominant_context="semantic_tension",
                inferred_meaning="Meaning is shaped by tension with contexto.",
            )
        ],
        "calibrations": [
            (
                "unit-knowledge",
                SemanticCalibration(
                    before_weights={"unit-context": 0.2},
                    after_weights={"unit-context": 0.5},
                    activated_context=("unit-context",),
                    calibration_reason="semantic_tension",
                    confidence=0.75,
                ),
            )
        ],
    }

    tension = TransformationOperator().run(
        "Que contradiccion aparece?",
        [obj],
        max_depth=3,
        semantic_context=context,
    )
    plasticity = TransformationOperator().run(
        "Que cambio despues del segundo documento?",
        [obj],
        max_depth=3,
        semantic_context=context,
    )

    assert tension.intent == "semantic_tension"
    assert "contexto" in tension.thesis
    assert plasticity.intent == "plasticity_analysis"
    assert plasticity.metadata["recalibrated_units"] == ("unit-knowledge",)


def test_response_operator_renders_cognitive_query_with_evidence() -> None:
    obj = CognitiveObject(
        id="chunk-memory",
        raw_text="La memoria es persistencia.",
        normalized_text="la memoria es persistencia.",
        metadata={"chunk_index": 0},
        cognitive_units=(
            CognitiveUnit(
                id="unit-memory",
                label="memoria",
                resolution=CognitiveResolution.CONCEPT,
                source_object_id="chunk-memory",
                evidence=("La memoria es persistencia.",),
            ),
        ),
    )
    plan = TransformationOperator().run("Que conceptos dominan?", [obj], max_depth=3)

    text = ResponseOperator().run(plan, [obj])

    assert text.startswith("Consulta cognitiva (dominant_concepts):")
    assert "[chunk 0]" in text
    assert "la memoria es persistencia." in text
