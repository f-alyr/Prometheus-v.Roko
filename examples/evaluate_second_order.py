"""Paired interventions on internal operation selection. No hardware measurements."""
from collections import Counter
from random import Random

from micro_cognitive_engine import AssociativeEngine
from micro_cognitive_engine.metacognition import Regulation
from micro_cognitive_engine.regulator import Regulator


def workload(rhythm, write):
    """Natural outcomes: the next event is a lesson or a request for the model."""
    totals = Counter()
    with AssociativeEngine() as engine:
        agent = Regulator(engine, write_enabled=write)
        for size in rhythm:
            for offset in range(size):
                i = totals["steps"]
                assert engine.teach(f"where x{i}", f"x{i} near y{i}")
                report = agent.after_lesson()
                totals["steps"] += 1
                decision = agent.regulation.last
                totals["proposals"] += int(decision["intervention"]["proposal"] is not None)
                totals["changes"] += int(decision["action"] != decision["intervention"]["base_action"])
                totals["early"] += int(report is not None)
                totals["unused"] += int(report is not None and offset+1 < size)
                totals["late"] += int(report is None and offset+1 == size)
            assert agent.require_model()
            assert engine.ask(f"where x{i}").text == f"x{i} near y{i}"
        totals["second_work"] = agent.regulation.second.work
        for event in agent.history():
            if event["family"]=="sleep":
                totals["progress"] += event["progress"]
                totals["operation_cost"] += event["cost"]
    return dict(totals)


def snapshot(source, write=True):
    engine = AssociativeEngine()
    source.db.backup(engine.db)
    return engine, Regulation(engine,write_enabled=write)


def replay(seed, informative=True):
    """Balanced synthetic decisions. Both successors have equal marginal utility.

    Observe both outcomes of the first action. In the informative condition its
    progress predicts which successor works. In the control both always work.
    Both operations have unit cost. The experiment supplies feedback, not rules.
    """
    rng = Random(seed)
    first,other = rng.sample(("defer","sleep"),2)
    actions = first,other
    family = "sleep"
    prefix,target = dict(batch=False),dict(batch=True)
    with AssociativeEngine() as source:
        r = Regulation(source)
        for _ in range(4):
            for bit in (False,True):
                for op in (other,first):
                    r.learn(r.choose(family,prefix,(first,)),bit,1)
                    r.learn(r.choose(family,target,(op,)),not informative or (op==other)==bit,1)
        readings = {}
        for bit in (False,True):
            clone,branch = snapshot(source,False)
            with clone:
                branch.learn(branch.choose(family,prefix,(first,)),bit,1)
                readings[bit] = branch.choose(family,target,actions)["intervention"]["reading"]
        results = []
        for bit in (False,True):
            ready,prior = snapshot(source)
            with ready:
                prior.learn(prior.choose(family,prefix,(first,)),bit,1)
                row = {}
                for mode in ("intact","blocked","permuted"):
                    clone,branch = snapshot(ready,mode!="blocked")
                    with clone:
                        decision = branch.choose(family,target,actions,
                            reading=readings[not bit] if mode=="permuted" else None)
                        ok = not informative or (decision["action"]==other)==bit
                        branch.learn(decision,ok,1)
                        row[mode] = (ok,decision)
                results.append(row)
        # Reverse the useful successor after a successful prefix, retaining all evidence.
        reversal = []
        for _ in range(8):
            r.learn(r.choose(family,prefix,(first,)),True,1)
            decision = r.choose(family,target,actions)
            ok = decision["action"]==first
            r.learn(decision,ok,1)
            reversal.append((ok,decision["intervention"]["applied"]))
        return results,reversal


if __name__ == "__main__":
    for rhythm in ((2,)*12,(3,)*12,(1,2)*10,(2,3)*10,(1,)*8+(4,)*6+(1,)*8):
        print("rhythm",rhythm[:4],len(rhythm))
        for write in (False,True):
            print(write,workload(rhythm,write))
    for informative in (False,True):
        experiments = [replay(seed,informative) for seed in range(10)]
        rows = [row for outcomes,_ in experiments for row in outcomes]
        print("informative",informative,
              {mode:sum(row[mode][0] for row in rows) for mode in rows[0]})
        print("same proposal",sum(row["intact"][1]["intervention"]["proposal"] ==
                                  row["blocked"][1]["intervention"]["proposal"] for row in rows))
        if informative:
            print("reversal: correct, applied", [tuple(map(sum,zip(*period)))
                                                for period in zip(*(rev for _,rev in experiments))])
