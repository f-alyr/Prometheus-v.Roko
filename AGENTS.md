# AGENTS.md

## Project

Python 3.12 project for an ultra-light textual inference engine.

## Constraints

- Do not use external LLM APIs.
- Do not use Transformers.
- Avoid heavy runtime dependencies.
- Keep code modular, typed, and testable.
- Use SQLite for persistence.

## Commands

Install development dependencies:

```bash
python -m pip install -e ".[dev]"
```

Run tests:

```bash
python -m pytest
```

Run a minimal example:

```bash
python examples/run_minimal.py
```

Lint/type-check placeholder:

```bash
python -m compileall micro_cognitive_engine
```

