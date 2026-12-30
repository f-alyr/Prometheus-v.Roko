"""Autonomous question, observation and sleep cycle. No domain vocabulary.

Only what the user states is stored. The question's predictions are never read here:
a short reply is understood through values memory already holds in the same position.
"""
from __future__ import annotations

import re

from .associative import X, Y, Answer, AssociativeEngine, Exhausted, Meter, bind, tokens


class Rejected(Exception):
    """The reply does not settle the pending question. The message says why."""


def positions(model, role, meter):
    """Argument positions that learned or transferred operations identify with role's reply."""
    meter.take(len(model["rules"])+len(model["transfers"]))
    operations = [r[:3] for r in model["rules"]]+[t["rule"] for t in model["transfers"]]
    found, grown = {(role,1)}, True
    while grown:
        grown = False
        for goal,left,right in operations:
            meter.take()
            for pair in ({(goal,0),(left,0)},{(left,1),(right,0)},{(goal,1),(right,1)}):
                if found & pair and not pair<=found:
                    found |= pair
                    grown = True
    return sorted(found)


def interpret(model, question, text, meter):
    """Read a reply as the pending (node, role). Returns the full observation."""
    if any(mark in text for mark in ("?","¿","=>")):
        raise Rejected("question")
    if re.search(r"[.;:!\n]\s+\S",text.strip()):
        raise Rejected("ambiguous")  # Several sentences.
    try:
        row = tokens(text)
    except ValueError:
        raise Rejected("unreadable") from None
    node,role = question.node,question.role
    places = positions(model,role,meter)

    def known(value):
        meter.take(len(places))
        return any(value in model["postings"].get(at,{}) if side else at in model["edges"].get(value,{})
                   for at,side in places)

    slots = bind(role,row)
    if slots:
        if slots[X]!=node:
            raise Rejected("subject")
        value = slots[Y]
        words = value.split()
        if len(words)>1 and not known(value):
            # A new value may not hide a known one ("a or b"), nor outgrow all known ones.
            parts = {" ".join(words[i:j]) for i in range(len(words))
                     for j in range(i+1,len(words)+1)}
            if any(known(part) for part in parts):
                raise Rejected("ambiguous")
            sizes = [0]
            for at,side in places:
                meter.take(len(model["postings"].get(at,{})) if side else len(model["edges"]))
                values = (model["postings"].get(at,{}) if side else
                          [n for n,roles in model["edges"].items() if at in roles])
                sizes += [len(v.split()) for v in values]
            if len(words)>max(sizes):
                raise Rejected("ambiguous")
    else:
        # A short reply may keep the learned words next to the value.
        parts = role.split()
        at = parts.index(Y)
        before,after = parts[:at],parts[at+1:]
        if X in before:
            before = before[before.index(X)+1:]
        if X in after:
            after = after[:after.index(X)]
        values = set()
        for i in range(len(before)+1):
            for j in range(len(after)+1):
                meter.take()
                inner = row[i:len(row)-j]
                if (inner and row[:i]==tuple(before[len(before)-i:])
                        and row[len(row)-j:]==tuple(after[:j]) and known(" ".join(inner))):
                    values.add(" ".join(inner))
        if len(values)!=1:
            raise Rejected("ambiguous" if values else "unrecognized")
        value, = values
    sentence = role.format(node,value)
    if value==node or bind(role,tuple(sentence.split()))!={X:node,Y:value}:
        raise Rejected("ambiguous")
    return sentence


def matters(model, question):
    """The relation is still unobserved and an operation it would settle is still open."""
    if not model.get("transfers") or model["edges"].get(question.node,{}).get(question.role):
        return False
    alive = [t["rule"] for t in model["transfers"]]
    if question.reason=="gap":  # A missing premise also serves an operation since learned.
        alive += [r[:3] for r in model["rules"]]
    return any(list(o["operation"]) in alive for o in question.operations)


def complete(sleep):
    return sleep["state"]=="current" or bool(sleep.get("paths_ready") and sleep.get("schemas_ready"))


class Cycle:
    """Hold one pending question and learn only from replies that settle it."""

    def __init__(self, engine: AssociativeEngine, budget: int = 50000, query_budget: int = 512):
        self.engine = engine
        self.budget = budget
        self.query_budget = query_budget
        self.pending: Answer | None = None

    def start(self) -> Answer:
        """Consolidate evidence that is still unprocessed, then look for a question."""
        self.pending = None
        sleep = self.engine.sleep(self.budget)
        return self._next() if complete(sleep) else Answer("budget",cost=sleep["cost"])

    def _next(self):
        answer = self.engine.initiative(self.query_budget)
        self.pending = answer if answer.question else None
        return answer

    def focus(self, answer: Answer) -> bool:
        """Adopt the question of an `ask`, unless this memory no longer needs it."""
        if not answer.question or answer.question_context != self.engine.ctx:
            return False
        if not matters(self.engine.inspect(),answer.question):
            return False
        self.pending = answer
        return True

    def reply(self, text: str) -> dict:
        """States: idle, rejected (see `reason`), stale, budget and learned.

        The observation and its sleep are one transaction. If either budget runs out
        nothing changes and the question stays pending.
        """
        def result(state,observation=None,sleep=None,**extra):
            return dict(state=state,observation=observation,sleep=sleep,**extra)

        if not self.pending:
            return result("idle")
        engine,question = self.engine,self.pending.question
        # Costs nothing unless evidence changed outside this cycle.
        fresh = engine.sleep(self.budget) if engine.needs_sleep() else {"state":"current"}
        if not complete(fresh):
            return result("budget",sleep=fresh)
        fresh = fresh if fresh["state"]=="ready" else None
        try:
            with engine.db:
                engine.db.execute("BEGIN IMMEDIATE")
                meter = Meter(self.query_budget)
                model = engine._load(meter)
                stale = self.pending.question_context != engine.ctx or not matters(model,question)
                if not stale:
                    observation = interpret(model,question,text,meter)
                    # `matters` ensures that this evidence touches an open operation.
                    engine._insert("",observation,"cycle")
                    meter = Meter(self.budget)
                    sleep = engine._consolidate(meter)
                    if not complete(sleep):
                        raise Exhausted  # A partial model would forget its transfers.
        except Rejected as exc:
            return result("rejected",sleep=fresh,reason=str(exc))
        except Exhausted:
            return result("budget",sleep=dict(state="budget",cost=meter.used))
        answer = self._next()
        if stale:
            return result("stale",sleep=fresh,next=answer.state)
        return result("learned",observation,sleep,next=answer.state)
