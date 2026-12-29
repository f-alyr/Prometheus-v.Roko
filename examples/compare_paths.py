"""Paired counterfactual: swap the learned continuation, keeping support fixed."""
from collections import Counter
from random import Random
from micro_cognitive_engine import AssociativeEngine


def probe(seed: int, preferred: int, reverse: bool = False, connected: bool = True):
    rng = Random(seed)
    goal, a, b, tail, out, other_tail, other_out = rng.sample([f"r{i}" for i in range(1000)], 7)
    roles = (a,b)
    with AssociativeEngine() as m:
        for i,role in enumerate(roles):
            for n in range(2):
                x,y,z = [f"{prefix}{i}{n}" for prefix in "xyz"]
                facts = [(x,goal,y),(x,role,y)]
                if i==preferred:
                    facts.extend([(y,tail,z),(x,out,z)])
                else:
                    facts.extend([(y,other_tail,z),(x,other_out,z)])
                for start,r,end in facts:
                    m.teach(f"ask {r} {start}",f"{start} {r} {end}")
        m.sleep()
        q = f"ask {goal} new"
        for r in roles:
            ans = m.ask(q, context=[f"new {r} middle"], record=True)
            m.resolve(ans.trial,"other")
        start = "middle" if connected else "unrelated"
        context = [f"new {r} middle" for r in roles]+[f"{start} {tail} unseen"]
        if reverse:
            context.reverse()
        for _ in range(8):
            ans = m.ask(q,context=context,record=True)
            if ans.trial:
                jump, = [j for j in ans.decisions if j.reconsidered]
                return jump.destination.split()[1]==roles[preferred],ans.cost
        return None,ans.cost


if __name__=="__main__":
    for connected in (False, True):
        rows = [probe(seed, i, rev, connected)
                for seed in range(25) for i in range(2) for rev in (False, True)]
        print("connected", connected, Counter(result for result, _ in rows),
              "peak probe cost", max(cost for _, cost in rows))
