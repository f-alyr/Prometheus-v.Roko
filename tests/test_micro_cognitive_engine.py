from micro_cognitive_engine import EngineConfig, MicroCognitiveEngine


def test_engine_assimilates_and_answers_definition(tmp_path) -> None:
    db_path = tmp_path / "memory.sqlite"
    document = """
    X se define como una unidad mínima de conocimiento procesable.

    La memoria conserva patrones sobre X.
    """

    with MicroCognitiveEngine(db_path=db_path, max_chunk_chars=200) as engine:
        objects = engine.assimilate(document, source="example")
        answer = engine.ask("¿Qué es X?")

    assert len(objects) == 2
    assert "Respuesta conceptual:" in answer
    assert "unidad mínima de conocimiento procesable" in answer
    assert "[chunk 0]" in answer


def test_engine_answers_relationship_question(tmp_path) -> None:
    db_path = tmp_path / "memory.sqlite"
    document = """
    A produce B en el sistema.

    B contrasta con A cuando cambia el contexto.
    """

    with MicroCognitiveEngine(db_path=db_path, max_chunk_chars=200) as engine:
        engine.assimilate(document, source="relations")
        answer = engine.ask("¿Cómo se relaciona A con B?")

    assert "Relación:" in answer or "Comparación:" in answer
    assert "A" in answer
    assert "B" in answer
    assert "[chunk 0]" in answer


def test_engine_summarizes_assimilated_document(tmp_path) -> None:
    db_path = tmp_path / "memory.sqlite"
    document = """
    La memoria es persistencia del conocimiento.

    El contexto genera asociaciones entre fragmentos.
    """

    with MicroCognitiveEngine(db_path=db_path, max_chunk_chars=200) as engine:
        engine.assimilate(document, source="summary")
        answer = engine.ask("Resume el documento")

    assert answer.startswith("Resumen:")
    assert "[chunk 0]" in answer
    assert "[chunk 1]" in answer
    assert "Evidencia:" in answer


def test_engine_config_limits_retrieved_chunks_and_records_metrics(tmp_path) -> None:
    db_path = tmp_path / "memory.sqlite"
    document = "\n\n".join(
        f"X se define como fragmento {index} de memoria."
        for index in range(8)
    )
    config = EngineConfig(
        max_chunk_chars=100,
        max_retrieved_chunks=2,
        max_assimilation_batch_size=3,
        similar_candidate_limit=4,
    )

    with MicroCognitiveEngine(db_path=db_path, config=config) as engine:
        objects = engine.assimilate(document, source="limited")
        assimilate_metrics = engine.last_metrics
        answer = engine.ask("¿Qué es X?")
        ask_metrics = engine.last_metrics

    assert len(objects) == 8
    assert assimilate_metrics is not None
    assert assimilate_metrics.operation == "assimilate"
    assert assimilate_metrics.objects_processed == 8
    assert ask_metrics is not None
    assert ask_metrics.operation == "ask"
    assert ask_metrics.objects_retrieved <= 2
    assert ask_metrics.objects_processed <= 3
    assert "[chunk " in answer


def test_engine_answers_cognitive_structure_queries(tmp_path) -> None:
    db_path = tmp_path / "memory.sqlite"
    document = """
    X es un motor cognitivo textual.

    A produce B cuando una senal activa una asociacion.

    El conocimiento parece estable, sin embargo cambia cuando aparece contexto.
    """

    with MicroCognitiveEngine(db_path=db_path, max_chunk_chars=200) as engine:
        engine.assimilate(document, source="semantic")
        concepts = engine.ask("Que conceptos dominan?")
        causes = engine.ask("Que causa que?")
        tension = engine.ask("Que contradiccion aparece?")

    assert "Consulta cognitiva (dominant_concepts):" in concepts
    assert "[chunk " in concepts
    assert "Consulta cognitiva (causal_structure):" in causes
    assert "produce" in causes or "Causal structure" in causes
    assert "Consulta cognitiva (semantic_tension):" in tension
