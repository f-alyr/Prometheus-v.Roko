"""Synthetic intervention study. Run as a module. No external corpus required."""
from time import process_time_ns
from tracemalloc import start, get_traced_memory, stop
from micro_cognitive_engine import MicroCognitiveEngine


def main() -> None:
    cases = []
    with MicroCognitiveEngine() as m:
        for i in range(16):
            a, b, c, d = (f"{prefix}{i}" for prefix in "abcd")
            m.assimilate(f"{a} es un {b}. {b} es un {c}. {c} es un {d}. "
                         f"{a} no es un z{i}. {a} no es un {c}.", f"base{i}")
            cases.extend([(a,b,"sí"), (b,d,"sí"), (a,c,"conflicto"),
                          (a,f"z{i}","no"), (d,a,"sin evidencia"), (a,d,"sin evidencia")])
        for depth, cold in ((1,True),(3,True),(3,False)):
            def run():
                return [m.reasoner.predict(a,b,depth=depth,cold=cold) for a,b,_ in cases]
            run()
            results = run()
            hits = sum(r.status == case[2] for r,case in zip(results,cases))
            start()
            run()
            peak = get_traced_memory()[1]
            stop()
            t = process_time_ns()
            for _ in range(100):
                run()
            us = (process_time_ns()-t)/100_000/len(cases)
            print(f"depth={depth} cold={cold} hits={hits}/{len(cases)} "
                  f"inspected={sum(r.inspected for r in results)} "
                  f"CPU_us/query={us:.2f} peak_python_bytes/batch={peak}")


if __name__ == "__main__":
    main()
