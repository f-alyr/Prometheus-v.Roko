"""Does a distant continuation change which projection is explored first?"""
from collections import Counter
from random import Random
from micro_cognitive_engine import AssociativeEngine


def trial(seed, preferred, length, connected):
    roles = Random(seed).sample([f"r{i}" for i in range(1000)], length+3)
    goal, a, b, tail, other, *common = roles
    assert len(common) == length-2
    with AssociativeEngine() as engine:
        for branch, first in enumerate((a, b)):
            for i in range(2):
                nodes = [f"n{branch}{i}x{j}" for j in range(length+1)]
                steps = [first, *common, tail if branch == preferred else other]
                for j, role in [*enumerate(steps), (0, goal)]:
                    engine.teach(f"ask {role} {nodes[j]}", f"{nodes[j]} {role} {nodes[j+1]}")
        assert engine.sleep()["state"] == "ready"
        question = f"ask {goal} fresh"
        scene = [f"fresh {role} v1" for role in (a, b)]
        for fact in scene:
            answer = engine.ask(question, context=[fact], record=True)
            engine.resolve(answer.trial, "wrong")
        scene.extend(f"v{i} {role} v{i+1}" for i, role in enumerate(common, 1))
        start = f"v{length-1}" if connected else "away"
        scene.append(f"{start} {tail} unseen")
        for _ in range(8):
            ans = engine.ask(question, context=scene, depth=length, record=True)
            if ans.trial:
                chosen, = [d for d in ans.decisions if d.reconsidered]
                return chosen.destination.split()[1] == (a,b)[preferred]
        return None


if __name__ == "__main__":
    for length in (3, 4, 5):
        for connected in (False, True):
            print(length, connected, Counter(trial(i, p, length, connected)
                                            for i in range(10) for p in (0, 1)))
