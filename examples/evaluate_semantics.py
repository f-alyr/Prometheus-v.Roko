"""Hold out entity pairs, introduce a counterexample, then retest prior learning."""
from micro_cognitive_engine import MicroCognitiveEngine


def main() -> None:
    with MicroCognitiveEngine() as m:
        for i in range(24):
            for j in range(2):
                a,b = f"x{i}z{j}",f"y{i}z{j}"
                m.assimilate(f"{a} r{i} {b}. {b} recibe forma{i} de {a}.",f"base{i}")
            m.assimilate(f"t{i} recibe forma{i} de s{i}.",f"probe{i}")

        def score():
            return sum(m.language.read(f"s{i}",f"r{i}").answer == f"t{i}" for i in range(24))

        print("before", score())
        for _ in range(3):
            print("reviewed",m.semantics.rest(8),"correct",score())
        for i in range(24):
            m.assimilate(f"s{i} r{i} u{i}.",f"novel{i}")
        print("conflicts",sum(m.language.read(f"s{i}",f"r{i}").status=="ambigüedad"
                             for i in range(24)))
        for i in range(24):
            m.reasoner.retract(f"novel{i}")
        print("after_retraction",score())


if __name__ == "__main__":
    main()
