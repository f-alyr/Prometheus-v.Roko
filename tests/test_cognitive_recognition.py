from micro_cognitive_engine.core import CognitiveResolution, CognitiveUnit
from micro_cognitive_engine.memory import SQLiteMemoryStore
from micro_cognitive_engine.operators import CognitiveRecognitionOperator, PatternRecognitionOperator
from micro_cognitive_engine.core import CognitiveObject


def recognize(text: str) -> CognitiveObject:
    value = PatternRecognitionOperator().run(CognitiveObject(raw_text=text, normalized_text=text))
    return CognitiveRecognitionOperator().run(value)


def test_definition_creates_concept_unit() -> None:
    value = recognize("X se define como memoria estable.")

    concepts = [unit for unit in value.cognitive_units if unit.resolution == CognitiveResolution.CONCEPT]

    assert concepts
    assert concepts[0].label == "X"
    assert "memoria estable" in concepts[0].metadata["predicate"]


def test_causality_creates_proposition_unit() -> None:
    value = recognize("A produce B.")

    propositions = [unit for unit in value.cognitive_units if unit.resolution == CognitiveResolution.PROPOSITION]

    assert propositions
    assert propositions[0].metadata["subject"] == "A"
    assert propositions[0].metadata["object"] == "B"


def test_connected_concepts_create_idea_unit() -> None:
    value = recognize("Memoria produce contexto y asociaciones.")

    ideas = [unit for unit in value.cognitive_units if unit.resolution == CognitiveResolution.IDEA]

    assert ideas
    assert "Memoria" in ideas[0].label
    assert ideas[0].associations


def test_repeated_context_increases_associative_weight() -> None:
    unit_a = CognitiveUnit(
        id="unit-a",
        label="memoria",
        resolution=CognitiveResolution.CONCEPT,
        source_object_id="chunk-1",
    )
    unit_b = CognitiveUnit(
        id="unit-b",
        label="contexto",
        resolution=CognitiveResolution.CONCEPT,
        source_object_id="chunk-1",
    )

    with SQLiteMemoryStore(":memory:") as memory:
        memory.save_units([unit_a, unit_b])
        first = memory.recalibrate_unit("unit-a", [unit_a, unit_b])
        second = memory.recalibrate_unit("unit-a", [unit_a, unit_b])

    assert first.after_weights["unit-b"] > first.before_weights.get("unit-b", 0.0)
    assert second.after_weights["unit-b"] > first.after_weights["unit-b"]


def test_contrast_registers_semantic_tension() -> None:
    unit_a = CognitiveUnit(
        id="unit-a",
        label="pasado",
        resolution=CognitiveResolution.CONCEPT,
        source_object_id="chunk-1",
    )
    unit_b = CognitiveUnit(
        id="unit-b",
        label="presente",
        resolution=CognitiveResolution.CONCEPT,
        source_object_id="chunk-1",
        evidence=("aunque contrasta con pasado",),
        metadata={"pattern_type": "contrast"},
    )

    with SQLiteMemoryStore(":memory:") as memory:
        memory.save_units([unit_a, unit_b])
        calibration = memory.recalibrate_unit("unit-a", [unit_a, unit_b])
        neighborhood = memory.get_neighborhood("unit-a")

    assert calibration.calibration_reason == "semantic_tension"
    assert neighborhood is not None
    assert neighborhood.dominant_context == "semantic_tension"


def test_search_unit_recovers_associated_evidence() -> None:
    value = recognize("X se define como memoria estable.")

    with SQLiteMemoryStore(":memory:") as memory:
        memory.save_objects([value])
        units = memory.search_units("X")

    assert units
    assert units[0].source_object_id == value.id
    assert units[0].evidence

