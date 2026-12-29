"""Controlled transfer after the kernel has been frozen."""
from random import Random
from time import process_time_ns
from tracemalloc import start, stop, get_traced_memory
from micro_cognitive_engine import AssociativeEngine


def experiment(seed, mode):
    rng = Random(seed)
    vocabulary = iter(rng.sample(range(10000,99999),512))
    def fresh():
        return f"t{next(vocabulary)}"
    cue,r,s,t,v,w = [fresh() for _ in range(6)]
    def query(x,role):
        return f"{cue} {role} {x}"
    def fact(x,role,y):
        return f"{x} {role} {y}"
    def teach(m,a,op,b):
        m.teach(query(a,op),fact(a,op,b))

    with AssociativeEngine() as m:
        training = [[fresh() for _ in range(7)] for _ in range(4)]
        for i,(a,b,c,d,e,f,g) in enumerate(training):
            alt = training[(i+1)%4]
            teach(m,a,r,b)
            teach(m,b,s,c)
            teach(m,a,t,alt[2] if mode=="shuffle" else c)
            teach(m,d,t,e)
            teach(m,e,v,f)
            teach(m,d,w,alt[5] if mode=="shuffle" else f)
            if mode not in {"unseen","unguarded"}:
                m.observe(fact(d,r,g))
                m.observe(fact(g,s,e))
        if mode!="awake":
            assert m.sleep()["state"]=="ready"
        frozen = m.db.total_changes
        hits = wrong = withheld = bridged = 0
        for _ in range(20):
            a,b,c,d = [fresh() for _ in range(4)]
            context = [fact(a,r,b),fact(b,s,c),fact(c,v,d)]
            opts = dict(strict=True,analogy=mode!="no_transfer",meta=mode!="unguarded",
                        inquiry=mode!="no_inquiry",budget=512)
            q = query(a,w)
            result = m.ask(q,context=context,**opts)
            expected = fact(a,w,d)
            hits += result.text==expected
            wrong += bool(result.text and result.text!=expected)
            gap = m.ask(q,context=context[::2],**opts)
            withheld += not gap.text
            # The teacher discloses only the missing link if asked for that link.
            if query(b,s) in gap.gaps:
                follow = m.ask(q,context=[*context[::2],context[1]],**opts)
                bridged += follow.text==expected
        assert frozen==m.db.total_changes
        return hits,wrong,withheld,bridged


def main():
    for mode in ("awake","sleep","shuffle","no_transfer","no_inquiry","unseen","unguarded"):
        results = [experiment(seed,mode) for seed in range(5)]
        print(mode, "correct, wrong, missing-abstentions, repaired",tuple(map(sum,zip(*results))))
    with AssociativeEngine() as m:
        for i in range(4):
            for a,r,b in (("a","p","b"),("b","q","c"),("a","r","c")):
                m.teach(f"z {r} {a}{i}", f"{a}{i} {r} {b}{i}")
        start()
        report = m.sleep()
        peak = get_traced_memory()[1]
        stop()
        print("consolidation",report,"peak Python bytes",peak)
        args = ("z r u",)
        observations = ("u p v","v q w")
        assert m.ask(*args,context=observations).text=="u r w"
        began = process_time_ns()
        for _ in range(10000):
            m.ask(*args,context=observations)
        print("CPU us / warm two-step query",(process_time_ns()-began)/1e7)


if __name__=="__main__":
    main()
