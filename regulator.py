"""Regulate real operations: when to sleep, how to recall and whether to ask.

Regulation chooses and learns. This layer only executes the choice and reports what
could be observed afterwards. A decision without an observable outcome teaches nothing.
Signals describe the engine's own activity and never contain text from the user.
"""
from __future__ import annotations

from dataclasses import replace

from .associative import X, Answer, AssociativeEngine, Exhausted, Meter, bind, norm
from .cycle import matters
from .trajectory import DEPTH
from .metacognition import Regulation


def recovered(answer: Answer) -> bool | None:
    """Only stored evidence counts as success. None means that nobody knows yet."""
    if answer.state in ("memory","observed"):
        return True
    if answer.state in ("unknown","budget"):
        return False
    return None  # A hypothesis may be wrong and a conflict settles nothing.


def regions(answer: Answer | None) -> dict:
    """Declared parts of the previous answer. Only its activity, never its words."""
    if answer is None:
        return {}
    kinds = {jump.kind for jump in answer.decisions}
    reason = answer.question.reason if answer.question else None
    return dict(
        jumps={**{kind:kind in kinds for kind in ("bridge","projection","join","schema")},
               "accepted":any(jump.accepted for jump in answer.decisions),
               "reconsidered":any(jump.reconsidered for jump in answer.decisions)},
        gaps={"open":bool(answer.gaps),**{k:reason==k for k in ("gap","test","divergence")}},
        proof={**{kind:_uses(answer.proof,kind) for kind in ("fact","compose","project","schema")},
               "transferred":bool(answer.provenance),"trial":answer.trial is not None})


def _uses(proof, kind):
    """Whether a proof has a step of this kind. Its steps are nested tuples."""
    return bool(proof) and isinstance(proof,tuple) and (
        proof[0]==kind or any(_uses(part,kind) for part in proof if isinstance(part,tuple)))


