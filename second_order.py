"""Represent the engine's own operations and revise the criterion that selects them.

Consecutive resolved episodes of a family are the only evidence. Recurrent successful
pairs become two-step operations, guarded by what all their successes shared. When the
first step has just been completed, an open guard can propose replacing the anticipations
that selection compares. Only a written criterion takes effect, for that one selection,
and its observed outcome can retire it. No sequence is programmed here.
"""
from __future__ import annotations

from collections import defaultdict
import json

from .associative import Meter
from .trajectory import CAPACITY

RECURRENT = 2  # One success is an event; a second one makes it a regularity.
PARTS = ("self","signals")  # Reading of the completed step, and state found after it.
TABLES = (
    # One row per open choice, plus the latest one. `episode` is set when it is resolved.
    """CREATE TABLE IF NOT EXISTS m11_turn(
        choice INTEGER PRIMARY KEY, ctx TEXT, family TEXT, prior INTEGER, first TEXT,
        start TEXT, state TEXT, spent INTEGER, criterion INTEGER, episode INTEGER)""",
    # Self-contained, so that forgetting an episode does not break a sequence.
    """CREATE TABLE IF NOT EXISTS m11_pair(
        id INTEGER PRIMARY KEY AUTOINCREMENT, ctx TEXT, family TEXT, prior INTEGER,
        episode INTEGER, first TEXT, action TEXT, start TEXT, state TEXT, spent INTEGER,
        progress INTEGER, cost INTEGER)""",
    # `since` is the last pair known when it was retired: older evidence cannot restore it.
    """CREATE TABLE IF NOT EXISTS m11_criterion(
        id INTEGER PRIMARY KEY AUTOINCREMENT, ctx TEXT, family TEXT, first TEXT, action TEXT,
        guard TEXT, anticipated TEXT, displaced TEXT, status TEXT, armed INTEGER,
        hits INTEGER DEFAULT 0, misses INTEGER DEFAULT 0, since INTEGER DEFAULT 0,
        UNIQUE(ctx,family,first,action))""",
    """CREATE INDEX IF NOT EXISTS m11_supported
       ON m11_pair(ctx,family,first,action,id) WHERE progress=1""",
    "CREATE INDEX IF NOT EXISTS m11_turns ON m11_turn(ctx,family,choice)",
    "CREATE INDEX IF NOT EXISTS m11_pairs ON m11_pair(ctx,family,id)")


def _dump(value):
    return json.dumps(value,sort_keys=True,ensure_ascii=False)


def shared(states):
    """Traits with the same value in every state."""
    first,*rest = states
    return {k:v for k,v in sorted(first.items()) if all(s.get(k) is v for s in rest)}


def holds(guard, state):
    return all(guard[part].items()<=state[part].items() for part in PARTS)


def operations(history):
    """Each operation as an object: goal, shared traits, effect, cost and provenance."""
    groups = defaultdict(list)
    for e in history:
        groups[e["family"],e["action"],e["progress"]].append(e)
    return [dict(goal=goal,action=action,traits=shared([e["signals"] for e in rows]),
                 effect=dict(progress=progress,support=len(rows)),
                 cost=round(sum(e["cost"] for e in rows)/len(rows),3),
                 provenance=sorted(e["id"] for e in rows))
            for (goal,action,progress),rows in sorted(groups.items())]


def induce(rows, meter):
    """Two-step operations that recur with success, with every outcome under their guard."""
    groups = defaultdict(list)
    for row in rows:
        groups[row["family"],row["first"],row["action"]].append(row)
    result = []
    for (goal,first,action),group in sorted(groups.items()):
        meter.take(2*len(group))
        good = [r for r in group if r["progress"]]
        if len(good)<RECURRENT:
            continue
        guard = {part:shared([r["state"][part] for r in good]) for part in PARTS}
        if not guard["self"]:
            continue  # Nothing about its own activity: that would be a timer.
        start = shared([r["start"] for r in good])
        found = [r for r in group if holds(guard,r["state"])]
        n,hits = len(found),sum(r["progress"] for r in found)
        cost = sum(r["cost"] for r in found)
        result.append(dict(
            goal=goal,steps=[first,action],start=start,guard=guard,
            effect=dict(progress=hits,support=n,changes={
                k:v for k,v in guard["signals"].items() if k in start and start[k] is not v}),
            # The same smoothed frequency that rates single operations, for the second step.
            anticipated=dict(progress=round((1+hits)/(2+n),3),rate=round(hits/n,3),
                             cost=round(cost/n,3)),
            cost=round((cost+sum(r["spent"] for r in found))/n,3),
            provenance=[[r["prior"],r["episode"]] for r in found]))
    return result


