"""Prequential, synthetic evaluation of two competing procedures."""
from time import process_time_ns
from statistics import mean
from micro_cognitive_engine import MicroCognitiveEngine


def prepare(m: MicroCognitiveEngine) -> None:
    for i in range(2):
        m.assimilate(f"a{i}|directo|c{i}. a{i}|paso|b{i}. b{i}|final|c{i}.")
        m.skills.teach("destino",f"a{i}",f"c{i}")
    for i in range(64):
        m.assimilate(f"p{i}|directo|d{i}. p{i}|paso|q{i}. q{i}|final|f{i}.", f"escena{i}")


def evaluate(mode: str, *, reverse: bool = False) -> dict:
    with MicroCognitiveEngine() as m:
        prepare(m)
        hits, errors, scores, blind, costs = [], [], [], [], []
        # Measure read-only selection separately after the intervention.
        for i in range(64):
            policy = "cheap" if mode == "cheap" else "adaptive"
            if mode == "probe" and i % 8 == 7:
                policy = "explore"
            plan = m.skills.solve("destino", f"p{i}", budget=12, policy=policy, record=True)
            assert plan.trial and plan.cost <= 12
            # Reveal the target only after the prediction has been saved.
            target = f"f{i}" if (i < 32) != reverse else f"d{i}"
            ok = m.skills.resolve(plan.trial, target)
            history = errors[-8:]
            baseline = (1 + sum(history))/(2 + len(history))
            hits.append(int(ok))
            errors.append(int(not ok))
            scores.append((plan.risk-errors[-1])**2)
            blind.append((baseline-errors[-1])**2)
            costs.append(plan.cost)
        started = process_time_ns()
        for _ in range(128):
            for i in range(64):
                m.skills.solve("destino", f"p{i}", budget=12,
                               policy="cheap" if mode == "cheap" else
                               "explore" if mode == "probe" and i % 8 == 7 else "adaptive")
        elapsed = (process_time_ns()-started)/(8192*1000)
        return dict(mode=mode, reverse=reverse, before=sum(hits[:32]), after=sum(hits[32:]),
                    units=sum(costs), brier=round(mean(scores),4),
                    blind=round(mean(blind),4), cpu_us=round(elapsed,1))


if __name__ == "__main__":
    for mode in ("cheap","adaptive","probe"):
        for reverse in (False, True):
            print(evaluate(mode, reverse=reverse))
