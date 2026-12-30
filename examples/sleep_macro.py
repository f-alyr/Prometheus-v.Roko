"""Proof of concept: compress successful two-step routes into name-free relational macros.

An operation is described only by how it changes the traits of a state, so a sequence
learned in one domain can suggest a first step in another one. Regulations are only read.
"""
from __future__ import annotations

from collections import defaultdict
import json

from micro_cognitive_engine.associative import Meter
from micro_cognitive_engine.metacognition import Regulation
from micro_cognitive_engine.second_order import induce

FAMILY = "query"


def _effect(start: dict[str,bool], end: dict[str,bool] | None, meter: Meter) -> dict:
    """Observable change of a state. Names, progress and cost never enter it."""
    after = start if end is None else end
    meter.take(1+len(start)+len(after))
    kept = start.keys() & after.keys()
    return dict(successor=end is not None,changes=after!=start,
                activated=sum(after[k] and not start[k] for k in kept),
                deactivated=sum(start[k] and not after[k] for k in kept),
                appeared=len(after.keys()-start.keys()),
                disappeared=len(start.keys()-after.keys()))


def _signature(effect: dict) -> str:
    return json.dumps(effect,sort_keys=True)


def _read(r: Regulation, meter: Meter):
    """Observed transitions, and the distinct ends of each exact start and action."""
    rows = r._observations(FAMILY)
    meter.take(len(rows))
    ends = defaultdict(list)
    for row in rows:
        seen = ends[frozenset(row["start"].items()),row["action"]]
        if row["end"] not in seen:
            seen.append(row["end"])
    return {row["id"]:row for row in rows},ends


def _is_pair(one: dict, two: dict) -> bool:
    """A reached subgoal immediately followed by the completion its plan anticipated."""
    if (one["status"],two["status"])!=("reached","completed") or two["choice"]!=one["choice"]+1:
        return False
    if not all(t["selected"] and t["outcome"] and t["outcome"]["kind"]=="observed" for t in (one,two)):
        return False
    steps = one["selected"]["steps"]
    return (len(steps)==2 and two["selected"]["steps"]==steps[1:] and
            one["goal"]==two["question"]["signals"] and
            one["outcome"]["progress"] is False and two["outcome"]["progress"] is True)


class Macro:
    """Relational two-step rules of one agent, learned asleep and proposed awake."""

    def __init__(self) -> None:
        self.rules: list[dict] = []
        self._retired: set[str] = set()  # Old evidence cannot restore a failed rule.
        self._pending: str | None = None

    def sleep(self, r: Regulation, meter: Meter) -> None:
        """Replace the rules with those that recur in the retained traces of `r`."""
        traces = [t for t in reversed(r.traces()) if t["question"]["family"]==FAMILY]
        meter.take(len(traces))
        by_id,ends = _read(r,meter)

        def effect(trace):
            """Effect of the executed step, if its episode is retained and uncontradicted."""
            row = by_id.get(trace["outcome"]["episode"])
            if (row is None or row["start"]!=trace["question"]["signals"] or
                    row["action"]!=trace["selected"]["steps"][0] or
                    row["end"]!=trace["outcome"]["successor"] or
                    len(ends[frozenset(row["start"].items()),row["action"]])!=1):
                return None
            return _effect(row["start"],row["end"],meter)

        rows = []
        used: set[int] = set()
        for one,two in zip(traces,traces[1:]):
            meter.take()
            if not _is_pair(one,two):
                continue
            first,second = effect(one),effect(two)
            ids = {t["outcome"]["episode"] for t in (one,two)}
            if first is None or second is None or len(ids)!=2 or ids & used:
                continue
            used |= ids
            rows.append(dict(
                family=FAMILY,first=_signature(first),action=_signature(second),
                prior=one["outcome"]["episode"],episode=two["outcome"]["episode"],start={},
                state=dict(self={k:bool(v) for k,v in first.items()},signals={}),
                spent=one["outcome"]["cost"],progress=True,cost=two["outcome"]["cost"]))
        self.rules = [rule for rule in induce(rows,meter) if rule["steps"][0] not in self._retired]
        self._pending = None

    def propose(self, r: Regulation, signals: dict[str,bool], actions: tuple[str,...],
                meter: Meter) -> str | None:
        """The only admissible action whose local effect starts a rule, or None."""
        self._pending = None
        meter.take(len(self.rules))
        firsts = [rule["steps"][0] for rule in self.rules]
        known = {s for s in firsts if firsts.count(s)==1}  # Two continuations are ambiguous.
        if not known:
            return None
        _,ends = _read(r,meter)
        now = frozenset(signals.items())
        found = []
        for action in actions:
            meter.take()
            seen = ends.get((now,action),())
            matches = known & {_signature(_effect(signals,end,meter)) for end in seen}
            if matches and len(seen)>1:
                return None  # Contradictory data about a candidate.
            found.extend((action,s) for s in matches)
        if len(found)!=1:
            return None
        action,self._pending = found[0]
        return action

    def feedback(self, ok: bool) -> None:
        """Retire the rule behind the last proposal if it failed."""
        if self._pending is not None and not ok:
            self._retired.add(self._pending)
            self.rules = [rule for rule in self.rules if rule["steps"][0]!=self._pending]
        self._pending = None
