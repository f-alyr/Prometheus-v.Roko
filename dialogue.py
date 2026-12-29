"""A local dialogue. No background service and no polling between inputs."""
from concurrent.futures import ThreadPoolExecutor
from collections.abc import Callable

from .pipeline import MicroCognitiveEngine


def dialogue(engine: MicroCognitiveEngine, budget: int = 8, *, delay: float = 2.0,
             receive: Callable[[], str] = input, emit: Callable[[str], None] = print) -> None:
    """Let stdin wait on a worker. All SQLite access stays on the owning thread."""
    emit("Escribe una observación o pregunta. /salir termina la sesión.")
    with ThreadPoolExecutor(max_workers=1) as reader:
        while True:
            pending = reader.submit(receive)
            try:
                try:
                    line = pending.result(timeout=delay)
                except TimeoutError:
                    count = engine.semantics.rest(min(8,budget))
                    if count:
                        emit(f"Patrones revisados en pausa: {count}")
                    line = pending.result()
            except EOFError:
                return
            text = line.strip()
            if text == "/salir":
                return
            if not text:
                continue
            if text.endswith("?"):
                emit(engine.ask(text,budget=budget))
            else:
                engine.assimilate(text,source="dialogue")
                emit("Observación registrada.")
