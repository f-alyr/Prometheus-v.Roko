from micro_cognitive_engine.core import CognitiveObject
from micro_cognitive_engine.operators import PatternRecognitionOperator


def pattern_types(text: str) -> set[str]:
    result = PatternRecognitionOperator().run(CognitiveObject.from_text(text))
    return {pattern.type for pattern in result.patterns}


def test_detects_definition_patterns() -> None:
    result = PatternRecognitionOperator().run(
        CognitiveObject.from_text("Un motor cognitivo se define como un sistema de operadores.")
    )

    definitions = [pattern for pattern in result.patterns if pattern.type == "definition"]

    assert len(definitions) == 1
    assert definitions[0].metadata["subject"] == "Un motor cognitivo"
    assert definitions[0].metadata["predicate"] == "un sistema de operadores"
    assert definitions[0].span is not None
    assert definitions[0].confidence >= 0.8


def test_detects_causality_patterns() -> None:
    result = PatternRecognitionOperator().run(
        CognitiveObject.from_text("La fricción produce calor.")
    )

    causalities = [pattern for pattern in result.patterns if pattern.type == "causality"]

    assert len(causalities) == 1
    assert causalities[0].metadata["cause"] == "La fricción"
    assert causalities[0].metadata["effect"] == "calor"
    assert causalities[0].evidence == ("La fricción produce calor",)


def test_detects_contrast_question_and_instruction() -> None:
    assert "contrast" in pattern_types("Aunque funciona, pero requiere pruebas.")
    assert "question" in pattern_types("¿Qué significa esto?")
    assert "instruction" in pattern_types("Implementa pruebas unitarias.")


def test_detects_bullet_enumeration() -> None:
    result = PatternRecognitionOperator().run(
        CognitiveObject.from_text("- alfa\n- beta\n- gamma")
    )

    enumerations = [pattern for pattern in result.patterns if pattern.type == "enumeration"]

    assert len(enumerations) == 1
    assert enumerations[0].value == "3 items"
    assert enumerations[0].evidence == ("alfa", "beta", "gamma")
    assert enumerations[0].metadata["style"] == "bullet"


def test_detects_inline_enumeration() -> None:
    result = PatternRecognitionOperator().run(
        CognitiveObject.from_text("El sistema detecta patrones, relaciones y señales.")
    )

    enumerations = [pattern for pattern in result.patterns if pattern.type == "enumeration"]

    assert len(enumerations) == 1
    assert enumerations[0].metadata["style"] == "inline"


def test_detects_candidate_concepts() -> None:
    result = PatternRecognitionOperator().run(
        CognitiveObject.from_text("CognitiveObject preserva metadata estructurada.")
    )

    concepts = [pattern.value for pattern in result.patterns if pattern.type == "candidate_concept"]

    assert "CognitiveObject" in concepts
    assert "metadata" in concepts
