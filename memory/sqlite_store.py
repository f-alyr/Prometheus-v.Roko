from __future__ import annotations

from datetime import UTC, datetime
import json
import sqlite3
from pathlib import Path
import re
from collections.abc import Iterator

from micro_cognitive_engine.core.models import (
    Association,
    CognitiveObject,
    CognitiveResolution,
    CognitiveUnit,
    Interpretation,
    JsonDict,
    Pattern,
    ResponsePlan,
    SemanticCalibration,
    SemanticNeighborhood,
    Transformation,
)


class SQLiteMemoryStore:
    """SQLite-backed store for cognitive objects and their enrichments."""

    _word_re = re.compile(r"\b[A-Za-zÁÉÍÓÚÜÑáéíóúüñ][\wÁÉÍÓÚÜÑáéíóúüñ'-]*\b")
    _stopwords = {
        "aunque",
        "como",
        "con",
        "cuando",
        "donde",
        "esta",
        "este",
        "esto",
        "para",
        "pero",
        "porque",
        "sobre",
        "that",
        "this",
        "with",
        "from",
        "into",
        "what",
        "when",
        "where",
        "which",
    }

    def __init__(self, database_path: str | Path = ":memory:") -> None:
        self.database_path = str(database_path)
        self._connection = sqlite3.connect(self.database_path)
        self._connection.row_factory = sqlite3.Row
        self.initialize()
        from .reasoner import Reasoner
        self.reasoner = Reasoner(self._connection)

    def initialize(self) -> None:
        self._connection.execute(
            """
            CREATE TABLE IF NOT EXISTS schema_migrations (
                version INTEGER PRIMARY KEY,
                applied_at TEXT NOT NULL
            )
            """
        )

        applied = self._connection.execute(
            "SELECT 1 FROM schema_migrations WHERE version = 1"
        ).fetchone()
        if applied is None:
            self._apply_initial_migration()
            self._connection.execute(
                "INSERT INTO schema_migrations (version, applied_at) VALUES (1, ?)",
                (datetime.now(UTC).isoformat(),),
            )
            self._connection.commit()
        self._ensure_semantic_tables()

    def save_objects(self, objects: list[CognitiveObject], *, classify: bool = False) -> None:
        with self._connection:
            for value in objects:
                self._save_object(value)
                if value.cognitive_units:
                    self._save_units(value.cognitive_units)

            if classify:
                self.reasoner.index(objects)

    def save_units(self, units: tuple[CognitiveUnit, ...] | list[CognitiveUnit]) -> None:
        with self._connection:
            self._save_units(tuple(units))

    def search_units(self, label: str, limit: int | None = None) -> list[CognitiveUnit]:
        query = label.strip().lower()
        if not query:
            return []
        limit_clause = "LIMIT ?" if limit is not None else ""
        params: list[object] = [f"%{query}%"]
        if limit is not None:
            params.append(limit)
        rows = self._connection.execute(
            f"""
            SELECT id, label, resolution, source_object_id, evidence,
                   activation_weight, semantic_weight, plasticity, associations, metadata
            FROM cognitive_units
            WHERE lower(label) LIKE ?
            ORDER BY semantic_weight DESC, activation_weight DESC, label ASC
            {limit_clause}
            """,
            tuple(params),
        ).fetchall()
        return [self._row_to_unit(row) for row in rows]

    def get_unit(self, unit_id: str) -> CognitiveUnit | None:
        row = self._connection.execute(
            """
            SELECT id, label, resolution, source_object_id, evidence,
                   activation_weight, semantic_weight, plasticity, associations, metadata
            FROM cognitive_units
            WHERE id = ?
            """,
            (unit_id,),
        ).fetchone()
        if row is None:
            return None
        return self._row_to_unit(row)

    def get_neighborhood(self, unit_id: str) -> SemanticNeighborhood | None:
        row = self._connection.execute(
            """
            SELECT unit_id, related_units, relation_weights, dominant_context, inferred_meaning
            FROM semantic_neighborhoods
            WHERE unit_id = ?
            """,
            (unit_id,),
        ).fetchone()
        if row is None:
            return None
        return self._row_to_neighborhood(row)

    def list_semantic_neighborhoods(
        self,
        dominant_context: str | None = None,
        limit: int | None = None,
    ) -> list[SemanticNeighborhood]:
        where_clause = "WHERE dominant_context = ?" if dominant_context else ""
        limit_clause = "LIMIT ?" if limit is not None else ""
        params: list[object] = []
        if dominant_context:
            params.append(dominant_context)
        if limit is not None:
            params.append(limit)
        rows = self._connection.execute(
            f"""
            SELECT unit_id, related_units, relation_weights, dominant_context, inferred_meaning
            FROM semantic_neighborhoods
            {where_clause}
            ORDER BY length(related_units) DESC, unit_id ASC
            {limit_clause}
            """,
            tuple(params),
        ).fetchall()
        return [self._row_to_neighborhood(row) for row in rows]

    def list_semantic_calibrations(
        self,
        calibration_reason: str | None = None,
        limit: int | None = None,
    ) -> list[tuple[str, SemanticCalibration]]:
        where_clause = "WHERE calibration_reason = ?" if calibration_reason else ""
        limit_clause = "LIMIT ?" if limit is not None else ""
        params: list[object] = []
        if calibration_reason:
            params.append(calibration_reason)
        if limit is not None:
            params.append(limit)
        rows = self._connection.execute(
            f"""
            SELECT unit_id, before_weights, after_weights, activated_context,
                   calibration_reason, confidence
            FROM semantic_calibrations
            {where_clause}
            ORDER BY id DESC
            {limit_clause}
            """,
            tuple(params),
        ).fetchall()
        return [(row["unit_id"], self._row_to_calibration(row)) for row in rows]


    def recalibrate_unit(
        self,
        unit_id: str,
        context_units: tuple[CognitiveUnit, ...] | list[CognitiveUnit],
    ) -> SemanticCalibration:
        existing = self.get_neighborhood(unit_id)
        before = dict(existing.relation_weights) if existing is not None else {}
        after = dict(before)
        context = tuple(unit.id for unit in context_units if unit.id != unit_id)
        labels = {unit.id: unit.label for unit in context_units}
        reason = "co_occurrence"
        if any(self._unit_has_context(unit, "contrast") for unit in context_units):
            reason = "semantic_tension"
        if any(self._unit_has_context(unit, "causal") for unit in context_units):
            reason = "causal_reinforcement"

        increment = 0.2 if reason == "co_occurrence" else 0.3
        for related_id in context:
            after[related_id] = round(after.get(related_id, 0.0) + increment, 3)

        related_units = tuple(sorted(after, key=after.get, reverse=True))
        dominant_context = reason
        inferred_meaning = self._infer_meaning(unit_id, related_units, labels, after, reason)
        calibration = SemanticCalibration(
            before_weights=before,
            after_weights=after,
            activated_context=context,
            calibration_reason=reason,
            confidence=0.75 if context else 0.45,
        )
        neighborhood = SemanticNeighborhood(
            unit_id=unit_id,
            related_units=related_units,
            relation_weights=after,
            dominant_context=dominant_context,
            inferred_meaning=inferred_meaning,
        )
        with self._connection:
            self._save_neighborhood(neighborhood)
            self._save_calibration(unit_id, calibration)
        return calibration

    def list_units_by_resolution(
        self,
        resolution: CognitiveResolution | str,
        limit: int | None = None,
    ) -> list[CognitiveUnit]:
        resolution_value = str(resolution.value if isinstance(resolution, CognitiveResolution) else resolution)
        limit_clause = "LIMIT ?" if limit is not None else ""
        params: list[object] = [resolution_value]
        if limit is not None:
            params.append(limit)
        rows = self._connection.execute(
            f"""
            SELECT id, label, resolution, source_object_id, evidence,
                   activation_weight, semantic_weight, plasticity, associations, metadata
            FROM cognitive_units
            WHERE resolution = ?
            ORDER BY semantic_weight DESC, activation_weight DESC, label ASC
            {limit_clause}
            """,
            tuple(params),
        ).fetchall()
        return [self._row_to_unit(row) for row in rows]

    def get_object(self, object_id: str) -> CognitiveObject | None:
        row = self._connection.execute(
            """
            SELECT id, raw_text, normalized_text, weight, confidence, metadata, created_at
            FROM cognitive_objects
            WHERE id = ?
            """,
            (object_id,),
        ).fetchone()
        if row is None:
            return None
        return self._hydrate_object(row)

    def search_by_keyword(self, query: str, limit: int | None = None) -> list[CognitiveObject]:
        keyword = query.strip().lower()
        if not keyword:
            return []

        limit_clause = "LIMIT ?" if limit is not None else ""
        params: list[object] = [f"%{keyword}%", f"%{keyword}%", f"%{keyword}%", keyword]
        if limit is not None:
            params.append(limit)

        rows = self._connection.execute(
            f"""
            SELECT DISTINCT o.id, o.raw_text, o.normalized_text, o.weight, o.confidence,
                   o.metadata, o.created_at
            FROM cognitive_objects o
            LEFT JOIN object_keywords k ON k.object_id = o.id
            LEFT JOIN patterns p ON p.object_id = o.id
            WHERE lower(o.raw_text) LIKE ?
               OR lower(o.normalized_text) LIKE ?
               OR lower(p.value) LIKE ?
               OR k.keyword = ?
            ORDER BY o.created_at ASC, o.id ASC
            {limit_clause}
            """,
            tuple(params),
        ).fetchall()
        return [self._hydrate_object(row) for row in rows]

    def search_related(self, object_id: str, limit: int | None = None) -> list[CognitiveObject]:
        limit_clause = "LIMIT ?" if limit is not None else ""
        params: list[object] = [object_id, object_id, object_id]
        if limit is not None:
            params.append(limit)

        rows = self._connection.execute(
            f"""
            SELECT DISTINCT o.id, o.raw_text, o.normalized_text, o.weight, o.confidence,
                   o.metadata, o.created_at,
                   MAX(a.weight) AS association_weight
            FROM associations a
            JOIN cognitive_objects o
              ON o.id = CASE
                  WHEN a.source_id = ? THEN a.target_id
                  ELSE a.source_id
              END
            WHERE a.source_id = ? OR a.target_id = ?
            GROUP BY o.id
            ORDER BY association_weight DESC, o.created_at ASC
            {limit_clause}
            """,
            tuple(params),
        ).fetchall()
        return [self._hydrate_object(row) for row in rows if row["id"] != object_id]

    def search_similar_text(
        self,
        text: str,
        limit: int | None = None,
        candidate_limit: int = 64,
    ) -> list[CognitiveObject]:
        query_keywords = self._extract_keywords(text)
        if not query_keywords:
            return []

        candidate_rows = self._candidate_rows_for_keywords(query_keywords, candidate_limit)
        # Rank on stored text before loading associations and other evidence.
        scored: list[tuple[float, int, str, sqlite3.Row]] = []
        for row in candidate_rows:
            keywords = self._extract_keywords(row["normalized_text"] or row["raw_text"])
            score = self._jaccard_similarity(query_keywords, keywords)
            if score > 0:
                index = self._from_json(row["metadata"]).get("chunk_index", 0)
                scored.append((-score, index, row["id"], row))

        scored.sort(key=lambda item: item[:3])
        return [self._hydrate_object(row) for _, _, _, row in scored[:limit]]

    def list_objects(self, limit: int | None = None, offset: int = 0) -> list[CognitiveObject]:
        limit_clause = "LIMIT ? OFFSET ?" if limit is not None else ""
        params: tuple[object, ...] = (limit, offset) if limit is not None else ()
        rows = self._connection.execute(
            f"""
            SELECT id, raw_text, normalized_text, weight, confidence, metadata, created_at
            FROM cognitive_objects
            ORDER BY created_at ASC, id ASC
            {limit_clause}
            """
            ,
            params,
        ).fetchall()
        return [self._hydrate_object(row) for row in rows]

    def iter_objects(self, batch_size: int = 100) -> Iterator[CognitiveObject]:
        offset = 0
        while True:
            batch = self.list_objects(limit=batch_size, offset=offset)
            if not batch:
                break
            yield from batch
            offset += batch_size

    def remember_input(self, value: CognitiveObject) -> None:
        self.save_objects([value])

    def remember_association(self, link: Association) -> None:
        with self._connection:
            self._save_association(link)

    def find_associations(self, source_id: str) -> tuple[Association, ...]:
        rows = self._connection.execute(
            """
            SELECT source_id, target_id, relation_type, weight, evidence, confidence, metadata
            FROM associations
            WHERE source_id = ?
            ORDER BY weight DESC, target_id ASC
            """,
            (source_id,),
        ).fetchall()
        return tuple(self._row_to_association(row) for row in rows)

    def close(self) -> None:
        self._connection.close()

    def __enter__(self) -> SQLiteMemoryStore:
        return self

    def __exit__(self, exc_type: object, exc: object, traceback: object) -> None:
        self.close()

    def _apply_initial_migration(self) -> None:
        self._connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS cognitive_objects (
                id TEXT PRIMARY KEY,
                raw_text TEXT NOT NULL,
                normalized_text TEXT NOT NULL,
                weight REAL NOT NULL,
                confidence REAL NOT NULL,
                metadata TEXT NOT NULL,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS patterns (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                object_id TEXT NOT NULL,
                type TEXT NOT NULL,
                value TEXT NOT NULL,
                evidence TEXT NOT NULL,
                confidence REAL NOT NULL,
                span_start INTEGER,
                span_end INTEGER,
                metadata TEXT NOT NULL,
                FOREIGN KEY (object_id) REFERENCES cognitive_objects(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS associations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                source_id TEXT NOT NULL,
                target_id TEXT NOT NULL,
                relation_type TEXT NOT NULL,
                weight REAL NOT NULL,
                evidence TEXT NOT NULL,
                confidence REAL NOT NULL,
                metadata TEXT NOT NULL,
                UNIQUE (source_id, target_id, relation_type, evidence)
            );

            CREATE TABLE IF NOT EXISTS interpretations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                object_id TEXT NOT NULL,
                label TEXT NOT NULL,
                meaning TEXT NOT NULL,
                confidence REAL NOT NULL,
                evidence TEXT NOT NULL,
                activated_patterns TEXT NOT NULL,
                metadata TEXT NOT NULL,
                FOREIGN KEY (object_id) REFERENCES cognitive_objects(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS transformations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                object_id TEXT NOT NULL,
                kind TEXT NOT NULL,
                content TEXT NOT NULL,
                confidence REAL NOT NULL,
                metadata TEXT NOT NULL,
                FOREIGN KEY (object_id) REFERENCES cognitive_objects(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS response_plans (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                object_id TEXT NOT NULL,
                intent TEXT NOT NULL,
                thesis TEXT NOT NULL,
                supporting_objects TEXT NOT NULL,
                relations_used TEXT NOT NULL,
                uncertainty REAL NOT NULL,
                answer_strategy TEXT NOT NULL,
                missing_information TEXT NOT NULL,
                message TEXT NOT NULL,
                confidence REAL NOT NULL,
                metadata TEXT NOT NULL,
                FOREIGN KEY (object_id) REFERENCES cognitive_objects(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS object_keywords (
                object_id TEXT NOT NULL,
                keyword TEXT NOT NULL,
                PRIMARY KEY (object_id, keyword),
                FOREIGN KEY (object_id) REFERENCES cognitive_objects(id) ON DELETE CASCADE
            );
            """
        )

    def _ensure_semantic_tables(self) -> None:
        self._connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS cognitive_units (
                id TEXT PRIMARY KEY,
                label TEXT NOT NULL,
                resolution TEXT NOT NULL,
                source_object_id TEXT NOT NULL,
                evidence TEXT NOT NULL,
                activation_weight REAL NOT NULL,
                semantic_weight REAL NOT NULL,
                plasticity REAL NOT NULL,
                associations TEXT NOT NULL,
                metadata TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS semantic_neighborhoods (
                unit_id TEXT PRIMARY KEY,
                related_units TEXT NOT NULL,
                relation_weights TEXT NOT NULL,
                dominant_context TEXT NOT NULL,
                inferred_meaning TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS semantic_calibrations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                unit_id TEXT NOT NULL,
                before_weights TEXT NOT NULL,
                after_weights TEXT NOT NULL,
                activated_context TEXT NOT NULL,
                calibration_reason TEXT NOT NULL,
                confidence REAL NOT NULL,
                created_at TEXT NOT NULL
            );
            """
        )
        self._connection.commit()

    def _save_object(self, value: CognitiveObject) -> None:
        self._connection.execute(
            """
            INSERT OR REPLACE INTO cognitive_objects (
                id, raw_text, normalized_text, weight, confidence, metadata, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                value.id,
                value.raw_text,
                value.normalized_text,
                value.weight,
                value.confidence,
                self._to_json(value.metadata),
                value.created_at.isoformat(),
            ),
        )
        self._replace_children(value)
        self._replace_keywords(value)

    def _replace_children(self, value: CognitiveObject) -> None:
        for table in ("patterns", "interpretations", "transformations", "response_plans"):
            self._connection.execute(f"DELETE FROM {table} WHERE object_id = ?", (value.id,))
        self._connection.execute("DELETE FROM associations WHERE source_id = ?", (value.id,))

        for pattern in value.patterns:
            self._save_pattern(value.id, pattern)
        for association in value.associations:
            self._save_association(association)
        for interpretation in value.interpretations:
            self._save_interpretation(value.id, interpretation)
        for transformation in value.transformations:
            self._save_transformation(value.id, transformation)
        for response_plan in value.response_hints:
            self._save_response_plan(value.id, response_plan)

    def _replace_keywords(self, value: CognitiveObject) -> None:
        self._connection.execute("DELETE FROM object_keywords WHERE object_id = ?", (value.id,))
        for keyword in sorted(self._extract_keywords(value.raw_text, value.normalized_text)):
            self._connection.execute(
                "INSERT OR IGNORE INTO object_keywords (object_id, keyword) VALUES (?, ?)",
                (value.id, keyword),
            )

    def _save_pattern(self, object_id: str, pattern: Pattern) -> None:
        span_start, span_end = pattern.span if pattern.span is not None else (None, None)
        self._connection.execute(
            """
            INSERT INTO patterns (
                object_id, type, value, evidence, confidence, span_start, span_end, metadata
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                object_id,
                pattern.type,
                pattern.value,
                self._to_json(pattern.evidence),
                pattern.confidence,
                span_start,
                span_end,
                self._to_json(pattern.metadata),
            ),
        )

    def _save_association(self, association: Association) -> None:
        self._connection.execute(
            """
            INSERT OR REPLACE INTO associations (
                source_id, target_id, relation_type, weight, evidence, confidence, metadata
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                association.source_id,
                association.target_id,
                association.relation_type,
                association.weight,
                self._to_json(association.evidence),
                association.confidence,
                self._to_json(association.metadata),
            ),
        )

    def _save_interpretation(self, object_id: str, interpretation: Interpretation) -> None:
        self._connection.execute(
            """
            INSERT INTO interpretations (
                object_id, label, meaning, confidence, evidence, activated_patterns, metadata
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                object_id,
                interpretation.label,
                interpretation.meaning,
                interpretation.confidence,
                self._to_json(interpretation.evidence),
                self._to_json(interpretation.activated_patterns),
                self._to_json(interpretation.metadata),
            ),
        )

    def _save_transformation(self, object_id: str, transformation: Transformation) -> None:
        self._connection.execute(
            """
            INSERT INTO transformations (
                object_id, kind, content, confidence, metadata
            )
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                object_id,
                transformation.kind,
                transformation.content,
                transformation.confidence,
                self._to_json(transformation.metadata),
            ),
        )

    def _save_response_plan(self, object_id: str, response_plan: ResponsePlan) -> None:
        self._connection.execute(
            """
            INSERT INTO response_plans (
                object_id,
                intent,
                thesis,
                supporting_objects,
                relations_used,
                uncertainty,
                answer_strategy,
                missing_information,
                message,
                confidence,
                metadata
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                object_id,
                response_plan.intent,
                response_plan.thesis,
                self._to_json(response_plan.supporting_objects),
                self._to_json(response_plan.relations_used),
                response_plan.uncertainty,
                response_plan.answer_strategy,
                self._to_json(response_plan.missing_information),
                response_plan.message,
                response_plan.confidence,
                self._to_json(response_plan.metadata),
            ),
        )

    def _hydrate_object(self, row: sqlite3.Row) -> CognitiveObject:
        object_id = row["id"]
        return CognitiveObject(
            id=object_id,
            raw_text=row["raw_text"],
            normalized_text=row["normalized_text"],
            patterns=self._load_patterns(object_id),
            associations=self._load_associations(object_id),
            interpretations=self._load_interpretations(object_id),
            transformations=self._load_transformations(object_id),
            response_hints=self._load_response_plans(object_id),
            cognitive_units=self._load_units_for_object(object_id),
            weight=float(row["weight"]),
            confidence=float(row["confidence"]),
            metadata=self._from_json(row["metadata"]),
            created_at=datetime.fromisoformat(row["created_at"]),
        )

    def _load_patterns(self, object_id: str) -> tuple[Pattern, ...]:
        rows = self._connection.execute(
            """
            SELECT type, value, evidence, confidence, span_start, span_end, metadata
            FROM patterns
            WHERE object_id = ?
            ORDER BY id ASC
            """,
            (object_id,),
        ).fetchall()
        return tuple(
            Pattern(
                type=row["type"],
                value=row["value"],
                evidence=tuple(self._from_json(row["evidence"])),
                confidence=float(row["confidence"]),
                span=(
                    (int(row["span_start"]), int(row["span_end"]))
                    if row["span_start"] is not None and row["span_end"] is not None
                    else None
                ),
                metadata=self._from_json(row["metadata"]),
            )
            for row in rows
        )

    def _load_associations(self, object_id: str) -> tuple[Association, ...]:
        rows = self._connection.execute(
            """
            SELECT source_id, target_id, relation_type, weight, evidence, confidence, metadata
            FROM associations
            WHERE source_id = ? OR target_id = ?
            ORDER BY weight DESC, id ASC
            """,
            (object_id, object_id),
        ).fetchall()
        return tuple(self._row_to_association(row) for row in rows)

    def _load_interpretations(self, object_id: str) -> tuple[Interpretation, ...]:
        rows = self._connection.execute(
            """
            SELECT label, meaning, confidence, evidence, activated_patterns, metadata
            FROM interpretations
            WHERE object_id = ?
            ORDER BY id ASC
            """,
            (object_id,),
        ).fetchall()
        return tuple(
            Interpretation(
                label=row["label"],
                meaning=row["meaning"],
                confidence=float(row["confidence"]),
                evidence=tuple(self._from_json(row["evidence"])),
                activated_patterns=tuple(self._from_json(row["activated_patterns"])),
                metadata=self._from_json(row["metadata"]),
            )
            for row in rows
        )

    def _load_transformations(self, object_id: str) -> tuple[Transformation, ...]:
        rows = self._connection.execute(
            """
            SELECT kind, content, confidence, metadata
            FROM transformations
            WHERE object_id = ?
            ORDER BY id ASC
            """,
            (object_id,),
        ).fetchall()
        return tuple(
            Transformation(
                kind=row["kind"],
                content=row["content"],
                confidence=float(row["confidence"]),
                metadata=self._from_json(row["metadata"]),
            )
            for row in rows
        )

    def _load_response_plans(self, object_id: str) -> tuple[ResponsePlan, ...]:
        rows = self._connection.execute(
            """
            SELECT intent, thesis, supporting_objects, relations_used, uncertainty,
                   answer_strategy, missing_information, message, confidence, metadata
            FROM response_plans
            WHERE object_id = ?
            ORDER BY id ASC
            """,
            (object_id,),
        ).fetchall()
        return tuple(
            ResponsePlan(
                intent=row["intent"],
                thesis=row["thesis"],
                supporting_objects=tuple(self._from_json(row["supporting_objects"])),
                relations_used=tuple(self._from_json(row["relations_used"])),
                uncertainty=float(row["uncertainty"]),
                answer_strategy=row["answer_strategy"],
                missing_information=tuple(self._from_json(row["missing_information"])),
                message=row["message"],
                confidence=float(row["confidence"]),
                metadata=self._from_json(row["metadata"]),
            )
            for row in rows
        )

    def _row_to_association(self, row: sqlite3.Row) -> Association:
        return Association(
            source_id=row["source_id"],
            target_id=row["target_id"],
            relation_type=row["relation_type"],
            weight=float(row["weight"]),
            evidence=tuple(self._from_json(row["evidence"])),
            confidence=float(row["confidence"]),
            metadata=self._from_json(row["metadata"]),
        )

    def _save_units(self, units: tuple[CognitiveUnit, ...]) -> None:
        for unit in units:
            self._connection.execute(
                """
                INSERT OR REPLACE INTO cognitive_units (
                    id, label, resolution, source_object_id, evidence, activation_weight,
                    semantic_weight, plasticity, associations, metadata
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    unit.id,
                    unit.label,
                    unit.resolution.value,
                    unit.source_object_id,
                    self._to_json(unit.evidence),
                    unit.activation_weight,
                    unit.semantic_weight,
                    unit.plasticity,
                    self._to_json(unit.associations),
                    self._to_json(unit.metadata),
                ),
            )
        grouped: dict[str, list[CognitiveUnit]] = {}
        for unit in units:
            grouped.setdefault(unit.source_object_id, []).append(unit)
        for object_units in grouped.values():
            if len(object_units) < 2:
                continue
            for unit in object_units:
                self.recalibrate_unit(unit.id, tuple(object_units))

    def _load_units_for_object(self, object_id: str) -> tuple[CognitiveUnit, ...]:
        rows = self._connection.execute(
            """
            SELECT id, label, resolution, source_object_id, evidence,
                   activation_weight, semantic_weight, plasticity, associations, metadata
            FROM cognitive_units
            WHERE source_object_id = ?
            ORDER BY semantic_weight DESC, activation_weight DESC, label ASC
            """,
            (object_id,),
        ).fetchall()
        return tuple(self._row_to_unit(row) for row in rows)

    def _row_to_unit(self, row: sqlite3.Row) -> CognitiveUnit:
        return CognitiveUnit(
            id=row["id"],
            label=row["label"],
            resolution=CognitiveResolution(row["resolution"]),
            source_object_id=row["source_object_id"],
            evidence=tuple(self._from_json(row["evidence"])),
            activation_weight=float(row["activation_weight"]),
            semantic_weight=float(row["semantic_weight"]),
            plasticity=float(row["plasticity"]),
            associations=tuple(self._from_json(row["associations"])),
            metadata=self._from_json(row["metadata"]),
        )

    def _row_to_neighborhood(self, row: sqlite3.Row) -> SemanticNeighborhood:
        return SemanticNeighborhood(
            unit_id=row["unit_id"],
            related_units=tuple(self._from_json(row["related_units"])),
            relation_weights={key: float(value) for key, value in self._from_json(row["relation_weights"]).items()},
            dominant_context=row["dominant_context"],
            inferred_meaning=row["inferred_meaning"],
        )

    def _row_to_calibration(self, row: sqlite3.Row) -> SemanticCalibration:
        return SemanticCalibration(
            before_weights={key: float(value) for key, value in self._from_json(row["before_weights"]).items()},
            after_weights={key: float(value) for key, value in self._from_json(row["after_weights"]).items()},
            activated_context=tuple(self._from_json(row["activated_context"])),
            calibration_reason=row["calibration_reason"],
            confidence=float(row["confidence"]),
        )

    def _save_neighborhood(self, neighborhood: SemanticNeighborhood) -> None:
        self._connection.execute(
            """
            INSERT OR REPLACE INTO semantic_neighborhoods (
                unit_id, related_units, relation_weights, dominant_context, inferred_meaning
            )
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                neighborhood.unit_id,
                self._to_json(neighborhood.related_units),
                self._to_json(neighborhood.relation_weights),
                neighborhood.dominant_context,
                neighborhood.inferred_meaning,
            ),
        )

    def _save_calibration(self, unit_id: str, calibration: SemanticCalibration) -> None:
        self._connection.execute(
            """
            INSERT INTO semantic_calibrations (
                unit_id, before_weights, after_weights, activated_context,
                calibration_reason, confidence, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                unit_id,
                self._to_json(calibration.before_weights),
                self._to_json(calibration.after_weights),
                self._to_json(calibration.activated_context),
                calibration.calibration_reason,
                calibration.confidence,
                datetime.now(UTC).isoformat(),
            ),
        )

    def _unit_has_context(self, unit: CognitiveUnit, context: str) -> bool:
        metadata_text = json.dumps(unit.metadata, ensure_ascii=False).lower()
        evidence_text = " ".join(unit.evidence).lower()
        label_text = unit.label.lower()
        if context == "contrast":
            return any(marker in metadata_text + evidence_text + label_text for marker in ("contrast", "aunque", "pero", "sin embargo"))
        if context == "causal":
            return any(marker in metadata_text + evidence_text + label_text for marker in ("caus", "produce", "genera"))
        return False

    @staticmethod
    def _infer_meaning(
        unit_id: str,
        related_units: tuple[str, ...],
        labels: dict[str, str],
        weights: dict[str, float],
        reason: str,
    ) -> str:
        dominant = related_units[:3]
        related_labels = [labels.get(item, item[:8]) for item in dominant]
        if not related_labels:
            return "Meaning remains weakly specified."
        if reason == "semantic_tension":
            return "Meaning is shaped by tension with " + ", ".join(related_labels) + "."
        if reason == "causal_reinforcement":
            return "Meaning is reinforced through causal context with " + ", ".join(related_labels) + "."
        return "Meaning is associated with " + ", ".join(related_labels) + "."

    def _candidate_rows_for_keywords(
        self,
        keywords: set[str],
        candidate_limit: int,
    ) -> list[sqlite3.Row]:
        if not keywords:
            return []

        placeholders = ", ".join("?" for _ in keywords)
        rows = self._connection.execute(
            f"""
            SELECT o.id, o.raw_text, o.normalized_text, o.weight, o.confidence,
                   o.metadata, o.created_at,
                   COUNT(k.keyword) AS keyword_hits
            FROM object_keywords k
            JOIN cognitive_objects o ON o.id = k.object_id
            WHERE k.keyword IN ({placeholders})
            GROUP BY o.id
            ORDER BY keyword_hits DESC, o.created_at ASC, o.id ASC
            LIMIT ?
            """,
            (*tuple(keywords), candidate_limit),
        ).fetchall()
        return list(rows)

    @classmethod
    def _extract_keywords(cls, *texts: str) -> set[str]:
        keywords: set[str] = set()
        for text in texts:
            for match in cls._word_re.finditer(text):
                keyword = match.group(0).lower()
                if len(keyword) >= 4 and keyword not in cls._stopwords:
                    keywords.add(keyword)
        return keywords

    @staticmethod
    def _jaccard_similarity(source: set[str], target: set[str]) -> float:
        union = source | target
        return len(source & target) / len(union) if union else 0.0

    @staticmethod
    def _to_json(value: object) -> str:
        return json.dumps(value, ensure_ascii=False)

    @staticmethod
    def _from_json(value: str) -> JsonDict | list[str]:
        return json.loads(value)
