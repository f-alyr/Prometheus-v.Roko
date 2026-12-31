"""Learn which internal operation makes progress from the outcomes of past choices.

The caller supplies Boolean traits of its own state and the admissible actions. Nothing
here maps a state to an action: every preference comes from recorded outcomes.
"""
from __future__ import annotations

from collections import defaultdict
from contextlib import contextmanager
import json

from . import trajectory as tr
from .associative import AssociativeEngine, Meter, Exhausted
from .second_order import SecondOrder

_UNOBSERVED = object()
FAMILIES = ("query","initiative","sleep","orientation")
MEMORY = 64  # Episodes, and unresolved choices, kept per context and family.
TRAITS = 16
ACTIONS = 8
NAME = 64
# Loading, intersecting and attending to each episode, and matching all their pairs.
WORK = MEMORY*(MEMORY+4)+ACTIONS


def _name(value):
    if not isinstance(value,str) or not 1<=len(value)<=NAME:
        raise ValueError("Nombre fuera de rango")


def _booleans(traits):
    if not isinstance(traits,dict) or len(traits)>TRAITS or any(type(v) is not bool for v in traits.values()):
        raise ValueError("Los rasgos deben ser booleanos y acotados")
    for name in traits:
        _name(name)


def _family(value):
    if value not in FAMILIES:
        raise ValueError("Familia desconocida")


def represent(signals, episodes, meter):
    """Traits that the present state shares with past ones, with all their evidence.

    Each intersection is matched against every episode, so it generalizes over the traits
    it leaves out. A state that shares nothing says nothing about this one.
    """
    now = set(signals.items())
    meter.take(len(episodes))
    # Repeated states are already counted when loading. Compare their joint
    # statistics once, preserving the support of every retained observation.
    past = [(frozenset(json.loads(state).items()),*stats) for state,stats in episodes.items()]
    shared = set()
    for state, *_ in past:
        common = state & now
        if common or now==state:
            shared.add(common)
    result = {}
    for traits in shared:
        meter.take(len(past))
        rows = [row for row in past if traits<=row[0]]
        progress = sum(row[1] for row in rows)
        support = sum(row[3] for row in rows)
        key = json.dumps(sorted(traits),ensure_ascii=False)
        result[key] = dict(traits=dict(sorted(traits)),support=support,progress=progress,
                           states=len(rows),cost=sum(row[2] for row in rows)/support)
    # A recurrent regularity without counterexamples replaces those that have them.
    regular = {key:r for key,r in result.items()
               if r["support"]>=2 and r["progress"] in (0,r["support"])}
    return regular or result


def predict(signals, episodes, meter):
    """Attend to the most reliable representations and combine what they anticipate."""
    found = represent(signals,episodes,meter)
    # Reliability is the smoothed frequency of the outcome that prevails.
    focus = tr.attend({key:(1+max(r["progress"],r["support"]-r["progress"]))/(2+r["support"])
                       for key,r in found.items()},meter)
    if not focus:
        return dict(progress=.5,rate=None,cost=None,attention=[])
    rows = [(f,found[f.key]) for f in focus]
    return dict(
        progress=round(sum(f.share*(1+r["progress"])/(2+r["support"]) for f,r in rows),3),
        rate=round(sum(f.share*r["progress"]/r["support"] for f,r in rows),3),
        cost=round(sum(f.share*r["cost"] for f,r in rows),3),
        attention=[dict(r,score=f.score,share=f.share) for f,r in rows])


