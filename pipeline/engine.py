from __future__ import annotations

from pathlib import Path
from time import perf_counter

from micro_cognitive_engine.core.models import CognitiveObject, CognitiveResolution, CognitiveUnit
from micro_cognitive_engine.memory.reasoner import QUERY, label, Prediction
from micro_cognitive_engine.memory.sqlite_store import SQLiteMemoryStore
from micro_cognitive_engine.operators import (
    AssociationOperator,
    CognitiveRecognitionOperator,
    InputOperator,
    InterpretationOperator,
    PatternRecognitionOperator,
    ResponseOperator,
    TransformationOperator,
)
from micro_cognitive_engine.pipeline.config import EngineConfig
from micro_cognitive_engine.pipeline.metrics import EngineMetrics


class MicroCognitiveEngine:
    """High-level API that wires the minimal cognitive operators together."""

    def __init__(
        self,
        db_path: str | Path = ":memory:",
        config: EngineConfig | None = None,
        max_chunk_chars: int | None = None,
        max_depth: int | None = None,
        *, context: str = "",
    ) -> None:
        base_config = config or EngineConfig()
        if max_chunk_chars is not None:
            base_config = EngineConfig(
                max_chunk_chars=max_chunk_chars,
                max_depth=base_config.max_depth,
                max_retrieved_chunks=base_config.max_retrieved_chunks,
                max_assimilation_batch_size=base_config.max_assimilation_batch_size,
                similar_candidate_limit=base_config.similar_candidate_limit,
                enable_metrics=base_config.enable_metrics,
            )
        if max_depth is not None:
            base_config = EngineConfig(
                max_chunk_chars=base_config.max_chunk_chars,
                max_depth=max_depth,
                max_retrieved_chunks=base_config.max_retrieved_chunks,
                max_assimilation_batch_size=base_config.max_assimilation_batch_size,
                similar_candidate_limit=base_config.similar_candidate_limit,
                enable_metrics=base_config.enable_metrics,
            )
        self.config = base_config
        from micro_cognitive_engine.memory.semantics import context_path
        self.context = label(context)
        self.memory = SQLiteMemoryStore(context_path(db_path, self.context))
        self.reasoner = self.memory.reasoner
        self.skills = self.reasoner.skills
        self.language = self.reasoner.language
        self.semantics = self.language.semantics
        from micro_cognitive_engine.memory.discovery import Discovery
        self.discovery = Discovery(self.language.db)
        self.last_metrics: EngineMetrics | None = None
        self.pattern_recognition = PatternRecognitionOperator()
        self.cognitive_recognition = CognitiveRecognitionOperator()
        self.interpretation = InterpretationOperator()
        self.transformation = TransformationOperator()
        self.response = ResponseOperator()

    def assimilate(self, document_text: str, source: str = "input") -> list[CognitiveObject]:
        started = perf_counter()
        input_operator = InputOperator(max_chunk_chars=self.config.max_chunk_chars, source=source)
        objects = input_operator.run(document_text)
        processed: list[CognitiveObject] = []

        for batch in self._batches(objects, self.config.max_assimilation_batch_size):
            batch = [self.pattern_recognition.run(value) for value in batch]
            batch = self.cognitive_recognition.run(batch)
            batch = AssociationOperator(memory=self.memory).run(batch)
            batch = self.interpretation.run(batch)
            self.memory.save_objects(batch, classify=True)
            processed.extend(batch)

        self.language.reconcile(processed)
        self._record_metrics(
            operation="assimilate",
            started=started,
            objects_processed=len(processed),
            objects_retrieved=0,
        )
        return processed

    def read_text(self, path: str | Path, source: str | None = None) -> int:
        """Stream UTF-8 sentence blocks to the language indexes without the full operator pipeline."""
        path = Path(path)
        operator = InputOperator(max_chunk_chars=self.config.max_chunk_chars, source=source or path.name)
        count = 0
        block = []
        def commit():
            with self.language.db:
                self.language.index(block)
            self.language.reconcile(block)
            block.clear()
        with path.open(encoding="utf-8-sig") as stream:
            while True:
                line = stream.readline(8193)
                if not line:
                    break
                if len(line)>8192:
                    raise ValueError("Línea superior a 8192 caracteres. Se conservan los lotes anteriores.")
                for obj in operator.run(line):
                    block.append(obj)
                    count += 1
                    if len(block)>=32:
                        commit()
        if block:
            commit()
        self.semantics.rest()
        return count

    def predict(self, subject: str, category: str, *, focus: str = "",
                budget: int = 64, record: bool = False, regulate: bool = False) -> Prediction:
        return self.reasoner.predict(subject, category, depth=self.config.max_depth,
                                     focus=focus, budget=budget, record=record, regulate=regulate)

    def ask(self, question: str, *, budget: int = 64, focus: str = "", regulate: bool = False) -> str:
        started = perf_counter()
        match = QUERY.fullmatch(label(question))
        if match and not match[1].startswith(("qué", "cómo", "cuál", "quién")):
            result = self.predict(*match.groups(), budget=budget, focus=focus, regulate=regulate)
            self._record_metrics("ask", started, result.inspected, 0)
            return result.render()
        from micro_cognitive_engine.memory.language import QUESTION, STOP
        query = QUESTION.fullmatch(label(question))
        if query and query[1] not in STOP and query[1] != "tiene":
            role, subject = query.groups()
            reading = self.language.read(subject, role, budget)
            if reading.status == "sin evidencia" and not reading.sources:
                reading = self.language.forecast(subject, role, budget, max_risk=.5 if regulate else 1)
            if reading.status != "sin evidencia" or reading.sources or self.language.recognizes(role):
                self._record_metrics("ask", started, reading.inspected, 0)
                return reading.render()
        question_objects = InputOperator(source="question").run(question)
        question_objects = [self.pattern_recognition.run(value) for value in question_objects]
        question_objects = self.cognitive_recognition.run(question_objects)
        question_objects = self.interpretation.run(question_objects)

        retrieved = self._retrieve_relevant(question, question_objects)
        if retrieved:
            retrieved = AssociationOperator(memory=self.memory).run(retrieved)

        semantic_context = self._semantic_context_for_question(question)
        plan = self.transformation.run(
            question,
            retrieved,
            max_depth=self.config.max_depth,
            semantic_context=semantic_context,
        )
        answer = self.response.run(plan, retrieved)
        self._record_metrics(
            operation="ask",
            started=started,
            objects_processed=len(question_objects) + len(retrieved),
            objects_retrieved=len(retrieved),
        )
        return answer

    def process(self, text: str) -> CognitiveObject:
        """Compatibility helper for the original single-text pipeline."""

        value = CognitiveObject.from_text(text)
        value = self.pattern_recognition.run(value)
        value = self.cognitive_recognition.run(value)
        value = AssociationOperator(memory=self.memory).run(value)
        value = self.interpretation.run(value)
        value = self.transformation.run(value)
        return self.response.run(value)

    def close(self) -> None:
        self.memory.close()

    def __enter__(self) -> MicroCognitiveEngine:
        return self

    def __exit__(self, exc_type: object, exc: object, traceback: object) -> None:
        self.close()

    def _retrieve_relevant(
        self,
        question: str,
        question_objects: list[CognitiveObject],
    ) -> list[CognitiveObject]:
        intent = self.transformation.question_to_intent(question)
        if intent["intent"] == "summarize_document":
            return self.memory.list_objects(limit=self.config.max_retrieved_chunks)
        if intent["intent"] in {
            "dominant_concepts",
            "dominant_idea",
            "causal_structure",
            "semantic_tension",
            "plasticity_analysis",
        }:
            semantic_objects = self._retrieve_semantic_objects(intent["intent"])
            if semantic_objects:
                return semantic_objects[: self.config.max_retrieved_chunks]

        candidates: list[CognitiveObject] = []
        candidates.extend(
            self.memory.search_similar_text(
                question,
                limit=self.config.max_retrieved_chunks,
                candidate_limit=self.config.similar_candidate_limit,
            )
        )

        for term in self._query_terms(question, question_objects, intent):
            if len({value.id for value in candidates}) >= self.config.max_retrieved_chunks:
                break
            candidates.extend(self.memory.search_by_keyword(term, limit=self.config.max_retrieved_chunks))
            for unit in self.memory.search_units(term, limit=self.config.max_retrieved_chunks):
                source = self.memory.get_object(unit.source_object_id)
                if source is not None:
                    candidates.append(source)

        return self._deduplicate_objects(candidates)[: self.config.max_retrieved_chunks]

    def _retrieve_semantic_objects(self, intent: str) -> list[CognitiveObject]:
        units: list[CognitiveUnit] = []
        if intent == "dominant_concepts":
            units.extend(self.memory.list_units_by_resolution(CognitiveResolution.CONCEPT, limit=self.config.max_retrieved_chunks))
            units.extend(self.memory.list_units_by_resolution(CognitiveResolution.TERM, limit=self.config.max_retrieved_chunks))
        elif intent == "dominant_idea":
            units.extend(self.memory.list_units_by_resolution(CognitiveResolution.IDEA, limit=self.config.max_retrieved_chunks))
        elif intent == "causal_structure":
            units.extend(self.memory.list_units_by_resolution(CognitiveResolution.PROPOSITION, limit=self.config.max_retrieved_chunks))
            units.extend(self._units_from_neighborhoods("causal_reinforcement"))
        elif intent == "semantic_tension":
            units.extend(self._units_from_neighborhoods("semantic_tension"))
        elif intent == "plasticity_analysis":
            units.extend(
                unit
                for unit_id, _ in self.memory.list_semantic_calibrations(limit=self.config.max_retrieved_chunks)
                if (unit := self.memory.get_unit(unit_id)) is not None
            )
        return self._objects_from_units(units)

    def _semantic_context_for_question(self, question: str) -> dict[str, object]:
        intent = self.transformation.question_to_intent(question)["intent"]
        if intent not in {
            "dominant_concepts",
            "dominant_idea",
            "causal_structure",
            "semantic_tension",
            "plasticity_analysis",
        }:
            return {}
        return {
            "dominant_concepts": self.memory.list_units_by_resolution(CognitiveResolution.CONCEPT, limit=10),
            "dominant_terms": self.memory.list_units_by_resolution(CognitiveResolution.TERM, limit=10),
            "dominant_ideas": self.memory.list_units_by_resolution(CognitiveResolution.IDEA, limit=10),
            "propositions": self.memory.list_units_by_resolution(CognitiveResolution.PROPOSITION, limit=10),
            "semantic_tensions": self.memory.list_semantic_neighborhoods("semantic_tension", limit=10),
            "causal_neighborhoods": self.memory.list_semantic_neighborhoods("causal_reinforcement", limit=10),
            "calibrations": self.memory.list_semantic_calibrations(limit=10),
        }

    def _units_from_neighborhoods(self, dominant_context: str) -> list[CognitiveUnit]:
        units = []
        for neighborhood in self.memory.list_semantic_neighborhoods(
            dominant_context=dominant_context,
            limit=self.config.max_retrieved_chunks,
        ):
            unit = self.memory.get_unit(neighborhood.unit_id)
            if unit is not None:
                units.append(unit)
            for related_id in neighborhood.related_units[: self.config.max_retrieved_chunks]:
                related = self.memory.get_unit(related_id)
                if related is not None:
                    units.append(related)
        return units

    def _objects_from_units(self, units: list[CognitiveUnit]) -> list[CognitiveObject]:
        objects = []
        for unit in units:
            source = self.memory.get_object(unit.source_object_id)
            if source is not None:
                objects.append(source)
        return self._deduplicate_objects(objects)

    @staticmethod
    def _query_terms(
        question: str,
        question_objects: list[CognitiveObject],
        intent: dict[str, object],
    ) -> tuple[str, ...]:
        terms: list[str] = []
        for key in ("concept", "concept_a", "concept_b"):
            value = intent.get(key)
            if isinstance(value, str) and value:
                terms.append(value)

        for question_object in question_objects:
            terms.extend(
                pattern.value
                for pattern in question_object.patterns
                if pattern.type == "candidate_concept"
            )

        terms.extend(
            token.strip("¿?¡!.,:;()[]{}").lower()
            for token in question.split()
            if token.strip("¿?¡!.,:;()[]{}")
        )
        return tuple(dict.fromkeys(term for term in terms if term))

    @staticmethod
    def _deduplicate_objects(objects: list[CognitiveObject]) -> list[CognitiveObject]:
        seen: set[str] = set()
        deduplicated: list[CognitiveObject] = []
        for value in objects:
            if value.id in seen:
                continue
            seen.add(value.id)
            deduplicated.append(value)
        return deduplicated

    @staticmethod
    def _batches(objects: list[CognitiveObject], batch_size: int) -> object:
        effective_size = max(batch_size, 1)
        for index in range(0, len(objects), effective_size):
            yield objects[index : index + effective_size]

    def _record_metrics(
        self,
        operation: str,
        started: float,
        objects_processed: int,
        objects_retrieved: int,
    ) -> None:
        if not self.config.enable_metrics:
            self.last_metrics = None
            return
        self.last_metrics = EngineMetrics(
            operation=operation,
            elapsed_ms=(perf_counter() - started) * 1000,
            objects_processed=objects_processed,
            objects_retrieved=objects_retrieved,
        )


CognitiveEngine = MicroCognitiveEngine
