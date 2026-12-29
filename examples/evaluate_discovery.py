"""Seeded controls for discovery. Synthetic roles and boundaries are scored after fitting."""
from random import Random
from statistics import mean
from time import process_time_ns
from tracemalloc import start, get_traced_memory, stop

from micro_cognitive_engine import MicroCognitiveEngine
from micro_cognitive_engine.memory.discovery import segment


def boundaries(parts):
    result = set()
    end = 0
    for token in parts[:-1]:
        end += len(token)
        result.add(end)
    return result


def evaluate(seed):
    rng = Random(seed)
    lexicon = ["".join(rng.sample("abcdefghijklmnopqrstuvwxyz",rng.randint(3,7))) for _ in range(12)]
    training = "".join(rng.choices(lexicon,k=160))
    held = rng.choices(lexicon,k=60)
    truth = boundaries(held)
    shuffled = list(training)
    rng.shuffle(shuffled)
    def f1(data):
        predicted = boundaries(segment(data,"".join(held)))
        return 2*len(predicted & truth)/(len(predicted)+len(truth))
    return f1(training), f1("".join(shuffled))


def main():
    runs = [evaluate(i) for i in range(5)]
    print("F1",runs, "means",[round(mean(col),3) for col in zip(*runs)])
    with MicroCognitiveEngine() as m:
        for i in range(24):
            m.assimilate(f"X{i} pone en marcha Y{i}. Y{i} da paso a Z{i}.")
            if i<12:
                m.assimilate(f"X{i} hace surgir Z{i}.")
        start()
        view = m.discovery.build()
        peak = get_traced_memory()[1]
        stop()
        hits = reverse = 0
        for i in range(12,24):
            path = view.predict(f"x{i}","hace surgir")
            hits += bool(path and path[-1]==f"z{i}")
            reverse += bool(view.predict(f"z{i}","hace surgir"))
        t = process_time_ns()
        for _ in range(4096):
            m.discovery.build().predict("x23","hace surgir")
        print("hits",hits,"reverse",reverse,"peak_bytes",peak,
              "warm CPU us", round((process_time_ns()-t)/4096000,2))


if __name__ == "__main__":
    main()
