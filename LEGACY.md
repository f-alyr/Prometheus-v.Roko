# Prometheus v.Roko · Micro Cognitive Engine

Prototipo de inferencia textual asociativa para CPU con memoria SQLite.
Extrae patrones y relaciones de documentos y responde con fragmentos de apoyo.
Usa reglas y similitud léxica. Puede fallar con paráfrasis y la incertidumbre
es heurística. Sin servicios externos ni dependencias de ejecución adicionales.

La versión 0.7 incorpora memoria de diálogo, rectificaciones y lectura por
lotes. [Prueba conversacional y evaluación a ciegas](CONVERSATION.md).

La versión 0.6 explora unidades recurrentes, relaciones y preguntas de
seguimiento. [Prueba de diálogo, evaluación y límites](DISCOVERY.md).

La versión 0.5 aprende construcciones por pares de frases, aísla contextos
y propone preguntas para distinguir candidatos. [Diálogo y ejemplos](SEMANTICS.md).

La versión 0.4 aprende composiciones de relaciones desde frases españolas.
[Sesión de ejemplo, simulación, límites y medición de consumo](LANGUAGE.md).

La versión 0.3 añade conceptos por rasgos compartidos, transferencia de
procedimientos y selección bajo presupuesto. [Ejemplo y resultados](PROCEDURES.md).

La versión 0.2 incorpora clasificación multietapa, predicciones registradas,
corrección y abstención opcional. [Guía de uso y evaluación](ROUTES.md).

## Uso local con Python 3.12

Desde la raíz del repositorio en PowerShell

```powershell
py -3.12 -m pip install -e ".[dev]"
'X se define como una unidad de conocimiento.' | Set-Content -Encoding utf8 ejemplo.txt
py -3.12 -m micro_cognitive_engine --learn ejemplo.txt
py -3.12 -m micro_cognitive_engine --ask "¿Qué es X?"
py -3.12 -m pytest -q
py -3.12 -m micro_cognitive_engine.examples.measure_search
```

La memoria persiste en `prometheus.sqlite` en el directorio actual.
Usa `--db ruta.sqlite` para separar corpus. Cada ingestión agrega contenido.
Los documentos se almacenan en texto claro.

## Coste de recuperación

La búsqueda ordena primero por Jaccard, índice de fragmento e identificador.
Solo reconstruye la evidencia de los objetos seleccionados. En una ejecución
local con SQLite en memoria, 64 candidatos sintéticos y 12 resultados,
las sentencias SQL pasaron de 385 a 73 por búsqueda. En 500 repeticiones
el tiempo medio de CPU pasó de 1,281 a 0,500 ms. El resultado depende del
equipo. La medición cubre solo la búsqueda, excluye la ingestión y no mide
energía ni precisión general.

## Architecture

The minimal flow is:

```text
Input
-> PatternRecognition
-> CognitiveRecognition
-> Association
-> Interpretation
-> Transformation
-> Response
```

The current implementation is intentionally small: it provides typed
dataclasses, operator interfaces, SQLite persistence, and a working pipeline
that enriches input text into cognitive objects.

## Basic usage

```python
from micro_cognitive_engine import MicroCognitiveEngine

engine = MicroCognitiveEngine(db_path="memory.sqlite")
engine.assimilate(
    "X se define como una unidad mínima de conocimiento procesable.",
    source="example",
)
answer = engine.ask("¿Qué es X?")
print(answer)
engine.close()
```

For bounded retrieval and lightweight runtime metrics:

```python
from micro_cognitive_engine import EngineConfig, MicroCognitiveEngine

config = EngineConfig(
    max_chunk_chars=800,
    max_retrieved_chunks=8,
    max_assimilation_batch_size=32,
    similar_candidate_limit=64,
)

engine = MicroCognitiveEngine(db_path="memory.sqlite", config=config)
engine.assimilate(document_text, source="example")
print(engine.last_metrics)
print(engine.ask("¿Qué es X?"))
print(engine.last_metrics)
engine.close()
```

`assimilate()` runs:

```text
InputOperator
-> PatternRecognitionOperator
-> CognitiveRecognitionOperator
-> AssociationOperator
-> InterpretationOperator
-> SQLiteMemoryStore
```

`ask()` runs:

