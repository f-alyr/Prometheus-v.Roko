"""Count SQL statements for a fixed retrieval workload."""
from time import process_time
from micro_cognitive_engine.memory import SQLiteMemoryStore
from micro_cognitive_engine.core import CognitiveObject


def main() -> None:
    with SQLiteMemoryStore(":memory:") as store:
        store.save_objects([
            CognitiveObject(id=f"c{i:02}", raw_text=f"memoria contexto dato{i}")
            for i in range(64)
        ])
        statements: list[str] = []
        store._connection.set_trace_callback(statements.append)
        result = store.search_similar_text("memoria contexto", limit=12)
        store._connection.set_trace_callback(None)
        assert len(result) == 12
        start = process_time()
        for _ in range(500):
            store.search_similar_text("memoria contexto", limit=12)
        print(f"SQL/query={len(statements)}, CPU ms/query={(process_time()-start)*2:.3f}")


if __name__ == "__main__":
    main()