def select(actions, predictions, rows, state, meter):
    """Consecutive failed attempts in this same situation inhibit repetition.

    Inhibition modulates access only. Predictions remain available unmodified.
    Numeric keys make equal activation respect the caller's admissible order.
    """
    streak = 0
    for action, past, progress, _ in reversed(rows):
        meter.take()
        if progress or past != state or action != rows[-1][0]:
            break
        streak += 1
    scores = {str(i):predictions[a]["progress"] for i,a in enumerate(actions)}
    if streak and rows[-1][0] in actions:
        scores[str(actions.index(rows[-1][0]))] /= streak
    focus = tr.attend(scores,meter)
    best = actions[int(focus[0].key)] if focus else actions[0]
    competition = [dict(action=actions[int(f.key)],share=f.share,score=f.score)
                   for f in focus]
    rate = predictions[best]["rate"]
    if not rate:  # Untried, or never successful: there is no progress to economize.
        return best,competition
    equal = [item["action"] for item in competition
             if (predictions[item["action"]]["rate"] or 0)>=rate and
             item["score"]==predictions[item["action"]]["progress"]]
    return min([best,*equal],key=lambda a: (predictions[a]["cost"],-predictions[a]["progress"])),competition


class Regulation:
    """Bounded evidence about the engine's own operations, scoped to its context."""

    def __init__(self, engine: AssociativeEngine, *, write_enabled: bool = True,
                 integrated: bool = False):
        self.engine = engine
        self.last = None
        self._simulation = None
        # `executescript` would commit a transaction opened by the caller.
        for statement in (
            """CREATE TABLE IF NOT EXISTS m12_transition(
                episode INTEGER PRIMARY KEY, ctx TEXT, family TEXT, start TEXT,
                action TEXT, successor TEXT, progress INTEGER, cost INTEGER)""",
            """CREATE TABLE IF NOT EXISTS m12_trace(
                choice INTEGER PRIMARY KEY, ctx TEXT, family TEXT, plan TEXT,
                status TEXT, outcome TEXT)""",
            "CREATE INDEX IF NOT EXISTS m12_context ON m12_transition(ctx,family,episode)",
            "CREATE INDEX IF NOT EXISTS m12_questions ON m12_trace(ctx,family,choice)",
            """CREATE TABLE IF NOT EXISTS m10_choice(
                id INTEGER PRIMARY KEY AUTOINCREMENT, ctx TEXT, family TEXT, signals TEXT,
                action TEXT, predicted REAL, expected REAL)""",
            """CREATE TABLE IF NOT EXISTS m10_episode(
                id INTEGER PRIMARY KEY AUTOINCREMENT, ctx TEXT, family TEXT, signals TEXT,
                action TEXT, predicted REAL, expected REAL, progress INTEGER, cost INTEGER)""",
            "CREATE INDEX IF NOT EXISTS m10_choices ON m10_choice(ctx,family,id)",
            "CREATE INDEX IF NOT EXISTS m10_episodes ON m10_episode(ctx,family,id)"):
            engine.db.execute(statement)
        self.second = SecondOrder(engine,MEMORY,ACTIONS,write_enabled)
        self.integration = None
        if integrated:  # Imported on demand: without the option nothing else is loaded or stored.
            from .integration import Integration
            self.integration = Integration(self)

    @contextmanager
    def _transaction(self):
        """Join the caller's transaction without committing it, or own a new one."""
        db = self.engine.db
        if not db.in_transaction:
            with db:
                db.execute("BEGIN IMMEDIATE")
                yield db
            return
        db.execute("SAVEPOINT m10")
        try:
            yield db
        except BaseException:
            db.execute("ROLLBACK TO m10")
            raise
        finally:
            db.execute("RELEASE m10")

    def _observations(self,family):
        rows = self.engine.db.execute("""SELECT episode,start,action,successor,progress,cost
            FROM m12_transition WHERE ctx=? AND family=? ORDER BY episode""",
            (self.engine.ctx,family))
        return [dict(id=i,start=json.loads(s),action=a,end=json.loads(t),
                     progress=bool(p),cost=c) for i,s,a,t,p,c in rows]

    def reflect(self,family,signals,actions,*,access=True,compose=True,subgoals=True,
                perception=None,depth=tr.DEPTH,reflection_budget=WORK):
        """Read-only internal question. Never executes a choice or supplies its outcome."""
        _family(family)
        _booleans(signals)
        if (type(depth) is not int or type(reflection_budget) is not int or
                not 1<=depth<=tr.DEPTH or not 1<=reflection_budget<=WORK):
            raise ValueError("Límites de reflexión inválidos")
        if not 1<=len(actions)<=ACTIONS or len(set(actions))!=len(actions):
            raise ValueError("Acciones inválidas")
        for action in actions:
            _name(action)
        sensed = signals if perception is None else perception
        _booleans(sensed)
        trace = dict(question=dict(context=self.engine.ctx,family=family,signals=dict(signals),reading=dict(sensed),
                     actions=list(actions)),kind="simulation",criterion=["rate","lower_cost","support","steps"],selected=None,alternatives=[],
                     inhibited=[],depth=0,count=0,work=0,goal=None,discarded=0,status="no_access")
        if not access:
            return trace
        rows = self._observations(family)
        # Include the actual rows in the key: a rolled back id can be reused.
        key = json.dumps([self.engine.ctx,family,rows,signals,sensed,list(actions),compose,subgoals,
                          depth,reflection_budget],sort_keys=True)
        if self._simulation and self._simulation[0]==key:
            return dict(json.loads(self._simulation[1]),work=len(rows),count=0,reused=True)
        meter = Meter(reflection_budget)
        try:
            meter.take(len(rows))
            trace.update(tr.reflect(rows,sensed,actions,meter,depth=depth,compose=compose))
            plan = trace["selected"]
            trace["status"] = "no_path" if not plan else (
                "direct" if len(plan["steps"])==1 else "proposed" if subgoals else "goal_blocked")
        except Exhausted:
            trace["status"] = "budget"
        trace["work"] = meter.used
        if trace["status"]!="budget":
            self._simulation = key,json.dumps(trace)
        return trace

    def _remember(self,db,episode,family,start,action,successor,progress,cost):
        ctx = self.engine.ctx
        db.execute("INSERT INTO m12_transition VALUES(?,?,?,?,?,?,?,?)",
                   (episode,ctx,family,start,action,json.dumps(successor),progress,cost))
        db.execute("""DELETE FROM m12_transition WHERE episode IN (
            SELECT episode FROM m12_transition WHERE ctx=? AND family=?
            ORDER BY episode DESC LIMIT -1 OFFSET ?)""",(ctx,family,MEMORY))

    def _trace(self,db,choice,family,trace):
        ctx = self.engine.ctx
        # At most one live intention per family. A new decision supersedes it.
        db.execute("""UPDATE m12_trace SET status='superseded'
            WHERE ctx=? AND family=? AND status='pursuing'""",(ctx,family))
        db.execute("INSERT INTO m12_trace VALUES(?,?,?,?,?,NULL)",
                   (choice,ctx,family,json.dumps(trace),trace["status"]))
        db.execute("""DELETE FROM m12_trace WHERE choice IN (
            SELECT choice FROM m12_trace WHERE ctx=? AND family=?
            ORDER BY choice DESC LIMIT -1 OFFSET ?)""",(ctx,family,tr.CAPACITY))

    def traces(self):
        return [dict(json.loads(plan),choice=i,status=status,discarded=int(status in ("discarded","superseded")),
                     outcome=json.loads(result) if result else None)
                for i,plan,status,result in self.engine.db.execute(
                    "SELECT choice,plan,status,outcome FROM m12_trace WHERE ctx=? ORDER BY choice DESC",
                    (self.engine.ctx,))]

    def _settle(self,db,ref,episode,successor,progress,cost):
        ctx = self.engine.ctx
        row = db.execute("SELECT plan,status FROM m12_trace WHERE ctx=? AND choice=?",
                         (ctx,ref)).fetchone()
        if not row:
            return
        trace,status = json.loads(row[0]),row[1]
        if status=="pursuing":
            status = ("completed" if progress else
                      "reached" if successor==trace["goal"] else "discarded")
        elif status=="direct":
            status = "completed" if progress else "refuted"
        result = dict(kind="observed",episode=episode,progress=progress,cost=cost,successor=successor)
        db.execute("UPDATE m12_trace SET status=?,outcome=? WHERE choice=? AND ctx=?",
                   (status,json.dumps(result),ref,ctx))
        return dict(status=status,discarded=int(status in ("discarded","superseded")),outcome=result)

    def choose(self, family: str, signals: dict[str,bool], actions: tuple[str,...], *,
               reading: dict[str,bool] | None = None, reflect=False, access=True,
               compose=True, subgoals=True, perception=None, depth=tr.DEPTH,
               reflection_budget=WORK, regions=None, task=None, integration_budget=WORK) -> dict:
        """Predict every admissible action and select one. Untried actions stay neutral.

        `reading` replaces only what the second order perceives of the completed step.
        `predictions` and `work` are first-order; `intervention` reports its own work.
        `regions` and `task` need the integrated layer, which only takes part in queries.
        """
        _family(family)
        joined = self.integration is not None and family=="query"
        if regions is not None or task is not None:
            if not joined:
                raise ValueError("Las regiones y tareas requieren la integración y la familia query")
            if regions is not None:
                from .integration import check_regions
                check_regions(regions)
        if type(integration_budget) is not int or not 1<=integration_budget<=WORK:
            raise ValueError("Presupuesto de integración inválido")
        _booleans(signals)
        if reading is not None:
            _booleans(reading)
        if not 1<=len(actions)<=ACTIONS or len(set(actions))!=len(actions):
            raise ValueError("Acciones vacías, repetidas o excesivas")
        for name in actions:
            _name(name)
        ctx,state = self.engine.ctx,json.dumps(signals,sort_keys=True,ensure_ascii=False)
        meter,overhead = Meter(WORK),Meter(self.second.limit)
        with self._transaction() as db:
            # Only the latest outcomes of an action in one state count, so it can be revised.
            rows = db.execute("""SELECT action,signals,progress,cost FROM (
                SELECT *,ROW_NUMBER() OVER(PARTITION BY action,signals ORDER BY id DESC) AS age
                FROM m10_episode WHERE ctx=? AND family=?) WHERE age<=? ORDER BY id""",
                (ctx,family,tr.CAPACITY)).fetchall()
            meter.take(len(rows))
            episodes = defaultdict(dict)
            for action,past,progress,cost in rows:
                hits,total,n = episodes[action].get(past,(0,0,0))
                episodes[action][past] = hits+progress,total+cost,n+1
            predictions = {a:predict(signals,episodes.get(a,{}),meter) for a in actions}
            action,competition = select(actions,predictions,rows,state,meter)
            chosen = predictions[action]

            def decide(anticipated,meter):
                return select(actions,{**predictions,**anticipated},rows,state,meter)

            intervention,step = self.second.intervene(
                family,signals,actions,action,predictions,decide,reading,overhead)
            if intervention["applied"]:  # Select again, now under the criterion as stored.
                anticipated = {a:v for a,v in intervention["criterion"]["anticipated"].items()
                               if a in predictions}
                action,competition = decide(anticipated,overhead)
                chosen = {**predictions,**anticipated}[action]
            trace = None
            if reflect:
                trace = self.reflect(family,signals,actions,access=access,compose=compose,
                                     subgoals=subgoals,perception=perception,depth=depth,
                                     reflection_budget=reflection_budget)
                trace["base_action"] = action
            joint = None
            if joined:
                current = dict(predictions)
                if intervention["applied"]:
                    current.update(anticipated)
                base = action
                action,trace,joint,rest = self.integration.choose(
                    db,family,signals,actions,base=base,predictions=current,episodes=rows,state=state,
                    regions=regions,task=task,trace=trace,subgoals=subgoals and compose and access,
                    budget=integration_budget)
                if action!=base:
                    chosen = predictions[action]
                if trace:
                    trace.update(base_action=base,chosen_action=action)
            elif reflect:
                plan = trace["selected"]
                if trace["status"] in ("direct","proposed"):
                    if trace["status"]=="proposed":
                        trace.update(status="pursuing",goal=plan["states"][0])
                    action = plan["steps"][0]
                    chosen = predictions[action]
                trace["chosen_action"] = action
            intervention["work"] = overhead.used
            self.second.work += overhead.used
            ref = db.execute("""INSERT INTO m10_choice(ctx,family,signals,action,predicted,expected)
                VALUES(?,?,?,?,?,?)""",(ctx,family,state,action,chosen["progress"],
                                        chosen["cost"])).lastrowid
            db.execute("""DELETE FROM m10_choice WHERE id IN (SELECT id FROM m10_choice
                WHERE ctx=? AND family=? ORDER BY id DESC LIMIT -1 OFFSET ?)""",(ctx,family,MEMORY))
            if not trace:
                db.execute("""UPDATE m12_trace SET status='superseded'
                    WHERE ctx=? AND family=? AND status='pursuing'""",(ctx,family))
            if trace:
                self._trace(db,ref,family,trace)
            if action!=(joint or trace or dict(base_action=action))["base_action"]:
                self.second.record(ref,family,step,dict(intervention,criterion=None))
            else:
                self.second.record(ref,family,step,intervention)
            if joint:
                self.integration.record(db,ref,family,joint,signals,rest)
        self.last = dict(id=ref,family=family,signals=json.loads(state),action=action,
                         predictions=predictions,competition=competition,work=meter.used,
                         intervention=intervention)
        if trace:
            self.last["reflection"] = trace
        if joint:
            self.last.update(integration=joint,task=task)
        return self.last

    def learn(self, choice: dict, progress: bool, cost: int, *, successor=_UNOBSERVED,
              local=_UNOBSERVED):
        """Record the observed outcome. A choice is credited once, and only in its context.

        `local` is the observed consequence of an integrated step, apart from its progress.
        """
        if local is not _UNOBSERVED and local is not None and type(local) is not bool:
            raise ValueError("La consecuencia local debe ser booleana o desconocida")
        if successor is not _UNOBSERVED and successor is not None:
            _booleans(successor)
        if type(progress) is not bool:
            raise ValueError("El progreso debe ser booleano")
        if type(cost) is not int or not 0<=cost<2**63:
            raise ValueError("Coste fuera de rango")
        ctx = self.engine.ctx
        with self._transaction() as db:
            row = db.execute("""SELECT family,signals,action,predicted,expected FROM m10_choice
                WHERE id=? AND ctx=?""",(choice["id"],ctx)).fetchone()
            if not row or (row[0],json.loads(row[1]),row[2])!=(
                    choice["family"],choice["signals"],choice["action"]):
                raise ValueError("Elección inexistente, alterada o ya resuelta")
            db.execute("DELETE FROM m10_choice WHERE id=?",(choice["id"],))
            episode = db.execute("""INSERT INTO m10_episode(
                ctx,family,signals,action,predicted,expected,progress,cost)
                VALUES(?,?,?,?,?,?,?,?)""",(ctx,row[0],*row[1:],progress,cost)).lastrowid
            self.second.learn(choice["id"],row[2],episode,progress,cost)
            outcome = None
            if successor is not _UNOBSERVED:
                self._remember(db,episode,*row[:3],successor,progress,cost)
                outcome = self._settle(db,choice["id"],episode,successor,progress,cost)
            else:
                db.execute("UPDATE m12_trace SET status='unverified' WHERE choice=? AND ctx=?",
                           (choice["id"],ctx))
                if "reflection" in choice:
                    outcome = dict(status="unverified")
            work = None
            if self.integration:
                changed = successor is not _UNOBSERVED and successor is not None and successor!=choice["signals"]
                # Explicit None means unknown, unlike an omitted local observation.
                evidence = (True if progress else None if changed else False) if local is _UNOBSERVED else local
                work = self.integration.learn(db,choice["id"],episode,progress,cost,changed,evidence)
            if local is not _UNOBSERVED and work is None:
                raise ValueError("Solo un paso integrado admite una consecuencia local")
            # Forget superseded repetitions first, so a frequent state cannot erase a rare one.
            db.execute("""DELETE FROM m10_episode WHERE id IN (SELECT id FROM (
                SELECT id,ROW_NUMBER() OVER(PARTITION BY action,signals ORDER BY id DESC) AS age
                FROM m10_episode WHERE ctx=? AND family=?)
                ORDER BY age>?,id DESC LIMIT -1 OFFSET ?)""",(ctx,row[0],tr.CAPACITY,MEMORY))

        if outcome and "reflection" in choice:
            choice["reflection"].update(outcome)
        if work is not None and "integration" in choice:
            choice["integration"].update(learning_work=work,constitution=self.integration.events)
        return outcome

    def _joined(self):
        if not self.integration:
            raise ValueError("Las tareas requieren la integración")
        return self.integration

    def begin(self) -> int:
        """Open a task: its executed operations are the prefix of its next choice."""
        layer = self._joined()
        with self._transaction() as db:
            return layer.begin(db)

    def finish(self, task: int, outcome: bool | None) -> None:
        """Record the global result. It is never attributed to the steps of the task."""
        layer = self._joined()
        with self._transaction() as db:
            layer.finish(db,task,outcome)

    def tasks(self) -> list[dict]:
        return self._joined().tasks()

    def pending(self) -> list[dict]:
        """Open choices as stored, so that a new session can resolve or discard them."""
        steps = {}
        if self.integration:
            steps = dict(self.engine.db.execute(
                "SELECT choice,task FROM m13_step WHERE ctx=? AND episode IS NULL",(self.engine.ctx,)))
        return [dict(id=ref,family=family,signals=json.loads(signals),action=action,task=steps.get(ref))
                for ref,family,signals,action in self.engine.db.execute(
                    "SELECT id,family,signals,action FROM m10_choice WHERE ctx=? ORDER BY id",(self.engine.ctx,))]

    def discard(self, choice: dict) -> None:
        """Withdraw a choice that was not executed. It leaves neither credit nor intention."""
        ctx = self.engine.ctx
        with self._transaction() as db:
            if not db.execute("DELETE FROM m10_choice WHERE id=? AND ctx=?",(choice["id"],ctx)).rowcount:
                raise ValueError("Elección inexistente o ya resuelta")
            for table in ("m11_turn","m12_trace"):
                db.execute(f"DELETE FROM {table} WHERE choice=? AND ctx=?",(choice["id"],ctx))
            if self.integration:
                self.integration.discard(db,choice["id"])

    def inspect(self) -> dict:
        """Its own operations, learned sequences and selection criteria, as JSON data."""
        result = dict(self.second.inspect(self.history()),reflections=self.traces(),
                      observations={f:self._observations(f) for f in FAMILIES})
        if self.integration:
            result["integration"] = self.integration.inspect()
        return result

    def history(self) -> list[dict]:
        """Retained episodes of this context, newest first, with what was anticipated."""
        return [dict(id=ref,family=family,signals=json.loads(signals),action=action,
                     predicted=predicted,expected_cost=expected,progress=bool(progress),cost=cost)
                for ref,family,signals,action,predicted,expected,progress,cost in
                self.engine.db.execute("""SELECT id,family,signals,action,predicted,expected,
                    progress,cost FROM m10_episode WHERE ctx=? ORDER BY id DESC""",
                    (self.engine.ctx,))]
