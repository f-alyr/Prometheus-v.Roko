"""The only file that knows the engine's API.

`Integrated` follows section 1 of INTEGRACION.md and the code on disk. If the engine does
not offer what is expected, `Pending` is raised: it never falls back to the stable path.

Both agents receive the same content in the form their API admits. The stable one sees every
detail as a flat trait. The integrated one receives that detail only behind its regions.

The engine is imported inside functions, so importing this file has no effects.
"""
from __future__ import annotations

import inspect

# Name in the reports -> name in `choice["integration"]["coverage"]`.
COVERAGE = dict(modulacion="modulation",contraste="contrast",referencias="reference",
                resolucion="resolution",generalizacion="procedure",prefijacion="prefix",
                reflexion="reflection",objetivos="goal")
CAPABILITIES = tuple(COVERAGE)
LEVELS = ("absent","consulted","used")  # `used`: traceable contribution, never a cause.
TASKS,TALK = "tareas","dialogo"
FAMILY = "query"


class Pending(RuntimeError):
    """The integrated engine is not on disk yet, or its contract is another one."""


class Stable:
    """Public API of 4c813a2, with reflection enabled."""
    name = "estable"
    dialogue_flags = ("--reflective",)
    records = (("m10_episode","id"),)  # Where it keeps the evidence of a step.

    def __init__(self, path):
        from micro_cognitive_engine.associative import AssociativeEngine
        self.engine = AssociativeEngine(path,TASKS)
        self.regulation = self._regulation()

    def _regulation(self):
        from micro_cognitive_engine.metacognition import Regulation
        return Regulation(self.engine)

    def state(self, view):
        """Signals that this engine receives for a view."""
        return view.flat()

    def _options(self, view):
        return {}

    def begin(self):
        """The stable engine does not know tasks."""

    def decide(self, view, only=None):
        """A demonstration is a choice with a single admissible action."""
        return self.regulation.choose(FAMILY,self.state(view),(only,) if only else view.actions,
                                      reflect=True,**self._options(view))

    def abstains(self, choice):
        return False

    def withdraw(self, choice):
        """A choice that was not executed. Here it stays open, without credit, until it expires."""

    def observe(self, choice, outcome):
        """Local consequence of one's own action. Resolves this choice and no other."""
        self.regulation.learn(choice,outcome.progress,outcome.cost,successor=self.state(outcome.successor))

    def finish(self, completed):
        """Global result, or None if unknown. The stable engine has nowhere to keep it."""

    def predicted(self, choice):
        """Progress anticipated for each action, as it was compared when choosing."""
        return {a:p["progress"] for a,p in choice["predictions"].items()}

    def uses(self, choice):
        """Level of each capability in this decision, as the engine itself reports it."""
        found,trace = dict.fromkeys(CAPABILITIES,"absent"),choice.get("reflection")
        if trace:
            found["reflexion"] = "used" if trace["status"] in ("direct","pursuing") else "consulted"
        return found

    def adopted(self, choice):
        """Intermediate state adopted as a goal with this choice, if any."""
        trace = choice.get("reflection") or {}
        return trace.get("goal") if trace.get("status")=="pursuing" else None

    def reviewed(self, choice):
        """What this choice found about the goal in force. The stable engine never reads it."""
        return None

    def close(self):
        self.engine.close()


