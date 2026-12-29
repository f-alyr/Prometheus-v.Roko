from micro_cognitive_engine.core import CognitiveObject
from micro_cognitive_engine.operators import AssociationOperator, PatternRecognitionOperator


def enrich_patterns(values: list[CognitiveObject]) -> list[CognitiveObject]:
    pattern_recognition = PatternRecognitionOperator()
    return [pattern_recognition.run(value) for value in values]


def relation_types(values: list[CognitiveObject]) -> set[str]:
    return {
        association.relation_type
        for value in values
        for association in value.associations
    }


def test_association_operator_connects_five_chunks_with_repeated_concepts() -> None:
    chunks = enrich_patterns(
        [
            CognitiveObject(raw_text="La memoria es persistencia de conocimiento.", id="chunk-1"),
            CognitiveObject(raw_text="La memoria organiza conocimiento y contexto.", id="chunk-2"),
            CognitiveObject(raw_text="La fricción produce calor en el sistema.", id="chunk-3"),
            CognitiveObject(raw_text="El calor afecta el sistema aunque la fricción es baja.", id="chunk-4"),
            CognitiveObject(raw_text="El contexto genera asociaciones de memoria.", id="chunk-5"),
        ]
    )

    result = AssociationOperator(similarity_threshold=0.18).run(chunks)

    assert len(result) == 5
    assert {"similar_to", "defines", "causes", "contrasts", "mentions", "related_to"} <= relation_types(result)


def test_association_operator_adds_similarity_and_keyword_evidence() -> None:
    chunks = enrich_patterns(
        [
            CognitiveObject(raw_text="Memoria contexto conocimiento.", id="chunk-1"),
            CognitiveObject(raw_text="Memoria contexto señales.", id="chunk-2"),
        ]
    )

    result = AssociationOperator(similarity_threshold=0.2).run(chunks)
    first_associations = result[0].associations

    similar = next(item for item in first_associations if item.relation_type == "similar_to")
    mentions = next(
        item
        for item in first_associations
        if item.relation_type == "mentions" and item.target_id == "chunk-2"
    )

    assert similar.source_id == "chunk-1"
    assert similar.target_id == "chunk-2"
    assert similar.weight > 0
    assert "contexto" in similar.evidence
    assert "memoria" in mentions.evidence


def test_association_operator_creates_pattern_associations_for_single_object() -> None:
    value = PatternRecognitionOperator().run(
        CognitiveObject(raw_text="La memoria se define como persistencia.")
    )

    result = AssociationOperator().run(value)

    defines = [item for item in result.associations if item.relation_type == "defines"]
    mentions = [item for item in result.associations if item.relation_type == "mentions"]

    assert defines
    assert mentions
    assert all(item.source_id == result.id for item in defines)
    assert all(item.target_id == result.id for item in defines)
