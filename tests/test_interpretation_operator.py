from micro_cognitive_engine.core import Association, CognitiveObject, Pattern
from micro_cognitive_engine.operators import InterpretationOperator


def interpreted_label(value: CognitiveObject) -> str:
    result = InterpretationOperator().run([value])[0]
    return result.interpretations[-1].label


def test_interprets_definition_pattern() -> None:
    value = CognitiveObject(
        id="chunk-1",
        raw_text="Un motor cognitivo es un sistema de operadores.",
        patterns=(
            Pattern(
                type="definition",
                value="motor cognitivo -> sistema de operadores",
                evidence=("Un motor cognitivo es un sistema de operadores",),
                confidence=0.86,
            ),
        ),
    )

    result = InterpretationOperator().run([value])[0]
    interpretation = result.interpretations[-1]

    assert interpretation.label == "definition"
    assert interpretation.meaning == "The object states or supports a concept definition."
    assert interpretation.evidence == ("Un motor cognitivo es un sistema de operadores",)
    assert interpretation.activated_patterns == ("definition",)


def test_interprets_cause_effect_contrast_question_and_instruction() -> None:
    assert interpreted_label(
        CognitiveObject(raw_text="A produce B", patterns=(Pattern(type="causality", value="A -> B"),))
    ) == "cause_effect"
    assert interpreted_label(
        CognitiveObject(raw_text="A pero B", patterns=(Pattern(type="contrast", value="pero"),))
    ) == "contrast"
    assert interpreted_label(
        CognitiveObject(raw_text="What is this?", patterns=(Pattern(type="question", value="What is this?"),))
    ) == "question"
    assert interpreted_label(
        CognitiveObject(raw_text="Implementa tests", patterns=(Pattern(type="instruction", value="implementa"),))
    ) == "instruction"


def test_interprets_strong_statement_as_claim() -> None:
    value = CognitiveObject(
        raw_text="El sistema siempre requiere evidencia.",
        normalized_text="El sistema siempre requiere evidencia.",
        patterns=(Pattern(type="candidate_concept", value="sistema", evidence=("sistema",)),),
    )

    result = InterpretationOperator().run([value])[0]
    interpretation = result.interpretations[-1]

    assert interpretation.label == "claim"
    assert interpretation.meaning == "The object asserts a proposition."
    assert interpretation.evidence == ("El sistema siempre requiere evidencia.",)
    assert interpretation.activated_patterns == ("candidate_concept",)


def test_interprets_associated_object_as_evidence() -> None:
    value = CognitiveObject(
        id="chunk-1",
        raw_text="contexto adicional",
        associations=(
            Association(
                source_id="chunk-1",
                target_id="chunk-2",
                relation_type="related_to",
                weight=0.7,
                evidence=("contexto",),
            ),
        ),
    )

    result = InterpretationOperator().run([value])[0]
    interpretation = result.interpretations[-1]

    assert interpretation.label == "evidence"
    assert interpretation.evidence == ("contexto",)
    assert interpretation.metadata["activated_relations"] == ("related_to",)


def test_interprets_unknown_when_no_signal_exists() -> None:
    value = CognitiveObject(raw_text="   ")

    result = InterpretationOperator().run([value])[0]

    assert result.interpretations[-1].label == "unknown"
    assert result.interpretations[-1].confidence == 0.45


def test_single_object_api_is_preserved() -> None:
    value = CognitiveObject(raw_text="What?", patterns=(Pattern(type="question", value="What?"),))

    result = InterpretationOperator().run(value)

    assert result.interpretations[-1].label == "question"