class Integrated(Stable):
    """The eight capabilities together."""
    name = "integrado"
    dialogue_flags = ("--reflective","--integrated")
    records = (("m10_episode","id"),("m13_step","episode"))

    def _regulation(self):
        from micro_cognitive_engine.metacognition import Regulation
        if "integrated" not in inspect.signature(Regulation.__init__).parameters:
            raise Pending("Regulation no ofrece `integrated`")
        return Regulation(self.engine,integrated=True)

    def state(self, view):
        """Without the detail: it only arrives through the regions."""
        return view.signals

    def _options(self, view):
        return dict(task=self.task,**({"regions":view.regions} if view.regions else {}))

    def begin(self):
        self.task = self.regulation.begin()

    def abstains(self, choice):
        return choice["integration"]["abstain"]

    def withdraw(self, choice):
        self.regulation.discard(choice)

    # `observe` is inherited. `local` is omitted, so that the engine deduces it from the same
    # progress and successor that the stable engine receives. `learn` admits no regions in the
    # successor. Nothing is lost: they do not change within a task and `choose` repeats them.

    def finish(self, completed):
        self.regulation.finish(self.task,completed)

    def predicted(self, choice):
        return {a:r["progress"] for a,r in choice["integration"]["readings"].items()}

    def uses(self, choice):
        coverage = choice["integration"]["coverage"]
        found = {name:coverage[key] for name,key in COVERAGE.items()}
        if not set(found.values())<=set(LEVELS):
            raise Pending(f"Niveles de cobertura desconocidos: {found}")
        if found["objetivos"]=="used" and not (self.reviewed(choice)=="held" and self._weighs(choice,"goal")):
            found["objetivos"] = "consulted"
        return found

    @staticmethod
    def _weighs(choice, source):
        """Whether a source had a real share in the reading of the action that was chosen."""
        reading = choice["integration"]["readings"][choice["action"]]
        return any(x["source"]==source and x["share"]>0 for x in reading["attention"])

    def reviewed(self, choice):
        """`held`, `refuted` or `missed` if the goal in force was evaluated again."""
        return (choice["integration"]["intention"] or {}).get("status")


AGENTS = {a.name:a for a in (Stable,Integrated)}


class Ledger:
    """Logical work of a whole life, taken where the engine spends it.

    Wraps public methods inside this process. The engine on disk is untouched, and every
    call returns exactly what it returned before.
    """

    def __init__(self):
        self.work = dict.fromkeys(("eleccion","reflexion","segundo_orden","integracion","sueno","consulta"),0)
        self.sql = 0     # Thousands of SQLite virtual machine instructions.
        self.inside = 0  # Depth of nested queries, to charge each one once.

    def total(self):
        return sum(self.work.values())

    def install(self):
        from micro_cognitive_engine.associative import AssociativeEngine
        from micro_cognitive_engine.metacognition import Regulation
        from micro_cognitive_engine.regulator import Regulator
        ledger = self

        def wrap(owner, name, after):
            original = getattr(owner,name)

            def wrapper(this, *args, **options):
                before = this.second.work if hasattr(this,"second") else 0
                result = original(this,*args,**options)
                after(this,args,result,before)
                return result
            setattr(owner,name,wrapper)

        def opened(this, args, result, before):
            this.db.set_progress_handler(ledger.tick,1000)

        def chosen(this, args, choice, before):
            ledger.work["eleccion"] += choice["work"]
            ledger.work["reflexion"] += (choice.get("reflection") or {}).get("work",0)
            ledger.work["segundo_orden"] += this.second.work-before
            layer = choice.get("integration")
            if layer:  # Tracing is work too, if the engine declares any.
                ledger.work["integracion"] += layer["work"]["total"]+layer.get("audit_work",0)

        def learned(this, args, result, before):
            ledger.work["segundo_orden"] += this.second.work-before
            ledger.work["integracion"] += (args[0].get("integration") or {}).get("learning_work",0)

        wrap(AssociativeEngine,"__init__",opened)
        wrap(Regulation,"choose",chosen)
        wrap(Regulation,"learn",learned)
        consolidate = AssociativeEngine._consolidate

        def sleep(this, meter):
            before = meter.used
            try:
                return consolidate(this,meter)
            finally:  # An interrupted sleep was also paid.
                ledger.work["sueno"] += meter.used-before
        AssociativeEngine._consolidate = sleep
        for owner in (Regulator,AssociativeEngine):
            self._query(owner)

    def _query(self, owner):
        original,ledger = owner.ask,self

        def ask(this, *args, **options):
            ledger.inside += 1
            try:
                answer = original(this,*args,**options)
            finally:
                ledger.inside -= 1
            if not ledger.inside:
                ledger.work["consulta"] += answer.cost
            return answer
        owner.ask = ask

    def tick(self):
        self.sql += 1
        return 0