class SecondOrder:
    """Persistence and policy. The caller owns every transaction."""

    def __init__(self, engine, memory: int, actions: int, write_enabled: bool):
        self.engine = engine
        self.memory = memory
        # Loading, inducing (twice per pair), and two selections over the episodes.
        self.limit = 5*(memory+actions)
        self.write_enabled = write_enabled
        self.work = 0  # Overhead of this instance, never mixed with first-order costs.
        for statement in TABLES:
            engine.db.execute(statement)

    def _pairs(self, meter, family=None, first=None):
        rows = [dict(id=r[0],family=r[1],prior=r[2],episode=r[3],first=r[4],action=r[5],
                     start=json.loads(r[6]),state=json.loads(r[7]),spent=r[8],progress=r[9],cost=r[10])
                for r in self.engine.db.execute("""SELECT p.id,p.family,p.prior,p.episode,p.first,
                    p.action,p.start,p.state,p.spent,p.progress,p.cost FROM m11_pair p
                    LEFT JOIN m11_criterion c USING(ctx,family,first,action)
                    WHERE p.ctx=? AND p.family=COALESCE(?,p.family) AND p.first=COALESCE(?,p.first)
                    AND p.id>COALESCE(c.since,0) ORDER BY p.id""",(self.engine.ctx,family,first))]
        meter.take(len(rows))
        return rows

    def criteria(self, ref=None) -> list[dict]:
        return [dict(id=r[0],goal=r[1],first=r[2],action=r[3],guard=json.loads(r[4]),
                     anticipated=json.loads(r[5]),displaced=json.loads(r[6]),status=r[7],
                     armed=r[8],hits=r[9],misses=r[10])
                for r in self.engine.db.execute("""SELECT id,family,first,action,guard,anticipated,
                    displaced,status,armed,hits,misses FROM m11_criterion
                    WHERE ctx=? AND id=COALESCE(?,id) ORDER BY id""",(self.engine.ctx,ref))]

    def intervene(self, family, signals, actions, base, predictions, decide, reading, meter):
        """Propose a criterion for this selection and write it, unless writing is blocked.

        Returns the inspectable intervention and the completed step it follows, if any.
        """
        db,ctx = self.engine.db,self.engine.ctx
        meter.take()
        # An unresolved or interleaved choice breaks the sequence.
        row = db.execute("""SELECT e.id,e.action,e.signals,e.progress,e.cost,e.predicted,e.expected
            FROM m11_turn t LEFT JOIN m10_episode e ON e.id=t.episode
            WHERE t.ctx=? AND t.family=? ORDER BY t.choice DESC LIMIT 1""",(ctx,family)).fetchone()
        result = dict(proposal=None,applied=False,criterion=None,base_action=base,
                      reading=dict(reading or {}))
        if not row or row[0] is None:
            return result,None
        prior,first,start,progress,spent,predicted,expected = row
        observed = dict(progress=bool(progress),
                        surprised=predicted<.5 if progress else predicted>.5,
                        overrun=expected is not None and spent>expected)
        if reading is None:
            result["reading"] = observed
        # Evidence always keeps what was observed. A substitute only reaches the policy.
        step = prior,first,start,_dump(dict(self=observed,signals=signals)),spent
        # No write can change the choice unless another admissible step recurs.
        # Bound each index probe by the required number of positive witnesses.
        for rival in actions:
            if rival == base:
                continue
            meter.take(RECURRENT)
            if db.execute("""SELECT id FROM m11_pair WHERE ctx=? AND family=? AND first=?
                             AND action=? AND progress=1 LIMIT 1 OFFSET ?""",
                          (ctx,family,first,rival,RECURRENT-1)).fetchone():
                break
        else:
            return result,step
        now = dict(self=result["reading"],signals=signals)
        found = {m["steps"][1]:m for m in induce(self._pairs(meter,family,first),meter)
                 if m["steps"][1] in actions and holds(m["guard"],now)}
        if not found.keys()-{base}:
            return result,step
        values = {a:m["anticipated"] for a,m in found.items()}
        action = decide(values,meter)[0]
        if action==base or action not in found:
            return result,step
        macro = found[action]
        before = values.get(base,predictions[base])
        displaced = {k:before[k] for k in ("progress","rate","cost")}
        result["proposal"] = dict(first=first,action=action,guard=macro["guard"],anticipated=values,
                                  displaced=displaced,provenance=macro["provenance"])
        if self.write_enabled:
            db.execute("""INSERT INTO m11_criterion(
                ctx,family,first,action,guard,anticipated,displaced,status,armed)
                VALUES(?,?,?,?,?,?,?,'active',?) ON CONFLICT(ctx,family,first,action) DO UPDATE SET
                guard=excluded.guard,anticipated=excluded.anticipated,displaced=excluded.displaced,
                status=excluded.status,armed=excluded.armed""",
                (ctx,family,first,action,_dump(macro["guard"]),_dump(values),_dump(displaced),prior))
            db.execute("""DELETE FROM m11_criterion WHERE id IN (SELECT id FROM m11_criterion
                WHERE ctx=? AND family=? ORDER BY armed DESC,id DESC LIMIT -1 OFFSET ?)""",
                (ctx,family,self.memory))
            ref, = db.execute("""SELECT id FROM m11_criterion
                WHERE ctx=? AND family=? AND first=? AND action=?""",(ctx,family,first,action)).fetchone()
            result.update(applied=True,criterion=self.criteria(ref)[0])
        return result,step

    def record(self, choice, family, step, intervention):
        """Remember which completed step and which criterion preceded an open choice."""
        db,ctx = self.engine.db,self.engine.ctx
        db.execute("""INSERT INTO m11_turn(
            choice,ctx,family,prior,first,start,state,spent,criterion) VALUES(?,?,?,?,?,?,?,?,?)""",
            (choice,ctx,family,*(step or (None,)*5),(intervention["criterion"] or {}).get("id")))
        db.execute("""DELETE FROM m11_turn WHERE ctx=? AND family=? AND choice<? AND choice NOT IN
            (SELECT id FROM m10_choice WHERE ctx=? AND family=?)""",(ctx,family,choice,ctx,family))

    def learn(self, choice, action, episode, progress, cost):
        """Close a turn, keep the observed pair and evaluate the criterion that shaped it."""
        db,ctx = self.engine.db,self.engine.ctx
        row = db.execute("""SELECT family,prior,first,start,state,spent,criterion FROM m11_turn
            WHERE choice=? AND ctx=?""",(choice,ctx)).fetchone()
        if not row:  # Chosen before this layer existed.
            return
        family,prior,first,start,state,spent,ref = row
        db.execute("UPDATE m11_turn SET episode=? WHERE choice=?",(episode,choice))
        if prior is None:
            return
        last = db.execute("""INSERT INTO m11_pair(
            ctx,family,prior,episode,first,action,start,state,spent,progress,cost)
            VALUES(?,?,?,?,?,?,?,?,?,?,?)""",(ctx,family,prior,episode,first,action,start,state,
                                              spent,progress,cost)).lastrowid
        # As with episodes, only the latest outcomes in one state count, so they can be revised.
        db.execute("""DELETE FROM m11_pair WHERE id IN (SELECT id FROM (
            SELECT id,ROW_NUMBER() OVER(PARTITION BY first,action,state ORDER BY id DESC) AS age
            FROM m11_pair WHERE ctx=? AND family=?) WHERE age>?)""",(ctx,family,CAPACITY))
        db.execute("""DELETE FROM m11_pair WHERE id IN (SELECT id FROM m11_pair
            WHERE ctx=? AND family=? ORDER BY id DESC LIMIT -1 OFFSET ?)""",(ctx,family,self.memory))
        criterion = self.criteria(ref) if ref is not None and self.write_enabled else []
        # A later turn can have revised this criterion before feedback arrived.
        if criterion and criterion[0]["armed"]==prior:
            self._evaluate(criterion[0],last,progress,cost)

    def _evaluate(self, criterion, last, progress, cost):
        meter = Meter(self.limit)
        macro = next((m for m in induce(self._pairs(meter,criterion["goal"],criterion["first"]),meter)
                      if m["steps"][1]==criterion["action"]),None)
        self.work += meter.used
        old = criterion["displaced"]
        rate = old["progress"] if old["rate"] is None else old["rate"]
        status,since = "active",None
        if not progress or (old["cost"] is not None and cost>old["cost"]):
            new = macro and macro["anticipated"]
            # Harm: it no longer anticipates more than the action it displaced.
            better = new and (new["rate"]>rate or new["rate"]==rate and
                              old["cost"] is not None and new["cost"]<old["cost"])
            status,since = ("revised",None) if better else ("retired",last)
        if macro:
            criterion["anticipated"][criterion["action"]] = macro["anticipated"]
            criterion["guard"] = macro["guard"]
        self.engine.db.execute("""UPDATE m11_criterion SET guard=?,anticipated=?,status=?,
            hits=hits+?,misses=misses+?,since=COALESCE(?,since) WHERE id=?""",
            (_dump(criterion["guard"]),_dump(criterion["anticipated"]),status,
             progress,not progress,since,criterion["id"]))

    def inspect(self, history) -> dict:
        # At most `memory` pairs per family, each loaded once and matched twice.
        pairs = self._pairs(meter := Meter(3*self.memory*len({e["family"] for e in history} or {0})))
        return dict(operations=operations(history),macros=induce(pairs,meter),
                    criteria=self.criteria(),write_enabled=self.write_enabled,work=self.work)
