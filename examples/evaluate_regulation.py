"""Paired evaluation against plain ask on the same evidence, without timing hardware."""
from collections import Counter

from micro_cognitive_engine.examples.evaluate_contextual import BUDGET, KINDS, World
from micro_cognitive_engine.regulator import Regulator


def evaluate(seeds=5, rounds=10):
    totals = Counter()
    per_kind = {}
    for seed in range(seeds):
        world = World(90600 + seed)
        with world.engine() as engine:
            agent = Regulator(engine, query_budget=BUDGET)
            for i in range(rounds):
                q, fact = world.lessons[i % len(world.lessons)]
                rows = [("recall", q, (), fact), ("repeat", q, (), fact)]
                for kind in KINDS:
                    case = world.probe(kind)
                    rows.append((kind, case.question, case.context, case.expected))
                rows.append(("conflict", q, (fact.rsplit(" ", 1)[0]+" "+world.fresh(),), ""))
                for kind, question, context, expected in rows:
                    plain = engine.ask(question, context=context, budget=BUDGET)
                    overhead = agent.regulation.second.work
                    previous = agent.regulation.last
                    actual = agent.ask(question, context=context, budget=BUDGET)
                    decision = agent.regulation.last
                    work = decision["work"] if decision is not previous else 0
                    stats = Counter(cases=1, control=work, second=agent.regulation.second.work-overhead, plain=plain.cost, regulated=actual.cost,
                                    wrong=int(actual.text != expected),
                                    changed=int((actual.state, actual.text, actual.gaps) !=
                                                (plain.state, plain.text, plain.gaps)),
                                    exhausted=int(actual.state == "budget"))
                    totals.update(stats)
                    per_kind.setdefault(kind, Counter()).update(stats)
    return per_kind, totals


if __name__ == "__main__":
    groups, summary = evaluate()
    for kind, counts in groups.items():
        print(kind, dict(counts))
    print("total", dict(summary))
