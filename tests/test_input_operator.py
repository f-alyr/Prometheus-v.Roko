import pytest

from micro_cognitive_engine.operators import InputOperator


def test_input_operator_creates_objects_from_paragraphs() -> None:
    document = " First   paragraph.\n\nSecond\tparagraph.\n"
    operator = InputOperator(source="unit-test")

    objects = operator.run(document)

    assert len(objects) == 2
    assert objects[0].raw_text == "First   paragraph."
    assert objects[0].normalized_text == "First paragraph."
    assert objects[0].metadata == {
        "source": "unit-test",
        "chunk_index": 0,
        "char_start": 1,
        "char_end": 19,
    }
    assert objects[1].raw_text == "Second\tparagraph."
    assert objects[1].normalized_text == "Second paragraph."
    assert objects[1].metadata["chunk_index"] == 1


def test_input_operator_splits_paragraphs_by_max_length() -> None:
    document = "alpha beta gamma delta"
    operator = InputOperator(max_chunk_chars=10, source="doc-a")

    objects = operator.run(document)

    assert [item.raw_text for item in objects] == ["alpha beta", "gamma", "delta"]
    assert [item.normalized_text for item in objects] == ["alpha beta", "gamma", "delta"]
    assert [item.metadata["chunk_index"] for item in objects] == [0, 1, 2]
    assert [(item.metadata["char_start"], item.metadata["char_end"]) for item in objects] == [
        (0, 10),
        (11, 16),
        (17, 22),
    ]


def test_input_operator_preserves_original_text_inside_chunk() -> None:
    document = "Title\nwith   spacing\n\nNext"
    operator = InputOperator(max_chunk_chars=100)

    objects = operator.run(document)

    assert objects[0].raw_text == "Title\nwith   spacing"
    assert objects[0].normalized_text == "Title with spacing"
    assert document[
        objects[0].metadata["char_start"] : objects[0].metadata["char_end"]
    ] == objects[0].raw_text


def test_input_operator_returns_no_objects_for_blank_document() -> None:
    operator = InputOperator()

    assert operator.run(" \n\t\n") == []


def test_input_operator_rejects_invalid_chunk_size() -> None:
    with pytest.raises(ValueError, match="max_chunk_chars"):
        InputOperator(max_chunk_chars=0)