class Regulator:
    def __init__(self, engine: AssociativeEngine, budget: int = 50000, query_budget: int = 512,
                 *, write_enabled: bool = True, reflective: bool = False, integrated: bool = False):
        self.reflective = reflective
        self.integrated = integrated
        self.engine = engine
        self.budget = budget
        self.query_budget = query_budget
        options = {"integrated": True} if integrated else {}
        self.regulation = (Regulation(engine,**options) if write_enabled else
                           Regulation(engine,write_enabled=False,**options))
        self._sleep: tuple[dict,int,int] | None = None  # Choice, revision and cost.
        self._offer: tuple[dict,Answer] | None = None
        self._batch = False  # The previous event was also a lesson.
        self._exhausted = False
        self._trial = None  # Only the last explicitly recorded exploration can be rated here.
        self._direct = None  # One verified, unambiguous recall, in RAM only.
        self._queried: tuple[int,Answer] | None = None
        self._offered: int | None = None
        self._useful: bool | None = None

    def history(self) -> list[dict]:
        return self.regulation.history()

    def _revision(self) -> int:
        return self.engine.db.execute("SELECT revision FROM m8_state WHERE ctx=?",
                                      (self.engine.ctx,)).fetchone()[0]

    def _consolidate(self) -> dict:
        result = self.engine.sleep(self.budget)
        self._exhausted = result["state"]=="budget"
        return result

    def after_lesson(self) -> dict | None:
        """Call once per stored lesson. Returns the sleep result if it chose to sleep."""
        revision = self._revision()
        if self._sleep:
            choice,before,cost = self._sleep
            self._sleep = None
            # Any other change in between hides the effect of the decision.
            if revision==before+1:
                # Waiting grouped two lessons. Sleeping built a model that nobody used.
                self.regulation.learn(choice,choice["action"]=="defer",cost)
        choice = self.regulation.choose("sleep",dict(batch=self._batch,exhausted=self._exhausted),
                                        ("defer","sleep"))
        self._batch = True
        result = self._consolidate() if choice["action"]=="sleep" else None
        self._sleep = choice,revision,result["cost"] if result else 0
        return result

    def require_model(self) -> bool:
        """Settle the last sleep decision and leave a usable model, if the budget allows."""
        revision,missing = self._revision(),self.engine.needs_sleep()
        result = self._consolidate() if missing else None
        if self._sleep:
            choice,before,cost = self._sleep
            self._sleep = None
            if revision==before:
                if choice["action"]=="sleep":
                    self.regulation.learn(choice,not missing,cost)
                elif result:  # The query had to wait for the postponed work.
                    self.regulation.learn(choice,False,result["cost"])
        self._batch = False
        if self._offer and self._offer[0]["action"]=="wait":
            self._settle_wait()
        return result is None or result["state"]!="budget"

    def _evoke(self, question: str, meter: Meter) -> Answer | None:
        """Read a stored answer without searching. None means that only a search can tell."""
        engine = self.engine
        try:
            with engine.db:
                engine.db.execute("BEGIN")
                literal = {}
                for ref,a in engine.db.execute("SELECT id,a FROM m8_memory WHERE ctx=? AND q=?",
                                               (engine.ctx,question)):
                    meter.take()
                    literal.setdefault(a,ref)
                model = engine._load(meter)
                if not model:
                    return None
                matches = set()
                for form,role in model["patterns"]:
                    meter.take()
                    slots = bind(form,tuple(question.split()))
                    if slots:
                        matches.add((slots[X],role))
                if len(literal)>1:
                    return Answer("conflict",cost=meter.used)
                if not matches:
                    if literal:
                        return Answer("memory",next(iter(literal)),tuple(literal.values()),cost=meter.used)
                    return Answer("unknown",cost=meter.used)
                found,settled,rival = {},True,False
                for node,role in sorted(matches):
                    edges = model["edges"].get(node,{}).get(role,{})
                    meter.take(1+len(edges))
                    settled = settled and bool(edges)
                    rival = rival or len(edges)>1
                    for value,ref in edges.items():
                        found[role.format(node,value)] = "fact",node,role,value,ref
                if rival or len(found)>1:
                    return Answer("conflict",cost=meter.used)
                if not settled:
                    return None  # A search on the open reading could contradict the others.
                (sentence,proof), = found.items()
                if literal and sentence not in literal:
                    return Answer("conflict",cost=meter.used)
                return Answer("observed",sentence,proof,cost=meter.used)
        except Exhausted:
            return None

    def ask(self, text: str, **options) -> Answer:
        """Evoke or explore within one budget. The full query runs at most once."""
        budget = options.pop("budget",self.query_budget)
        if not 1<=budget<=100000 or not 1<=options.get("depth",4)<=DEPTH:
            raise ValueError("Límites de consulta inválidos")
        cutoff = options.get("acceptance")
        if cutoff is not None and not 0<=cutoff<=1:
            raise ValueError("Umbral fuera de rango")
        question = norm(text)
        self._trial = None
        revision = self._revision()
        if options.get("context"):  # Temporary premises always need the full query.
            answer = self.engine.ask(text,budget=budget,**options)
            self._queried = revision,answer
            return answer
        key = (self.engine.ctx,revision,question)
        available = self._direct is not None and self._direct[0]==key
        before,last = self._queried or (None,None)
        signals = dict(
            fresh=revision!=before,available=available,
            recovered=bool(last and recovered(last)),
            blocked=bool(last and any(not jump.accepted for jump in last.decisions)),
            divergent=bool(last and last.state=="conflict"),
            gap=bool(last and (last.question or last.gaps)),
            exhausted=bool(last and last.state=="budget"))
        orientation = None
        if self.reflective:
            orientation = self.regulation.choose("orientation",signals,("reflect","continue"))
        # One question is one task: its result is global, and each operation keeps its own.
        joint = dict(task=self.regulation.begin(),regions=regions(last)) if self.integrated else {}
        choice = self.regulation.choose("query",signals,("evoke","explore"),**joint,
            **({"reflect": True} if orientation and orientation["action"]=="reflect" else {}))
        overhead = choice.get("reflection",{}).get("work",0)
        def abstain(unexecuted, spent):
            self.regulation.discard(unexecuted)
            if orientation:
                self.regulation.discard(orientation)
            self.regulation.finish(joint["task"],None)
            answer = Answer("unknown",cost=spent)
            self._queried = revision,answer
            return answer

        if joint and choice["integration"]["abstain"]:
            return abstain(choice,0)
        if choice["action"]=="evoke":
            meter = Meter(budget)
            if available and revision==self._revision():
                meter.take()
                answer = replace(self._direct[1],cost=meter.used)
            else:
                answer = self._evoke(question,meter)
                if answer and recovered(answer):
                    self._direct = key,answer
            progress = recovered(answer) if answer else False
            cost = meter.used
            if answer is None:
                left = budget-cost
                if self.reflective and left:
                    successor = dict(signals,unsettled=True)
                    self.regulation.learn(choice,False,cost,successor=successor,
                                          **({"local": False} if joint else {}))
                    choice = self.regulation.choose("query",successor,("explore",),**joint)
                    if joint and choice["integration"]["abstain"]:
                        return abstain(choice,cost)
                answer = self.engine.ask(text,budget=left,**options) if left else Answer("budget")
                answer = replace(answer,cost=cost+answer.cost)
                if self.reflective and left:
                    progress,cost = recovered(answer),answer.cost
        else:
            answer = self.engine.ask(text,budget=budget,**options)
            progress,cost = recovered(answer),answer.cost
        if orientation:
            if recovered(answer) is None:
                choice["pending_orientation"] = orientation,answer.cost+overhead
            else:
                self.regulation.learn(orientation,recovered(answer),answer.cost+overhead)
        if progress is not None:
            feedback = {"successor":None} if orientation else {}
            if joint and not progress and choice["action"]=="explore":
                # Failure to find a fact is not a refutation of searching for a different
                # fact. The activity signals deliberately omit the question itself.
                feedback["local"] = None
            self.regulation.learn(choice,progress,cost,**feedback)
        elif answer.trial and choice["action"]=="explore":
            self._trial = answer.trial,choice,cost
        if joint and not self._trial:  # A hypothesis keeps its task open until it is resolved.
            self.regulation.finish(joint["task"],recovered(answer))
        self._queried = revision,answer
        return answer

    def resolve(self, trial: int, actual: str):
        """Only an external resolution can establish the success of a prediction."""
        outcome = self.engine.resolve(trial,actual)
        if self._trial and self._trial[0]==trial:
            _,choice,cost = self._trial
            self._trial = None
            if "pending_orientation" in choice:
                orientation,total = choice.pop("pending_orientation")
                self.regulation.learn(orientation,outcome["correct"],total)
            feedback = {"successor":None} if self.reflective else {}
            self.regulation.learn(choice,outcome["correct"],cost,**feedback)
            if self.integrated:
                self.regulation.finish(choice["task"],outcome["correct"])
        return outcome

    def _settle_wait(self) -> None:
        """Waiting worked if evidence answered the question, and failed if it is still open."""
        if not self._offer or self._offer[0]["action"]!="wait" or self.engine.needs_sleep():
            return
        choice,answer = self._offer
        self._offer = None
        model,question = self.engine.inspect(),answer.question
        if model["edges"].get(question.node,{}).get(question.role):
            self.regulation.learn(choice,True,0)
        elif matters(model,question):
            self.regulation.learn(choice,False,0)  # So that silence cannot last forever.

    def offer(self, answer: Answer, force: bool = False) -> bool:
        """Whether to show an optional question. An unanswered offer teaches nothing."""
        self._settle_wait()
        if not answer.question:
            return False
        revision = self._revision()
        signals = dict(fresh=revision!=self._offered,accepted=self._useful is True,
                       declined=self._useful is False)
        choice = self.regulation.choose("initiative",signals,("ask",) if force else ("ask","wait"))
        self._offer = choice,answer
        self._offered = revision
        return choice["action"]=="ask"

    def feedback(self, useful: bool) -> None:
        """Only the user's reaction to a visible question can rate it."""
        if not self._offer or self._offer[0]["action"]!="ask":
            return
        choice,answer = self._offer
        self._offer = None
        self._useful = useful
        self.regulation.learn(choice,useful,answer.cost)