```text
InputOperator on question
-> PatternRecognitionOperator
-> CognitiveRecognitionOperator
-> InterpretationOperator
-> retrieve relevant memory
-> AssociationOperator
-> TransformationOperator
-> ResponseOperator
```

The central model is `CognitiveObject`, a minimal processable knowledge unit.
`InputOperator` converts a raw string document into initial
`list[CognitiveObject]` chunks. After input creation, operators receive
`CognitiveObject` instances, and batch-aware operators can receive
`list[CognitiveObject]`. They return enriched objects with raw and normalized
text, patterns, associations, interpretations, transformations, response hints,
confidence, weight, and metadata.

`InputOperator` chunks by paragraph first, then by configurable maximum length.
Each generated object preserves the original chunk text in `raw_text`, stores a
space-normalized version in `normalized_text`, and records `source`,
`chunk_index`, `char_start`, and `char_end` in metadata.

`CognitiveRecognitionOperator` sits between pattern recognition and association.
It promotes surface patterns into higher-resolution `CognitiveUnit` objects:
`term`, `concept`, `idea`, and `proposition`. Units carry activation weight,
semantic weight, plasticity, evidence, associations, and metadata.

Auxiliary models include:

- `Pattern`
- `Association`
- `Interpretation`
- `Transformation`
- `ResponsePlan`
- `CognitiveUnit`
- `CognitiveResolution`
- `SemanticNeighborhood`
- `SemanticCalibration`

All core models support `to_dict()` and `to_json()` serialization.

`AssociationOperator` connects one or more `CognitiveObject` instances using
simple keyword extraction, Jaccard similarity, co-occurrence, detected pattern
types, and shared candidate concepts. Associations use `source_id`,
`target_id`, `relation_type`, `weight`, and `evidence`.

`InterpretationOperator` assigns functional meaning to one or more objects. It
labels objects as `definition`, `evidence`, `claim`, `question`, `instruction`,
`contrast`, `cause_effect`, or `unknown`. Interpretations use `label`,
`meaning`, `confidence`, `evidence`, and `activated_patterns`.

`TransformationOperator` builds response plans from a user question and
retrieved memory objects. It composes deterministic transformations such as
`document_to_concept_map`, `question_to_intent`, `evidence_to_claim`,
`related_objects_to_answer_plan`, `contrast_to_comparison`, and
`cause_effect_to_explanation`. `ResponsePlan` includes `intent`, `thesis`,
`supporting_objects`, `relations_used`, `uncertainty`, `answer_strategy`, and
`missing_information`. Composition is bounded by `max_depth`.

`ResponseOperator` renders a `ResponsePlan` into text. It does not search
memory or add reasoning; it only expresses the plan using supported formats:
`conceptual_answer`, `relational_answer`, `summary`, `comparison`, and
`unknown_answer`. It cites internal evidence by `chunk_index`, reports
uncertainty, and refuses to answer when no supporting object is available.

`SQLiteMemoryStore` persists complete cognitive objects and their enrichments:
patterns, cognitive units, associations, interpretations, transformations, and
response plans.
It performs an automatic initial SQLite migration and exposes `save_objects`,
`get_object`, `search_by_keyword`, `search_related`, `search_similar_text`, and
`list_objects`. Search and listing methods accept limits so callers can avoid
loading the full memory into RAM.

The semantic memory layer also stores `cognitive_units`,
`semantic_neighborhoods`, and `semantic_calibrations`. Recalibration reinforces
co-occurring units, marks contrastive tension, and strengthens causal context.

## Install

```bash
cd micro_cognitive_engine
python -m pip install -e ".[dev]"
```

## Run tests

```bash
python -m pytest
```

## Run example

```bash
python examples/demo.py
```

## Run benchmark

```bash
python examples/benchmark.py
```

## Project layout

```text
micro_cognitive_engine/
  core/
  operators/
  memory/
  pipeline/
  examples/
  tests/
```

## Design notes

- `dataclasses` are used for cognitive objects.
- SQLite stores observations and lightweight associations.
- Operators are small classes with explicit typed `CognitiveObject` methods.
- The pipeline is deterministic and dependency-free.
- `EngineConfig` bounds retrieved chunks and batch sizes for lower memory use.
- `MicroCognitiveEngine.last_metrics` records elapsed time and approximate
  object counts for the latest operation.
