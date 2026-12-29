from micro_cognitive_engine.core import CognitiveObject, Interpretation, ResponsePlan
from micro_cognitive_engine.operators import ResponseOperator


def object_with_evidence(
    object_id: str,
    chunk_index: int,
    text: str,
    label: str = "definition",
) -> CognitiveObject:
    return CognitiveObject(
        id=object_id,
        raw_text=text,
        normalized_text=text,
        interpretations=(
            Interpretation(
                label=label,
                meaning="meaning",
                evidence=(text,),
                activated_patterns=(label,),
            ),
        ),
        metadata={"chunk_index": chunk_index},
    )


def test_response_operator_uses_evidence_and_chunk_citations() -> None:
    plan = ResponsePlan(
        intent="define_concept",
        thesis="X is a minimal knowledge unit.",
        supporting_objects=("chunk-1",),
        uncertainty=0.15,
        answer_strategy="answer_with_definition_and_supporting_evidence",
    )
    objects = [object_with_evidence("chunk-1", 0, "X se define como una unidad mínima.")]

    text = ResponseOperator().run(plan, objects)

    assert "Respuesta conceptual: X is a minimal knowledge unit." in text
    assert "[chunk 0]" in text
    assert "X se define como una unidad mínima." in text
    assert "Incertidumbre estimada: 0.15." in text


def test_response_operator_does_not_answer_without_support() -> None:
    plan = ResponsePlan(
        intent="define_concept",
        thesis="X is something.",
        supporting_objects=("missing",),
        uncertainty=0.9,
        missing_information=("Definition evidence for X",),
    )

    text = ResponseOperator().run(plan, [])

    assert text.startswith("No puedo responder con la evidencia disponible.")
    assert "Definition evidence for X" in text
    assert "X is something" not in text


def test_response_operator_produces_clear_relational_answer() -> None:
    plan = ResponsePlan(
        intent="relate_concepts",
        thesis="A and B are connected through causes.",
        supporting_objects=("chunk-a", "chunk-b"),
        relations_used=("causes",),
        uncertainty=0.25,
        answer_strategy="compare_shared_objects_and_explain_relations",
    )
    objects = [
        object_with_evidence("chunk-a", 1, "A produce B.", label="cause_effect"),
        object_with_evidence("chunk-b", 2, "B depende de A.", label="evidence"),
    ]

    text = ResponseOperator().run(plan, objects)

    assert "Relación: A and B are connected through causes." in text
    assert "Relaciones usadas: causes." in text
    assert "[chunk 1]" in text
    assert "[chunk 2]" in text


def test_response_operator_produces_summary() -> None:
    plan = ResponsePlan(
        intent="summarize_document",
        thesis="The document centers on memoria and contexto.",
        supporting_objects=("chunk-1", "chunk-2"),
        uncertainty=0.2,
        answer_strategy="summarize_core_concepts",
    )
    objects = [
        object_with_evidence("chunk-1", 0, "La memoria es persistencia."),
        object_with_evidence("chunk-2", 1, "El contexto genera asociaciones."),
    ]

    text = ResponseOperator().run(plan, objects)

    assert text.startswith("Resumen: The document centers on memoria and contexto.")
    assert "Basado en: [chunk 0], [chunk 1]" in text
    assert "La memoria es persistencia." in text


def test_response_operator_produces_comparison_for_contrast_strategy() -> None:
    plan = ResponsePlan(
        intent="relate_concepts",
        thesis="A and B differ in scope.",
        supporting_objects=("chunk-1",),
        relations_used=("contrasts",),
        uncertainty=0.3,
        answer_strategy="compare_shared_objects_and_explain_relations",
    )
    objects = [object_with_evidence("chunk-1", 3, "A contrasta con B.", label="contrast")]

    text = ResponseOperator().run(plan, objects)

    assert text.startswith("Comparación: A and B differ in scope.")
    assert "Contrastes usados: contrasts." in text
    assert "[chunk 3]" in text


def test_response_operator_abstains_on_unknown_high_uncertainty_even_with_support() -> None:
    plan = ResponsePlan(
        intent="unknown",
        thesis="The question intent is unclear from the available rules.",
        supporting_objects=("chunk-1",),
        uncertainty=0.75,
        missing_information=("A clearer question intent is required.",),
    )
    objects = [object_with_evidence("chunk-1", 0, "X se define como unidad.")]

    text = ResponseOperator().run(plan, objects)

    assert text.startswith("No puedo responder con la evidencia disponible.")
    assert "A clearer question intent is required." in text
