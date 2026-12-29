from __future__ import annotations

from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
WORKSPACE_ROOT = PROJECT_ROOT.parent
sys.path.insert(0, str(WORKSPACE_ROOT))

from micro_cognitive_engine import CognitiveEngine
from micro_cognitive_engine.memory import SQLiteMemoryStore


def main() -> None:
    with SQLiteMemoryStore(":memory:") as memory:
        engine = CognitiveEngine(memory=memory)
        result = engine.process("What can a tiny cognitive engine notice?")
        print(result.response_hints[-1].message)
        print(result.to_json())


if __name__ == "__main__":
    main()
