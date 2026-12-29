"""Blind transfer test: two independent source domains, a partial target and controls."""
from collections import Counter
from random import Random

from micro_cognitive_engine import AssociativeEngine


def run(seed, sources=2, broken=False, refute=False):
    rng = Random(seed)
    names = iter(rng.sample([f"n{i}" for i in range(10000)], 100))
    with AssociativeEngine() as engine:
        for domain in range(sources+1):
            left, right, goal = (next(names) for _ in range(3))
            target = domain == sources
            for i in range(2):
                x, y, z = (next(names) for _ in range(3))
                facts = [(x,left,y), (y,right,z), (x,goal,z)]
                if target and i:
                    facts[-1] = (next(names),goal,next(names))
                    if broken:
                        facts[1] = (next(names),right,z)
                for a,r,b in facts:
                    engine.teach(f"which {r} {a}", f"{a} {r} {b}")
        engine.sleep()
        question = f"which {goal} {x}"
        prompt = engine.initiative().question
        if prompt is None:
            return "silent"
        if prompt.text != question:
            return "other"
        if engine.db.execute("SELECT count(*) FROM m9_trial").fetchone()[0]:
            raise AssertionError("Asking registered a prediction")
        proposed = engine.ask(question)
        if proposed.state != "hypothesis" or proposed.text != f"{x} {goal} {z}":
            return "unexpected"
        actual = next(names) if refute else z
        engine.observe(f"{x} {goal} {actual}")
        engine.sleep()
        a,b,c = (next(names) for _ in range(3))
        fresh = engine.ask(f"which {goal} {a}", context=[f"{a} {left} {b}",f"{b} {right} {c}"])
        if refute:
            return "withdrawn" if fresh.state == "unknown" and not engine.initiative().question else "unexpected"
        return "confirmed" if fresh.text == f"{a} {goal} {c}" else "unexpected"


if __name__ == "__main__":
    for sources, broken, refute in [(1, False, False), (2, True, False),
                                    (2, False, False), (2, False, True)]:
        print(sources, broken, refute, Counter(run(seed, sources, broken, refute)
                                              for seed in range(50)))
