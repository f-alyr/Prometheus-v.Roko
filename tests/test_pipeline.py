from micro_cognitive_engine import CognitiveEngine


def test_pipeline_enriches_text_input() -> None:
    engine = CognitiveEngine()

    result = engine.process("What is this?")

    assert result.raw_text == "What is this?"
    assert result.normalized_text == "What is this?"
    assert result.patterns
    assert result.associations
    assert result.interpretations[-1].label == "question"
    assert result.response_hints[-1].message.startswith(
        "The object requests information or clarification."
    )


def test_pipeline_handles_empty_text() -> None:
    engine = CognitiveEngine()

    result = engine.process("   ")

    assert result.patterns == ()
    assert result.interpretations[-1].label == "unknown"
    assert result.response_hints[-1].message == "No functional interpretation was recognized."
