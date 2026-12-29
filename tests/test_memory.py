from micro_cognitive_engine.core import (
    Association,
    CognitiveObject,
    Interpretation,
    Pattern,
    ResponsePlan,
    Transformation,
)
from micro_cognitive_engine.memory import SQLiteMemoryStore


def enriched_object(object_id: str, text: str) -> CognitiveObject:
    return CognitiveObject(
        id=object_id,
        raw_text=text,
        normalized_text=text.lower(),
        patterns=(
            Pattern(
                type="candidate_concept",
                value="memoria",
                evidence=("memoria",),
                confidence=0.6,
                span=(0, 7),
            ),
        ),
        associations=(
            Association(
                source_id=object_id,
                target_id="chunk-2",
                relation_type="related_to",
                weight=0.75,
                evidence=("memoria",),
            ),
        ),
        interpretations=(
            Interpretation(
                label="statement",
                meaning="The object asserts a proposition.",
                evidence=("Memoria persistente",),
                activated_patterns=("candidate_concept",),
            ),
        ),
        transformations=(
            Transformation(
                kind="normalized_text",
                content=text.lower(),
                metadata={"source_input_id": object_id},
            ),
        ),
        response_hints=(
            ResponsePlan(
                intent="respond",
                message="Input appears to be a textual statement.",
            ),
        ),
        metadata={"source": "unit-test", "chunk_index": 0},
    )


def test_memory_saves_and_gets_full_cognitive_object() -> None:
    value = enriched_object("chunk-1", "Memoria persistente")

    with SQLiteMemoryStore(":memory:") as memory:
        memory.save_objects([value])
        stored = memory.get_object("chunk-1")

    assert stored is not None
    assert stored.id == "chunk-1"
    assert stored.raw_text == "Memoria persistente"
    assert stored.patterns == value.patterns
    assert stored.associations == value.associations
    assert stored.interpretations == value.interpretations
    assert stored.transformations == value.transformations
    assert stored.response_hints == value.response_hints


def test_memory_searches_by_keyword() -> None:
    objects = [
        CognitiveObject(id="chunk-1", raw_text="Memoria y contexto", normalized_text="memoria y contexto"),
        CognitiveObject(id="chunk-2", raw_text="Fricción y calor", normalized_text="fricción y calor"),
    ]

    with SQLiteMemoryStore(":memory:") as memory:
        memory.save_objects(objects)
        results = memory.search_by_keyword("memoria")

    assert [item.id for item in results] == ["chunk-1"]


def test_memory_searches_related_objects() -> None:
    source = CognitiveObject(
        id="chunk-1",
        raw_text="Memoria",
        normalized_text="memoria",
        associations=(
            Association(
                source_id="chunk-1",
                target_id="chunk-2",
                relation_type="related_to",
                weight=0.9,
                evidence=("memoria",),
            ),
        ),
    )
    target = CognitiveObject(id="chunk-2", raw_text="Contexto de memoria", normalized_text="contexto de memoria")

    with SQLiteMemoryStore(":memory:") as memory:
        memory.save_objects([source, target])
        results = memory.search_related("chunk-1")

    assert [item.id for item in results] == ["chunk-2"]


def test_memory_searches_similar_text() -> None:
    objects = [
        CognitiveObject(id="chunk-1", raw_text="memoria contexto conocimiento", normalized_text="memoria contexto conocimiento"),
        CognitiveObject(id="chunk-2", raw_text="fricción calor sistema", normalized_text="fricción calor sistema"),
        CognitiveObject(id="chunk-3", raw_text="memoria contexto señales", normalized_text="memoria contexto señales"),
    ]

    with SQLiteMemoryStore(":memory:") as memory:
        memory.save_objects(objects)
        results = memory.search_similar_text("memoria contexto")

    assert [item.id for item in results[:2]] == ["chunk-1", "chunk-3"]


def test_memory_lists_objects() -> None:
    objects = [
        CognitiveObject(id="chunk-1", raw_text="Uno"),
        CognitiveObject(id="chunk-2", raw_text="Dos"),
    ]

    with SQLiteMemoryStore(":memory:") as memory:
        memory.save_objects(objects)
        results = memory.list_objects()

    assert [item.id for item in results] == ["chunk-1", "chunk-2"]


def test_memory_limits_object_listing_and_keyword_search() -> None:
    objects = [
        CognitiveObject(id=f"chunk-{index}", raw_text=f"Memoria {index}", normalized_text=f"memoria {index}")
        for index in range(5)
    ]

    with SQLiteMemoryStore(":memory:") as memory:
        memory.save_objects(objects)
        listed = memory.list_objects(limit=2)
        keyword_results = memory.search_by_keyword("memoria", limit=3)

    assert len(listed) == 2
    assert len(keyword_results) == 3


def test_legacy_memory_methods_delegate_to_new_store() -> None:
    association = Association(
        source_id="chunk-1",
        target_id="chunk-2",
        relation_type="related_to",
        weight=0.75,
        evidence=("memoria",),
    )

    with SQLiteMemoryStore(":memory:") as memory:
        memory.remember_input(CognitiveObject(id="chunk-1", raw_text="Remember me"))
        memory.remember_association(association)

        stored = memory.get_object("chunk-1")
        links = memory.find_associations("chunk-1")

    assert stored is not None
    assert links == (association,)


def test_rank_before_loading_evidence(monkeypatch) -> None:
    with SQLiteMemoryStore(":memory:") as store:
        values = [enriched_object(f"c{i:02}", "memoria contexto" + " extra" * (i % 2))
                  for i in reversed(range(20))]
        store.save_objects(values)
        expected = [store.get_object(key) for key in ("c00", "c02", "c04")]
        loaded = []
        original = store._hydrate_object

        def track(row):
            loaded.append(row["id"])
            return original(row)

        monkeypatch.setattr(store, "_hydrate_object", track)
        assert store.search_similar_text("memoria contexto", limit=0) == []
        assert store.search_similar_text("memoria contexto", limit=3) == expected
        assert loaded == ["c00", "c02", "c04"]
