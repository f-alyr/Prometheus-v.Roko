"""Pilot fixed before measurement. Run from package parent with python -m micro_cognitive_engine.examples.sleep_pilot."""
import json
from collections import Counter
from random import Random

from micro_cognitive_engine import AssociativeEngine
from micro_cognitive_engine.associative import Meter
from micro_cognitive_engine.metacognition import Regulation
from micro_cognitive_engine.examples.sleep_macro import Macro

ARMS = ("current", "no_sleep", "sleep")
CASES = ("strict", "complete", "ambiguous", "reversal")


def world(seed, domain, case):
    rng = Random(f"{seed}/{domain}")
    def label():
        return str(rng.getrandbits(80))
    x,y,z,a,b,c,d = [label() for _ in range(7)]
    start = {x:False}
    ends = {a:{x:True}, b:{y:True} if case!="ambiguous" else {x:False,z:True}}
    if case=="ambiguous":
        ends[a],ends[b] = {y:True},{z:True}
    # Counterbalance the advantageous transformation across seeds.
    good = (a,b)[(seed%2) ^ (case=="reversal")]
    return start,ends,{a:c,b:d},good,tuple(rng.sample([a,b],2))


def run(seed, case, arm):
    cost = Counter(training=0, sleep=0, retrieval=0, execution=0)
    macro = Macro() if arm!="current" else None

    def step(r,start,ops,phase,reflect=False):
        before = r.second.work
        choice = r.choose("query",start,ops,reflect=reflect)
        cost[phase] += choice["work"] + choice.get("reflection",{}).get("work",0)
        return choice,before

    def settle(r,pair,ok,end,phase):
        choice,before = pair
        r.learn(choice,ok,1,successor=end)
        cost[phase] += 1 + r.second.work-before

    def teach(r,w,partial):
        start,ends,finish,good,order = w
        for _ in range(2):
            for a in order:
                settle(r,step(r,start,(a,),"training"),False,ends[a],"training")
                if not partial:
                    settle(r,step(r,ends[a],(finish[a],),"training"),a==good,None,"training")

    def act(r,w,use,phase):
        start,ends,finish,good,order = w
        guess = None
        if use is not None:
            meter = Meter(4360)
            guess = use.propose(r,start,order,meter)
            cost["retrieval"] += meter.used
        pair = step(r,start,(guess,) if guess else order,phase,not guess)
        a = pair[0]["action"]
        settle(r,pair,False,ends[a],phase)
        # The second operation is forced in every arm; only the first is predicted.
        terminal = step(r,ends[a],(finish[a],),phase,phase=="training")
        ok = a==good
        settle(r,terminal,ok,None,phase)
        if guess:
            use.feedback(ok)
            cost["retrieval"] += 1
        return dict(ok=ok,shortcut=bool(guess),
                    planned=bool(pair[0].get("reflection",{}).get("selected")))

    with AssociativeEngine() as source:
        r = Regulation(source)
        for i in range(2):
            w = world(seed,f"source{i}","complete")
            teach(r,w,False)
            assert act(r,w,None,"training")["ok"]
        if arm=="sleep":
            meter = Meter(4360)
            macro.sleep(r,meter)
            cost["sleep"] = meter.used
    with AssociativeEngine() as target:
        r = Regulation(target)
        w = world(seed,"target",case)
        teach(r,w,case in ("strict","ambiguous"))
        first = act(r,w,macro,"execution")
        retry = act(r,w,macro,"execution") if case=="reversal" else None
    return dict(first=first,retry=retry,cost=dict(cost),total=sum(cost.values()))


def preference(rows):
    # A separate matched-choice probe, not a reward for producing a simulation.
    with AssociativeEngine() as engine:
        r = Regulation(engine)
        state = {"reflected":True}
        modes = ("defer","sleep")
        def pick():
            return r.choose("sleep",state,modes)["action"]
        before = pick()
        for group in rows:
            for mode,arm in zip(modes,("no_sleep","sleep")):
                trial = group[arm]
                done = (trial["retry"] or trial["first"])["ok"]
                r.learn(r.choose("sleep",state,(mode,)),done,trial["total"])
        return [before,pick()]


def evaluate():
    result = {}
    for case in CASES:
        rows = [{arm:run(seed,case,arm) for arm in ARMS} for seed in range(20)]
        summary = {}
        for arm in ARMS:
            trials = [row[arm] for row in rows]
            summary[arm] = dict(
                correct=sum(t["first"]["ok"] for t in trials),
                shortcuts=sum(t["first"]["shortcut"] for t in trials),
                retry_planned=sum(bool(t["retry"] and t["retry"]["planned"]) for t in trials),
                retry_correct=sum(bool(t["retry"] and t["retry"]["ok"]) for t in trials),
                cost={k:sum(t["cost"][k] for t in trials) for k in trials[0]["cost"]},
                total=sum(t["total"] for t in trials))
        result[case] = dict(summary=summary,preference=preference(rows),trials=rows)
    return result


if __name__=="__main__":
    print(json.dumps(evaluate()))
