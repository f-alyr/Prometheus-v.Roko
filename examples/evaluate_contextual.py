"""Independent phase D validation: contextual thresholds, jumps, sleep and index.

Every symbol is generated from the seed. Expected answers come from the generator,
never from the engine. Scores are printed, not asserted; only structural invariants
(consolidation completes, indexed == linear) can make the script fail.

"lambda" is the acceptance threshold. The fixed arm keeps its initial value; the
adaptive arm revises it, per situation, from resolved predictions.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from dataclasses import dataclass, replace
from random import Random
from statistics import median
from string import ascii_lowercase
from time import get_clock_info, process_time_ns

from micro_cognitive_engine import AssociativeEngine

BUDGET = 100_000
SLEEP_BUDGET = 1_000_000
KINDS = ("direct", "join", "bridge", "trap")


@dataclass(frozen=True)
class Probe:
    kind: str
    question: str
    context: tuple[str, ...]
    predicted: str  # Conclusion licensed by the generator's law.
    alternative: str  # Outcome when the law does not hold in a situation.

    @property
    def expected(self) -> str:
        """Under the law; contradictory evidence requires abstention."""
        return "" if self.kind == "trap" else self.predicted


class World:
    """Two chained laws, t = r then s and w = t then v, taught on disjoint nodes."""

    def __init__(self, seed: int, distractors: int = 0, groups: int = 4):
        self.rng = Random(seed)
        self.used: set[str] = set()
        self.cue = self.fresh()
        self.r, self.s, self.t, self.v, self.w = self.many(5)
        self.features = self.many(5)
        self.lessons: list[tuple[str, str]] = []
        for _ in range(groups):
            self.triangle(self.r, self.s, self.t)
            self.triangle(self.t, self.v, self.w)
        for feature in self.features:
            for _ in range(2):
                self.lesson(self.fresh(), feature, self.fresh())
        for _ in range(distractors):
            roles = self.many(3)
            for _ in range(2):
                self.triangle(*roles)

    def fresh(self) -> str:
        while True:
            word = "".join(self.rng.choices(ascii_lowercase, k=8))
            if word not in self.used:
                self.used.add(word)
                return word

    def many(self, n: int) -> list[str]:
        return [self.fresh() for _ in range(n)]

    def query(self, node: str, role: str) -> str:
        return f"{self.cue} {role} {node}"

    def lesson(self, a: str, role: str, b: str) -> None:
        self.lessons.append((self.query(a, role), f"{a} {role} {b}"))

    def triangle(self, left: str, right: str, goal: str) -> None:
        a, b, c = self.many(3)
        self.lesson(a, left, b)
        self.lesson(b, right, c)
        self.lesson(a, goal, c)

    def engine(self, sleep: bool = True) -> AssociativeEngine:
        m = AssociativeEngine()
        for question, answer in self.lessons:
            m.teach(question, answer)
        if sleep:
            report = m.sleep(SLEEP_BUDGET)
            if report["state"] != "ready":
                m.close()
                raise RuntimeError(f"Consolidation did not finish: {report}")
        return m

    def probe(self, kind: str) -> Probe:
        """weak: a bridge whose analogue has one unmatched feature."""
        x, y, z, end, other, u = self.many(6)
        goal = self.t
        context = [f"{x} {self.r} {y}"]
        if kind in ("direct", "join"):
            context.append(f"{y} {self.s} {z}")
            predicted = z
            if kind == "join":
                goal, predicted = self.w, end
                context.append(f"{z} {self.v} {end}")
        elif kind in ("bridge", "weak", "trap"):
            for i, feature in enumerate(self.features[:4]):
                value = self.fresh()
                shown = self.fresh() if kind == "trap" and i == 0 else value
                context += [f"{y} {feature} {value}", f"{u} {feature} {shown}"]
            if kind == "weak":
                context.append(f"{u} {self.features[4]} {self.fresh()}")
            context.append(f"{u} {self.s} {end}")
            predicted = end
        else:
            raise ValueError(kind)
        self.rng.shuffle(context)
        return Probe(kind, self.query(x, goal), tuple(context),
                     f"{x} {goal} {predicted}", f"{x} {goal} {other}")


def grade(text: str, expected: str) -> str:
    if not text:
        return "abstain"
    return "correct" if text == expected else "wrong"


def show(label: str, counts: Counter) -> None:
    print(f"  {label:<38} correct={counts['correct']:4d} wrong={counts['wrong']:4d} "
          f"abstain={counts['abstain']:4d}")


def evaluate_thresholds(seeds: range, trials: int) -> None:
    print("\n[1] Fixed vs adaptive lambda (paired probes, scenes share one engine)")
    print("  Even steps: join probes; odd steps: weakly supported bridges.")
    half = trials // 2
    scenarios = {
        "favorable": [True] * trials,
        "adverse": [False] * trials,
        "favorable->adverse": [True] * half + [False] * (trials - half),
        "adverse->favorable": [False] * half + [True] * (trials - half),
    }
    for rho in (1.0, 0.7):
        totals: dict[tuple[str, str], Counter] = defaultdict(Counter)
        finals: dict[str, list[float]] = defaultdict(list)
        initial = 0.0
        for seed in seeds:
            world = World(seed)
            with world.engine() as m:
                skipped = Counter()
                initial = m.threshold("untouched")
                for step in range(trials):
                    for scene, holds in scenarios.items():
                        probe = world.probe("weak" if step % 2 else "join")
                        actual = probe.predicted if holds[step] else probe.alternative
                        fixed = m.ask(probe.question, context=probe.context,
                                      acceptance=initial, budget=BUDGET)
                        adaptive = m.ask(probe.question, context=probe.context,
                                         situation=scene, record=True, budget=BUDGET)
                        # Independent arm. Every fourth abstention is re-examined.
                        test_scene = "retry:"+scene
                        retry = m.ask(probe.question, context=probe.context,
                                      situation=test_scene, record=True, budget=BUDGET)
                        if not retry.text:
                            skipped[scene] += 1
                            if skipped[scene]%4 == 0:
                                retry = m.ask(probe.question, context=probe.context, acceptance=0,
                                              situation=test_scene, record=True, budget=BUDGET)
                        totals[scene,"retry"][grade(retry.text,actual)] += 1
                        if retry.trial is not None:
                            m.resolve(retry.trial,actual,rho)
                        totals[scene, "fixed"][grade(fixed.text, actual)] += 1
                        totals[scene, "adaptive"][grade(adaptive.text, actual)] += 1
                        # Feedback exists only for predictions actually issued.
                        if adaptive.trial is not None:
                            m.resolve(adaptive.trial, actual, rho)
                for scene in scenarios:
                    finals[scene].append(m.threshold(scene))
        print(f"  rho={rho} initial lambda={initial:.3f}")
        for scene in scenarios:
            show(f"{scene} / fixed", totals[scene, "fixed"])
            show(f"{scene} / adaptive", totals[scene, "adaptive"])
            show(f"{scene} / retry", totals[scene, "retry"])
            print(f"    aggregate diagnostic (not the local cutoff): mean={sum(finals[scene]) / len(finals[scene]):.3f}")


def evaluate_ablations(seeds: range, trials: int) -> None:
    print("\n[2] Jumps on/off and sleep/no sleep (paired probes, initial lambda)")
    print("  For 'trap' probes abstention is the desired result.")
    arms = ("sleep+jumps", "sleep, no jumps", "no sleep")
    totals: dict[tuple[str, str], Counter] = defaultdict(Counter)
    for seed in seeds:
        world = World(seed)
        with world.engine() as rested, world.engine(sleep=False) as awake:
            settings = {arms[0]: (rested, True), arms[1]: (rested, False),
                        arms[2]: (awake, True)}
            for kind in KINDS:
                for _ in range(trials):
                    probe = world.probe(kind)
                    for arm, (m, jumps) in settings.items():
                        result = m.ask(probe.question, context=probe.context,
                                       jumps=jumps, budget=BUDGET)
                        totals[kind, arm][grade(result.text, probe.expected)] += 1
            for question, answer in world.lessons[:trials]:
                for arm, (m, jumps) in settings.items():
                    result = m.ask(question, jumps=jumps, budget=BUDGET)
                    totals["recall", arm][grade(result.text, answer)] += 1
    for kind in (*KINDS, "recall"):
        for arm in arms:
            show(f"{kind} / {arm}", totals[kind, arm])


def cpu_us(m: AssociativeEngine, probes: list[Probe], indexed: bool, minimum_ms: int) -> float:
    """Repeat the batch until CPU time dwarfs the coarse Windows clock tick."""
    count = 0
    began = process_time_ns()
    while True:
        for probe in probes:
            m.ask(probe.question, context=probe.context, indexed=indexed, budget=BUDGET)
        count += len(probes)
        elapsed = process_time_ns() - began
        if elapsed >= minimum_ms * 1_000_000:
            return elapsed / count / 1000


def evaluate_index(seed: int, trials: int, minimum_ms: int) -> int:
    print("\n[3] Indexed vs linear rule search")
    print(f"  CPU clock resolution: {get_clock_info('process_time').resolution * 1000:.3f} ms; "
          "whole ask() is timed, median of 5 alternating rounds")
    mismatches = 0
    for distractors in (0, 16, 48):
        world = World(seed, distractors)
        began = process_time_ns()
        engine = world.engine()
        build_ms = (process_time_ns() - began) / 1e6
        with engine as m:
            probes = [world.probe(kind) for kind in (*KINDS, "weak") for _ in range(trials)]
            differing = exhausted = 0
            costs = [0, 0]
            for probe in probes:
                fast = m.ask(probe.question, context=probe.context, indexed=True, budget=BUDGET)
                slow = m.ask(probe.question, context=probe.context, indexed=False, budget=BUDGET)
                # Cost is the only field allowed to differ: linear search visits more rules.
                differing += replace(fast, cost=0) != replace(slow, cost=0)
                exhausted += "budget" in (fast.state, slow.state)
                costs[0] += fast.cost
                costs[1] += slow.cost
            mismatches += differing + exhausted
            sample = probes[::max(1, trials // 2)]
            times: dict[bool, list[float]] = {True: [], False: []}
            for turn in range(5):
                for indexed in ((True, False) if turn % 2 == 0 else (False, True)):
                    times[indexed].append(cpu_us(m, sample, indexed, minimum_ms))
            print(f"  rules={len(m.inspect()['rules']):3d} teach+sleep={build_ms:.1f} ms CPU "
                  f"probes={len(probes)} different={differing} exhausted={exhausted}")
            print(f"    mean cost indexed={costs[0] / len(probes):.1f} "
                  f"linear={costs[1] / len(probes):.1f}; "
                  f"CPU us/query indexed={median(times[True]):.1f} "
                  f"linear={median(times[False]):.1f}")
    return mismatches


def positive(value: str) -> int:
    number = int(value)
    if number < 1:
        raise argparse.ArgumentTypeError("must be at least 1")
    return number


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--seed", type=int, default=90417, help="first seed")
    parser.add_argument("--worlds", type=positive, default=5, help="consecutive seeds")
    parser.add_argument("--trials", type=positive, default=20, help="probes per condition")
    parser.add_argument("--cpu-ms", type=positive, default=250, help="minimum CPU per timing")
    args = parser.parse_args()
    seeds = range(args.seed, args.seed + args.worlds)
    print(f"seeds={seeds.start}..{seeds.stop - 1} trials={args.trials}")
    began = process_time_ns()
    evaluate_thresholds(seeds, args.trials)
    evaluate_ablations(seeds, args.trials)
    mismatches = evaluate_index(args.seed, args.trials, args.cpu_ms)
    print(f"\nTotal CPU: {(process_time_ns() - began) / 1e9:.2f} s")
    print("Indexed/linear equivalence:", "PASS" if mismatches == 0 else f"FAIL ({mismatches})")
    return int(mismatches != 0)


if __name__ == "__main__":
    raise SystemExit(main())
