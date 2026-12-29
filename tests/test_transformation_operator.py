from micro_cognitive_engine.core import (
    Association,
    CognitiveObject,
    CognitiveResolution,
    CognitiveUnit,
    Interpretation,
    Pattern,
    SemanticCalibration,
    SemanticNeighborhood,
)
from micro_cognitive_engine.operators import TransformationOperator


def test_transforms_what_is_x_question_to_definition_plan() -> None:
    objects = [
        CognitiveObject(
            id="chunk-x",
            raw_text="X se define como una unidad mínima de conocimiento.",
            normalized_text="x se define como una unidad mínima de conocimiento.",
            patterns=(
                Pattern(
                    type="definition",
                    value="X -> una unidad mínima de conocimiento",
                    evidence=("X se define como una unidad mínima de conocimiento",),
                    metadata={"subject": "X", "predicate": "una unidad mínima de conocimiento"},
                ),
            ),
            interpretations=(
                Interpretation(
                    label="definition",
                    meaning="The object states or supports a concept definition.",
                    evidence=("X se define como una unidad mínima de conocimiento",),
                    activated_patterns=("definition",),
                ),
            ),
        )
    ]

    plan = TransformationOperator().run("¿Qué es X?", objects, max_depth=2)

    assert plan.intent == "define_concept"
    assert plan.thesis == "x is una unidad mínima de conocimiento."
    assert plan.supporting_objects == ("chunk-x",)
    assert plan.uncertainty < 0.2
    assert plan.missing_information == ()
    assert "document_to_concept_map" in plan.metadata["transformations"]


def test_transforms_relationship_question_to_answer_plan() -> None:
    objects = [
        CognitiveObject(
            id="chunk-a",
            raw_text="A produce B.",
            normalized_text="a produce b.",
            patterns=(
                Pattern(type="candidate_concept", value="A", evidence=("A",)),
                Pattern(type="candidate_concept", value="B", evidence=("B",)),
                Pattern(type="causality", value="A -> B", evidence=("A produce B",)),
            ),
            associations=(
                Association(
                    source_id="chunk-a",
                    target_id="chunk-b",
                    relation_type="causes",
                    weight=0.86,
                    evidence=("A produce B",),
                ),
            ),
            interpretations=(
                Interpretation(
                    label="cause_effect",
                    meaning="The object describes a cause and effect relation.",
                    evidence=("A produce B",),
                    activated_patterns=("causality",),
                ),
            ),
        ),
        CognitiveObject(
            id="chunk-b",
            raw_text="B contrasta con A en algunos escenarios.",
            normalized_text="b contrasta con a en algunos escenarios.",
            patterns=(
                Pattern(type="candidate_concept", value="A", evidence=("A",)),
                Pattern(type="candidate_concept", value="B", evidence=("B",)),
                Pattern(type="contrast", value="contrasta", evidence=("contrasta",)),
            ),
            interpretations=(
                Interpretation(
                    label="contrast",
                    meaning="The object contrasts two ideas or conditions.",
                    evidence=("contrasta",),
                    activated_patterns=("contrast",),
                ),
            ),
        ),
    ]

    plan = TransformationOperator().run("¿Cómo se relaciona A con B?", objects, max_depth=3)

    assert plan.intent == "relate_concepts"
    assert plan.supporting_objects == ("chunk-a", "chunk-b")
    assert "causes" in plan.relations_used
    assert plan.answer_strategy == "compare_shared_objects_and_explain_relations"
    assert plan.metadata["cause_effect"]["supporting_objects"] == ("chunk-a",)
    assert plan.metadata["contrast"]["supporting_objects"] == ("chunk-b",)


def test_transforms_summary_question_to_document_plan() -> None:
    objects = [
        CognitiveObject(
            id="chunk-1",
            raw_text="La memoria es persistencia.",
            normalized_text="la memoria es persistencia.",
            patterns=(Pattern(type="candidate_concept", value="memoria", evidence=("memoria",)),),
            interpretations=(
                Interpretation(
                    label="definition",
                    meaning="The object states or supports a concept definition.",
                    evidence=("La memoria es persistencia",),
                    activated_patterns=("definition",),
                ),
            ),
        ),
        CognitiveObject(
            id="chunk-2",
            raw_text="El contexto genera asociaciones.",
            normalized_text="el contexto genera asociaciones.",
            patterns=(Pattern(type="candidate_concept", value="contexto", evidence=("contexto",)),),
            interpretations=(
                Interpretation(
                    label="cause_effect",
                    meaning="The object describes a cause and effect relation.",
                    evidence=("El contexto genera asociaciones",),
                    activated_patterns=("causality",),
                ),
            ),
        ),
    ]

    plan = TransformationOperator().run("Resume el documento", objects, max_depth=3)

    assert plan.intent == "summarize_document"
    assert plan.supporting_objects == ("chunk-1", "chunk-2")
    assert plan.uncertainty == 0.2
    assert plan.metadata["concepts"] == ("contexto", "memoria")
    assert plan.metadata["interpretation_labels"] == ("cause_effect", "definition")


def test_transformation_operator_respects_max_depth() -> None:
    plan = TransformationOperator().run("¿Qué es X?", [], max_depth=0)

    assert plan.intent == "unknown"
    assert plan.answer_strategy == "stop_at_depth_limit"
    assert plan.uncertainty == 1.0
