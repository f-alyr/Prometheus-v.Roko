import json

from micro_cognitive_engine.core import (
    Association,
    CognitiveObject,
    Interpretation,
    Pattern,
    ResponsePlan,
    Transformation,
)


def test_cognitive_object_serializes_to_dict() -> None:
    value = CognitiveObject(
        raw_text="Hello?",
        normalized_text="Hello?",
        patterns=(Pattern(type="question", value="Hello?", evidence=("Hello?",), span=(0, 6)),),
        associations=(
            Association(
                source_id="source-1",
                target_id="target-1",
                relation_type="mentions",
                weight=0.8,
                evidence=("Hello?",),
            ),
        ),
        interpretations=(
            Interpretation(
                label="question",
                meaning="The object requests information or clarification.",
                evidence=("Hello?",),
                activated_patterns=("question",),
            ),
        ),
        transformations=(Transformation(kind="normalized_text", content="Hello?"),),
        response_hints=(ResponsePlan(intent="respond", message="Ask a clarifying question."),),
        weight=0.9,
        confidence=0.8,
        metadata={"source": "unit-test"},
    )

    payload = value.to_dict()

    assert payload["raw_text"] == "Hello?"
    assert payload["patterns"][0]["type"] == "question"
    assert payload["patterns"][0]["span"] == (0, 6)
    assert payload["associations"][0]["relation_type"] == "mentions"
    assert payload["associations"][0]["evidence"] == ("Hello?",)
    assert payload["interpretations"][0]["label"] == "question"
    assert payload["interpretations"][0]["activated_patterns"] == ("question",)
    assert payload["transformations"][0]["kind"] == "normalized_text"
    assert payload["response_hints"][0]["intent"] == "respond"


def test_cognitive_object_serializes_to_json() -> None:
    value = CognitiveObject.from_text("Serialize me", metadata={"trace_id": "abc"})

    payload = json.loads(value.to_json())

    assert payload["raw_text"] == "Serialize me"
    assert payload["metadata"] == {"trace_id": "abc"}
    assert isinstance(payload["id"], str)
    assert isinstance(payload["created_at"], str)


def test_cognitive_object_enrich_returns_new_instance() -> None:
    value = CognitiveObject.from_text("Hello")

    enriched = value.enrich(normalized_text="Hello")

    assert value.normalized_text == ""
    assert enriched.normalized_text == "Hello"
    assert enriched.id == value.id
