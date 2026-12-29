"""File-backed lookup benchmark. CPU times exclude setup, shutdown and console IO."""
from tempfile import TemporaryDirectory
from pathlib import Path
from time import process_time_ns
from tracemalloc import start, stop, get_traced_memory
from micro_cognitive_engine import MicroCognitiveEngine
from micro_cognitive_engine.conversation import Conversation


def main():
    with TemporaryDirectory() as tmp:
        source = Path(tmp)/"book.txt"
        with source.open("w",encoding="utf8") as f:
            for i in range(5000):
                f.write(f"Persona{i} vive en Ciudad{i}.\n")
        with MicroCognitiveEngine(Path(tmp)/"trial.sqlite") as engine:
            start()
            count = engine.read_text(source)
            peak = get_traced_memory()[1]
            stop()
            c = Conversation(engine)
            predictions = 0
            t = process_time_ns()
            for i in range(10000):
                n = (i*137)%count
                reply = c.reply(f"¿Dónde vive Persona{n}?")
                predictions += reply.casefold()==f"persona{n} vive en ciudad{n}."
            print(count, "records", predictions,"correct / 10000",
                  (process_time_ns()-t)/1e7,"CPU us/turn",peak,"peak Python bytes during ingestion")


if __name__ == "__main__":
    main()
