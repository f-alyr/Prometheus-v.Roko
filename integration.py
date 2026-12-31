"""Let contrast, references, provisional objects and intentions take part in one choice.

Optional layer of `Regulation`. Every source anticipates what an action would achieve, on
the scale that `predict` already uses. No source has precedence: the same restrictions
apply to all, attention shares one unit among the readings of an action, and the existing
`select` decides. Nothing here plans, executes or supplies an outcome.

`contrast` and `pertinent` come from experiments/invariance, provisional objects and roles
from experiments/recurrence (73a6dee), and the verdict on a link from experiments/plasticity
(f020ff6). Latent inhibition and experimental sleep were left out.

One notion delimits objects, contrast and restrictions: the frontier, the values already seen
with that same outcome. Within it evidence is one's own. Outside it there is ignorance, never
success or contradiction. See experiments/restoration/AUDIT.md.

Differences come before meaning. The states of one task are compared, and so are the
comparisons. What names went through, without the names, is one more content: it has a
reference, it can be opened, and the same contrast, frontier and objects act on it. Only
outcomes say whether it matters. See experiments/differentiation/AUDIT.md.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from contextlib import contextmanager
from dataclasses import dataclass, field, replace
from functools import cached_property
from itertools import product
import json
from math import comb, isclose, log

from . import abstraction as ab, trajectory as tr
from .associative import Exhausted, Meter
from .metacognition import MEMORY, TRAITS, WORK, _booleans, _name, select

CAPABILITIES = ("modulation","contrast","reference","resolution","procedure","prefix","reflection","goal")
FAMILY = "query"      # Sleep, initiative and orientation keep their own regulation.
REGIONS = 4
OPEN,CHAIN = 2,4      # Regions opened, and conditions chained, in one reading.
SURE,AGAINST = .75,.25  # Two unanimous outcomes, for or against. Not a logical veto.
RECENT = "recent"     # The recent half of the evidence competes as one more trait.
REACH = 3             # Transitions compared: as many operations back as p.1 to p.3 already tell.
RELATED = "~"         # Suffix of a family whose steps are told by roles and differences.
HELD = ""             # Region of the relations met one step before. No caller can use this name.
LIVE = ("pursuing","reached","unverified")
BORDER = 2*(TRAITS*(1+REGIONS)+2)  # Both values of every trait that one state can show.
NEUTRAL = dict(progress=.5,rate=None,cost=None,attention=[])
TABLES = (
    # `ops` holds what was really executed. `outcome` is global and credits no step.
    """CREATE TABLE IF NOT EXISTS m13_task(
        id INTEGER PRIMARY KEY AUTOINCREMENT, ctx TEXT, ops TEXT, status TEXT, outcome INTEGER)""",
    # Identity is the canonical content within its context, so it cannot collide.
    """CREATE TABLE IF NOT EXISTS m13_ref(
        id INTEGER PRIMARY KEY AUTOINCREMENT, ctx TEXT, region TEXT, content TEXT,
        UNIQUE(ctx,region,content))""",
    # `episode` is set when the choice is resolved. `local` is NULL while undetermined.
    """CREATE TABLE IF NOT EXISTS m13_step(
        choice INTEGER PRIMARY KEY, ctx TEXT, family TEXT, task INTEGER, signals TEXT, refs TEXT,
        prefix TEXT, action TEXT, conditions TEXT, trace TEXT, episode INTEGER, local INTEGER,
        advanced INTEGER, progress INTEGER, cost INTEGER)""",
    # `recent` keeps [episode, local, cost]: its provenance and its reliability. `border` keeps
    # the values seen when it was right, regions by content. Neither needs the episode itself.
    """CREATE TABLE IF NOT EXISTS m13_object(
        id INTEGER PRIMARY KEY AUTOINCREMENT, ctx TEXT, family TEXT, action TEXT, conditions TEXT,
        hits INTEGER, misses INTEGER, recent TEXT, used INTEGER, border TEXT,
        UNIQUE(ctx,family,action,conditions))""",
    "CREATE TABLE IF NOT EXISTS m13_total(ctx TEXT, name TEXT, value INTEGER, PRIMARY KEY(ctx,name))",
    "CREATE INDEX IF NOT EXISTS m13_steps ON m13_step(ctx,family,episode)")


def _dump(value):
    return json.dumps(value,sort_keys=True,ensure_ascii=False)


@dataclass(frozen=True)
class Step:
    """One operation in its state: signals, references to its regions and executed prefix."""
    signals: dict
    refs: dict
    prefix: tuple
    action: str = ""
    episode: int = 0
    local: bool | None = None
    advanced: bool = False
    progress: bool = False
    cost: int = 0
    change: dict = field(default_factory=dict)  # References to what was seen to differ on the way here.

    @property
    def last(self):
        return self.prefix[-1] if self.prefix else ""

    @cached_property
    def here(self):
        """Visible traits. The previous operation groups the evidence, so it is not one."""
        past = {f"p.{k}={self.prefix[-k] if len(self.prefix)>=k else ''}":True for k in (2,3)}
        return {**{f"s.{k}":v for k,v in self.signals.items()},
                **{f"r.{region}#{ref}":True for region,ref in self.refs.items()},**past}

    @cached_property
    def key(self):
        return _dump([self.signals,self.refs,self.prefix])


class Ledger:
    """One limit for the whole decision, with the work of each part."""

    def __init__(self, limit):
        self.meter,self.parts = Meter(limit),Counter()

    @contextmanager
    def part(self, name, share=1):
        inner = Meter((self.meter.limit-self.meter.used)//share)
        try:
            yield inner
        finally:
            self.meter.used += inner.used
            self.parts[name] += inner.used


class Contents:
    """What references point to. Each one is read in full once per decision."""

    def __init__(self, db):
        self.db,self.known = db,{}

    def open(self, ref, meter):
        if ref in self.known:
            meter.take()
            return self.known[ref]
        row = self.db.execute("SELECT content FROM m13_ref WHERE id=?",(ref,)).fetchone()
        content = json.loads(row[0]) if row else {}
        meter.take(1+len(content))
        self.known[ref] = content
        return content


# --- Contextual contrast over recorded steps. Rows are (traits, local, cost). Read only. ---

def mass(hits, n):
    """Log evidence of a neighbourhood under the prior the engine uses: alpha = beta = 1."""
    return -log((n+1)*comb(n,hits))


def smooth(hits, n):
    return (1+hits)/(2+n)


def summary(rows):
    hits,n = sum(ok for _,ok,_ in rows),len(rows)
    return dict(progress=round(smooth(hits,n),3),rate=round(hits/n,3),
                cost=round(sum(c for *_,c in rows)/n,3),support=n)


def contrast(now, pool, meter):
    """How much better is the outcome anticipated by telling each present trait apart?"""
    hits,n = sum(ok for _,ok,_ in pool),len(pool)
    found = {}
    for pair in sorted(now.items()):
        meter.take(n)
        same = pool[n//2:] if pair[0]==RECENT else [row for row in pool if pair in row[0]]
        if not 0<len(same)<n:
            continue
        h,m = sum(ok for _,ok,_ in same),len(same)
        found[pair[0]] = (mass(h,m)+mass(hits-h,n-m)-mass(hits,n),
                          "supports" if smooth(h,m)>smooth(hits-h,n-m) else "contradicts",same)
    return found


def pertinent(now, rows, meter, peers=0):
    """Chain the traits that matter in the neighbourhood left by the previous ones.

    The original price covers all candidates and "none of them", including
    `peers` of them in regions that stay closed. When equal evidence points both ways, no name
    decides: the neighbourhood reached answers. So it does when work runs out.
    """
    pool,path,loose,complete,ambiguous = rows,[],{},True,[]
    now = {**now,RECENT:True}
    try:
        while len(path)<CHAIN and 0<sum(ok for _,ok,_ in pool)<len(pool):
            seen = {name for name,_ in path}
            found = contrast({k:v for k,v in now.items() if k not in seen},pool,meter)
            for name,(gain,*_) in found.items():
                loose[name] = max(gain,loose.get(name,gain))
            focus = tr.attend({name:gain for name,(gain,*_) in found.items()},meter)
            if not focus:
                break
            best,gain = focus[0].key,focus[0].score
            looked = len(found)+peers
            if gain<=log(1+looked):
                break
            tied = [k for k,(g,*_) in found.items() if isclose(g,gain,abs_tol=1e-9)]
            if len({found[k][1] for k in tied})>1:
                ambiguous = tied
                break
            _,relation,pool = found[best]
            path.append((best,relation))
    except Exhausted:
        complete = False
    return dict(summary(pool),path=path,loose=loose,complete=complete,ambiguous=ambiguous,pool=pool)


def sure(progress):
    return max(progress,1-progress)>=SURE


def unread(complete=True):
    """What is said of an action before reading anything. `own` has to be shown."""
    return dict(contrast=None,object=None,path=[],conditions=None,opened=[],veto=None,complete=complete,
                considered=0,object_id=None,own=False,ambiguous=[],retained=None,retained_id=None)


def firm(item):
    """Own evidence, enough and in favour. While there is any, foreign evidence adds nothing."""
    return not item["veto"] and any(r and r["progress"]>=SURE for r in (
        item["object"],item["retained"],item["contrast"] if item["own"] else None))


def roles(prefix, action):
    """Role of an operation among the previous ones, by order of appearance. None if new."""
    *past,mine = [role for role, in ab.shape([(op,) for op in (*prefix,action)])]
    return (mine if mine in past else None),past


def undergone(values):
    """Is it the same as before? And is that answer the same as the one before it?"""
    marks = ""
    while len(values)>1:
        values = [a==b for a,b in zip(values,values[1:])]
        marks += "=" if values[-1] else "!"
    return marks


def differ(states, meter):
    """What the names of these states went through, one content per depth, and each by name.

    The contents tell which courses exist, never whose they are. No outcome takes part.
    Not being shown is not a value: with "?" the course is that of being shown or not.
    """
    levels,names = {},{}
    for depth in range(1,len(states)):
        window = states[-depth-1:]
        shown = sorted(set().union(*window))
        meter.take(1+depth*len(shown))
        if shown:  # Where nothing can be seen, nothing was seen to stay the same.
            names = {name:undergone([s[name] for s in window]) if all(name in s for s in window) else
                     "?"+undergone([name in s for s in window]) for name in shown}
            seen,every = set(names.values()),[*map("".join,product("=!",repeat=depth))]
            levels[str(depth)] = {m:m in seen for m in (*every,*("?"+m for m in every if "!" in m))}
    return levels,names


def related(step):
    """The same step told by roles and differences. None if its operation is new in the task."""
    mine,past = roles(step.prefix,step.action)
    return None if mine is None else replace(
        step,signals={},refs=step.change,prefix=tuple(map(str,past)),action=str(mine))


def relational(conditions):
    """Does it depend on some transformation, or only on the order of the operations?"""
    return any(name.startswith(("r.","d.")) for name in conditions or ())


def travelled(plan):
    """A route on the common scale. The geometric mean does not penalize length by itself."""
    return dict(progress=round(plan["rate"]*plan["score"]**(1/len(plan["steps"])),3),
                rate=plan["rate"],cost=plan["cost"])


def combine(readings, meter):
    """Share one unit among readings by reliability. Overlapping evidence never adds up."""
    if not readings:
        return NEUTRAL
    focus = tr.attend({name:max(r["progress"],1-r["progress"]) for name,r in readings.items()},
                      meter,capacity=len(readings))
    mean = lambda field: round(sum(f.share*readings[f.key][field] for f in focus),3)
    return dict(progress=mean("progress"),rate=mean("rate"),cost=mean("cost"),
                attention=[dict(source=f.key,share=round(f.share,3),
                                **{k:readings[f.key][k] for k in ("progress","rate","cost")}) for f in focus])


class Integration:
    """Persistence and proposals. `Regulation` owns the transaction, the choice and its credit."""

    def __init__(self, regulation):
        self.r,self.engine = regulation,regulation.engine
        for statement in TABLES:
            self.engine.db.execute(statement)
        if "border" not in {name for _,name,*_ in self.engine.db.execute("PRAGMA table_info(m13_object)")}:
            self.engine.db.execute("ALTER TABLE m13_object ADD COLUMN border TEXT")
        # `change` is kept before the outcome. `relation` waits for it, and `held` follows it.
        present = {name for _,name,*_ in self.engine.db.execute("PRAGMA table_info(m13_step)")}
        for name in ("change","relation","held"):
            if name not in present:
                self.engine.db.execute(f"ALTER TABLE m13_step ADD COLUMN {name} TEXT")

    @property
    def writes(self):
        """Frozen criteria also freeze objects: they are neither revised nor consulted."""
        return self.r.second.write_enabled

    def _count(self, db, counts):
        db.executemany("""INSERT INTO m13_total VALUES(?,?,?)
            ON CONFLICT(ctx,name) DO UPDATE SET value=value+excluded.value""",
            [(self.engine.ctx,name,n) for name,n in counts.items() if n])

    # Tasks. A global result never becomes the result of a step.

    def begin(self, db):
        ctx = self.engine.ctx
        ref = db.execute("INSERT INTO m13_task(ctx,ops,status) VALUES(?,'[]','open')",(ctx,)).lastrowid
        db.execute("""DELETE FROM m13_task WHERE id IN (SELECT id FROM m13_task WHERE ctx=?
            ORDER BY status='open' DESC,id DESC LIMIT -1 OFFSET ?)""",(ctx,MEMORY))
        return ref

    def finish(self, db, task, outcome):
        if outcome is not None and type(outcome) is not bool:
            raise ValueError("El resultado global debe ser booleano o desconocido")
        if not db.execute("UPDATE m13_task SET status='closed',outcome=? WHERE id=? AND ctx=? AND status='open'",
                          (outcome,task,self.engine.ctx)).rowcount:
            raise ValueError("Tarea inexistente o ya cerrada")

    def tasks(self):
        return [dict(id=i,prefix=json.loads(ops),status=status,outcome=None if out is None else bool(out),
                     pending=pending)
                for i,ops,status,out,pending in self.engine.db.execute("""SELECT id,ops,status,outcome,
                    (SELECT max(choice) FROM m13_step s JOIN m10_choice c ON c.id=s.choice
                     WHERE s.task=t.id AND s.episode IS NULL)
                    FROM m13_task t WHERE ctx=? ORDER BY id DESC""",(self.engine.ctx,))]

    def _prefix(self, db, task):
        if task is None:
            return ()
        row = db.execute("SELECT ops FROM m13_task WHERE id=? AND ctx=? AND status='open'",
                         (task,self.engine.ctx)).fetchone()
        if not row:
            raise ValueError("Tarea inexistente o ya cerrada")
        if db.execute("""SELECT 1 FROM m13_step s JOIN m10_choice c ON c.id=s.choice
                WHERE s.task=? AND s.episode IS NULL""",(task,)).fetchone():
            raise ValueError("La tarea tiene un paso sin resolver")
        ops = tuple(json.loads(row[0]))
        if len(ops)>=MEMORY:
            raise ValueError("Tarea demasiado larga")
        return ops

    # Evidence.

    def _refer(self, db, regions, work, totals):
        """Name each declared region by its content. Equal contents share the reference."""
        refs = {}
        for region,content in sorted(regions.items()):
            text = _dump(content)
            work["reference"] += 1+len(content)
            totals["reference.created"] += (new := db.execute(
                "INSERT OR IGNORE INTO m13_ref(ctx,region,content) VALUES(?,?,?)",
                (self.engine.ctx,region,text)).rowcount)
            totals["reference.reused"] += 1-new
            refs[region], = db.execute("SELECT id FROM m13_ref WHERE ctx=? AND region=? AND content=?",
                                       (self.engine.ctx,region,text)).fetchone()
        return refs

    def _perceive(self, db, task, now, book, meter):
        """Compare the states seen on the way here, before anyone knows what it means."""
        if task is None or not now.prefix:
            return {},{}
        at = {}
        for signals,refs,prefix,held in db.execute("""SELECT signals,refs,prefix,held FROM m13_step
                WHERE ctx=? AND task=? AND episode IS NOT NULL ORDER BY choice""",(self.engine.ctx,task)):
            meter.take()
            at[len(json.loads(prefix))] = json.loads(signals),json.loads(refs),json.loads(held or "{}")
        states,n = [(now.signals,now.refs)],len(now.prefix)
        for k in range(n-1,max(n-1-REACH,-1),-1):
            if k not in at:  # A forgotten state is not an equal one.
                break
            states.insert(0,at[k][:2])
        levels,names = differ([{**{f"s.{k}":v for k,v in signals.items()},
                                **{f"d.{region}.{k}":v for region,ref in refs.items()
                                   for k,v in book.open(ref,meter).items()}} for signals,refs in states],meter)
        if n-1 in at and at[n-1][2]:
            levels[HELD] = at[n-1][2]
        return levels,names

    def _steps(self, db, family):
        if family.endswith(RELATED):
            return [told for s in self._steps(db,family[:-len(RELATED)]) if (told := related(s))]
        return [Step(json.loads(s),json.loads(r),tuple(json.loads(p)),a,e,
                     None if ok is None else bool(ok),bool(adv),bool(done),c,json.loads(change or "{}"))
                for s,r,p,a,e,ok,adv,done,c,change in db.execute("""SELECT signals,refs,prefix,action,episode,
                    local,advanced,progress,cost,change FROM m13_step
                    WHERE ctx=? AND family=? AND episode IS NOT NULL ORDER BY episode""",
                    (self.engine.ctx,family))]

    def _objects(self, db, family, action=None):
        found = defaultdict(list)
        for i,a,conditions,hits,misses,recent,used,border in db.execute("""SELECT id,action,conditions,
                hits,misses,recent,used,border
                FROM m13_object WHERE ctx=? AND family=? AND action=COALESCE(?,action) ORDER BY id""",
                (self.engine.ctx,family,action)):
            found[a].append(dict(id=i,action=a,conditions=json.loads(conditions),hits=hits,misses=misses,
                                 recent=json.loads(recent),used=used,
                                 border=None if border is None else json.loads(border)))
        return found

    @staticmethod
    def _view(step, slots, book, meter):
        """The same state with some regions at full resolution."""
        if not slots:
            return step.here
        shown = dict(step.here)
        for region in slots:
            if region in step.refs:
                del shown[f"r.{region}#{step.refs[region]}"]
                inside = book.open(step.refs[region],meter)
                shown |= {f"d.{region}.{k}":v for k,v in inside.items()}
        return shown

    @staticmethod
    def _holds(conditions, step, book, meter):
        """Read only the interior relations that the conditions name."""
        meter.take(1+len(conditions))
        for name,value in conditions.items():
            if name.startswith("d."):
                _,region,trait = name.split(".",2)
                if region not in step.refs or book.open(step.refs[region],meter).get(trait) is not value:
                    return False
            elif name.startswith("p.1="):
                if name[4:]!=step.last:
                    return False
            elif step.here.get(name) is not value:
                return False
        return True

    @staticmethod
    def _within(here, seen, book, meter):
        """Was every present value seen in that evidence? A new reference is asked by its traits."""
        meter.take(1+len(here))
        # A relation formed after that evidence could not have been noticed in it.
        new = [name for name,value in here.items() if (name,value) not in seen
               and not name.startswith((f"r.{HELD}#",f"d.{HELD}."))]
        if any(not name.startswith("r.") for name in new):
            return False
        for name in new:
            region,ref = name[2:].split("#")
            known = {pair for pair in seen if pair[0].startswith(f"d.{region}.")}
            for other,_ in seen:
                if other.startswith(f"r.{region}#"):
                    known |= {(f"d.{region}.{k}",v) for k,v in book.open(int(other.split("#")[1]),meter).items()}
            if not {(f"d.{region}.{k}",v) for k,v in book.open(int(ref),meter).items()}<=known:
                return False
        return True

    @staticmethod
    def _support(o, known):
        """Its latest outcomes, whether or not their episodes are still in the record."""
        if o["border"] is None:  # Stored before frontiers: only what can still be read.
            return [x for x in o["recent"] if x[0] in known]
        return [x for x in o["recent"] if 0<x[0]<=o["used"]]

    def _offers(self, now, rows, closed, loose, book, meter):
        """Which closed region stands out? The same contrast, one level down, over its traits."""
        inner,gains,looked = Meter((meter.limit-meter.used)//2),{},Counter()

        def inside(step):
            return {f"d.{region}.{k}":v for region in closed if region in step.refs
                    for k,v in book.open(step.refs[region],inner).items()}
        try:
            found = contrast(inside(now),[(frozenset(inside(s).items()),s.local,s.cost) for s in rows],inner)
            for name,(gain,*_) in found.items():
                region = name.split(".",2)[1]
                gains[region] = max(gain,gains.get(region,gain))
                looked[region] += 1
        except Exhausted:  # Too much detail to look inside: whole contents still tell them apart.
            gains = {region:loose.get(f"r.{region}#{now.refs[region]}",0) for region in closed}
        finally:
            meter.used += inner.used
        return {region:gain for region,gain in gains.items() if gain>0},looked

    def _search(self, now, rows, book, meter):
        """Contrast at low resolution. While in doubt, open the region that stands out."""
        def ask(slots, peers=0):
            here = self._view(now,slots,book,meter)
            pool = [(frozenset(self._view(s,slots,book,meter).items()),s.local,s.cost) for s in rows]
            return here,pertinent(here,pool,meter,peers)

        slots,opened = [],[]
        here,result = ask(slots)
        while not sure(result["progress"]) and len(slots)<OPEN and result["complete"]:
            closed = [region for region in now.refs if region not in slots]
            if not closed:
                break
            try:
                offers,looked = self._offers(now,rows,closed,result["loose"],book,meter)
                if not offers:
                    break
                best = tr.attend(offers,meter)[0]
                here,closer = ask([*slots,best.key],looked.total()-looked[best.key])
            except Exhausted:  # The reading at the previous resolution still answers.
                result = dict(result,complete=False)
                break
            slots.append(best.key)
            opened.append(dict(region=best.key,gain=round(best.score,3),before=result["progress"],
                               after=closer["progress"]))
            result = closer
        return result,opened,here

    def _judge(self, action, now, steps, objects, book, meter):
        """What the record says of one action here: reading, object, conditions and verdict."""
        rows = [s for s in steps if s.action==action and s.last==now.last and s.local is not None]
        out,mine = unread(),objects.get(action,())
        if not rows and not mine:
            return out
        try:
            meter.take(len(rows))
            if [s.local for s in rows if s.here==now.here][-2:]==[False,False]:
                out["veto"] = "state"  # The latest outcomes in this exact state agree against it.
            known,fits,shaken = {s.episode for s in rows},[],[]
            for o in mine:
                out["considered"] += 1
                recent = self._support(o,known)
                trusted = smooth(sum(ok for _,ok,_ in recent),len(recent))>=SURE
                kept = [x for x in recent if x[0] not in known]
                if (trusted or kept) and self._holds(o["conditions"],now,book,meter):
                    (fits if trusted else shaken).append((len(o["conditions"]),o["id"],o,recent if trusted else kept))
            if fits:
                *_,o,recent = max(fits,key=lambda x: x[:2])
                covered = [s for s in rows if self._holds(o["conditions"],s,book,meter)]
                border = (set().union(*(s.here.items() for s in covered if s.local)) if o["border"] is None
                          else set(map(tuple,o["border"])))
                # It only speaks within the values already seen when it was right.
                if self._within(now.here,border,book,meter):
                    # Known conditions spare the search, never the contrary evidence of this side.
                    covered = [s for s in covered if len(o["conditions"])==1 or s.local or self._within(s.here,border,book,meter)]
                    out.update(object=summary(recent),object_id=o["id"],conditions=o["conditions"],own=True,
                               contrast=summary([(None,s.local,s.cost) for s in covered]) if covered else None,
                               path=[(k,"supports") for k in o["conditions"] if not k.startswith("p.1=")])
            elif shaken:
                # Refuted, it no longer spares the search. What only it remembers is still evidence.
                *_,o,kept = max(shaken,key=lambda x: x[:2])
                if self._within(now.here,set(map(tuple,o["border"])),book,meter):
                    out.update(retained=summary(kept),retained_id=o["id"])
            against = out["own"]
            if not out["object"] and rows:
                result,out["opened"],here = self._search(now,rows,book,meter)
                out.update(contrast={k:result[k] for k in ("progress","rate","cost","support")},
                           path=result["path"],complete=result["complete"],ambiguous=result["ambiguous"],
                           conditions={**{k:here[k] for k,_ in result["path"] if k!=RECENT},f"p.1={now.last}":True})
                side = result["progress"]>=.5
                against = out["own"] = self._within(
                    here,set().union(*(traits for traits,ok,_ in result["pool"] if ok is side)),book,meter)
            # Failures elsewhere are ignorance of this case, not a contradiction.
            if (not out["veto"] and against and not out["ambiguous"] and out["contrast"] and out["contrast"]["progress"]<=AGAINST and
                    any(k!=RECENT for k,_ in out["path"])):
                out["veto"] = "condition"
        except Exhausted:
            out["complete"] = False
        return out

    def _met(self, action, now, steps, book, meter):
        """Was it ever right after such a transformation? Without live evidence nobody can tell."""
        told = lambda change: Step({},change,())
        seen = set()
        for s in steps:
            if s.action==action and s.last==now.last and s.local and s.change:
                seen |= self._view(told(s.change),s.change,book,meter).items()
                meter.take()
        return not seen or self._within(told(now.change).here,seen,book,meter)

    def _relate(self, action, now, steps, objects, book, meter):
        """The question of `_judge`, told by roles and differences. It never restricts.

        `steps` are already related. What no outcome has shown to depend on a transformation is
        left to `_form`. Outside the frontier there is no reading: that is ignorance.
        """
        at = related(replace(now,action=action))
        if at is None:
            return None
        item = self._judge(at.action,at,steps,objects,book,meter)
        meter.take(len(steps))
        rows = [s for s in steps if s.action==at.action and s.last==at.last and s.local is not None]
        mine = [o for o in objects.get(at.action,()) if relational(o["conditions"]) and f"p.1={at.last}" in o["conditions"]]
        matters = relational(item["conditions"])
        found = item["object"] or item["contrast"]
        side = not found or found["progress"]>=.5
        near = [s for s in rows if not matters or s.local is side and self._holds(item["conditions"],s,book,meter)]
        seen = {tuple(pair) for o in mine if o["id"]==item["object_id"] for pair in o["border"] or ()}
        for s in near:
            seen |= self._view(s,s.refs,book,meter).items()
        shown = self._view(at,at.refs,book,meter)
        residue = [[k,v] for k,v in shown.items() if (k,v) not in seen]
        exact = [s for s in rows if s.here==at.here][-2:]
        levels = lambda refs: {k:v for k,v in refs.items() if k!=HELD}
        if matters and [s.local for s in exact]==[not side]*2:  # It is covered, and this very case denies it.
            state,found = "exception",summary([(None,s.local,s.cost) for s in exact])
        elif (matters and not item["own"]) or any(not k.startswith(f"d.{HELD}.") for k,_ in residue):
            state = "unknown"
        elif not matters:
            state = "indifferent"
        else:
            state = "recognized" if any(levels(s.refs)==levels(at.refs) for s in near) else "approximate"
        speaks = state in ("recognized","approximate","exception") and found and sure(found["progress"])
        trusted = any(smooth(sum(ok for _,ok,_ in o["recent"]),len(o["recent"]))>=SURE for o in mine)
        return dict(role=at.action,state=state,conditions=item["conditions"] if matters else None,
                    object=item["object_id"],reading=found if speaks else None,residue=residue,
                    # It is known to depend on something that this case does not settle.
                    silent=state=="unknown" and trusted,complete=item["complete"],
                    forms=bool(matters and item["contrast"] and item["contrast"]["progress"]>=.5))

    def _form(self, action, now, steps, meter):
        """The same question by roles, only from other names. A new role proposes nothing."""
        mine,past = roles(now.prefix,action)
        if mine is None:
            return None
        describe = lambda past: {f"p.{k}={past[-k] if len(past)>=k else ''}":True for k in (2,3)}
        rows = []
        for s in steps:
            meter.take(1+len(s.prefix))
            if s.local is None or s.action==action or not s.prefix:
                continue
            role,before = roles(s.prefix,s.action)
            if role==mine and before[-1]==past[-1]:
                rows.append((frozenset(describe(before).items()),s.local,s.cost))
        if not rows:
            return None
        result = pertinent(describe(past),rows,meter)
        return {k:result[k] for k in ("progress","rate","cost","support")} if result["progress"]>=SURE else None

    # The intention in force.

    def _intention(self, db, family, now, task, actions, meter):
        """Continue an adopted route only from its goal, and only while its links hold."""
        ctx = self.engine.ctx
        row = db.execute("SELECT choice,plan,status FROM m12_trace WHERE ctx=? AND family=? ORDER BY choice DESC LIMIT 1",
                         (ctx,family)).fetchone()
        if not row or row[2] not in LIVE:
            return None,None
        choice,trace = row[0],json.loads(row[1])
        meter.take(1)
        if (trace.get("goal") is None or trace.get("task")!=task or
                db.execute("SELECT 1 FROM m11_turn WHERE ctx=? AND family=? AND choice>?",(ctx,family,choice)).fetchone()):
            return None,None
        result = dict(choice=choice,goal=trace["goal"],status="missed",inhibited=[])
        if trace["goal"]!=now.signals:
            return result,None
        steps = trace["selected"]["steps"][1:]
        links = {(_dump(s),a) for s,a in zip(trace["selected"]["states"],steps)}
        rows = self.r._observations(family)
        meter.take(len(rows))
        rows = [x for x in rows if (_dump(x["start"]),x["action"]) in links]
        found = tr.reflect(rows,now.signals,[a for a in steps[:1] if a in actions],meter,depth=len(steps))
        plan = found["selected"]
        if plan and plan["steps"]==steps:
            return dict(result,status="held"),plan
        return dict(result,status="refuted",inhibited=found["inhibited"]),None

    # One choice.

    def choose(self, db, family, signals, actions, *, base, predictions, episodes, state, regions,
               task, trace, subgoals, budget):
        """Return the chosen action, the trace to store and the auditable proposal."""
        ledger,totals = Ledger(budget),Counter(decisions=1)
        prefix = self._prefix(db,task)
        refs = self._refer(db,regions or {},ledger.parts,totals)
        ledger.meter.used += ledger.parts["reference"]  # Already done, whatever is left.
        now,book = Step(signals,refs,prefix),Contents(db)
        steps,objects = self._steps(db,family),self._objects(db,family) if self.writes else {}
        judged,forms,routes,intention = {},{},[],None
        incomplete,asked,names,relations,doubtful,known = [],False,{},{},[],False
        try:
            with ledger.part("difference",2) as meter:  # Perceived first, and kept whatever follows.
                levels,names = self._perceive(db,task,now,book,meter)
                work = Counter()
                now = replace(now,change=self._refer(db,levels,work,Counter()))
                meter.used += work["reference"]
        except Exhausted:
            incomplete.append("difference")
        try:
            with ledger.part("reading") as meter:
                meter.take(len(steps)+sum(map(len,objects.values())))
            for i,action in enumerate(actions):  # An equal share: order grants no evidence.
                with ledger.part("contrast",len(actions)-i+1) as meter:
                    judged[action] = self._judge(action,now,steps,objects,book,meter)
            settled = any(map(firm,judged.values()))  # Roles are foreign names: they would not count.
            if now.change:
                try:
                    with ledger.part("relation",2) as meter:
                        # A success after another transformation does not close the question.
                        doubtful = [a for a in actions if firm(judged[a]) and not self._met(a,now,steps,book,meter)]
                        known = any(firm(judged[a]) and a not in doubtful for a in actions)
                        if not known:
                            meter.take(len(steps))
                            told = [x for s in steps if (x := related(s))]
                            learned = self._objects(db,family+RELATED) if self.writes else {}
                            meter.take(sum(map(len,learned.values())))
                    for i,action in enumerate(() if known else actions):
                        if not judged[action]["veto"]:
                            asked = True
                            with ledger.part("relation",len(actions)-i+1) as meter:
                                relations[action] = self._relate(action,now,told,learned,book,meter)
                except Exhausted:
                    incomplete.append("relation")
            told_by = {a:x for a,x in relations.items() if x}
            for i,action in enumerate(actions):
                item,other = judged[action],told_by.get(action)
                if other and (other["reading"] or other["silent"]):
                    forms[action] = other["reading"]
                elif prefix and not settled and not item["veto"] and not (item["contrast"] and sure(item["contrast"]["progress"])):
                    asked = True
                    with ledger.part("procedure",len(actions)-i+1) as meter:
                        try:
                            forms[action] = self._form(action,now,steps,meter)
                        except Exhausted:
                            incomplete.append(f"procedure:{action}")
            strange = {a for a,x in told_by.items() if x["state"]=="unknown"}
            if any(forms.get(a) and forms[a]["progress"]>=SURE for a in told_by if a not in strange):
                for action in strange:  # What answers within its frontier needs no conjecture beyond another.
                    forms[action] = None
        except Exhausted:
            incomplete.append("reading")
        judged = {a:judged.get(a) or unread(False) for a in actions}
        incomplete += [f"contrast:{a}" for a in actions if not judged[a]["complete"]]
        if subgoals:
            with ledger.part("goal") as meter:
                try:
                    intention,plan = self._intention(db,family,now,task,actions,meter)
                    if plan:
                        routes.append(("goal",plan))
                except Exhausted:
                    incomplete.append("goal")
        if trace:
            routes += [("reflection",plan) for plan in (trace["selected"],*trace["alternatives"])
                       if plan and (subgoals or len(plan["steps"])==1)]
        with ledger.part("validation") as meter:
            routes = [(source,plan) for source,plan in routes
                      if not self._contradicted(plan,now,task is not None,judged,steps,book,meter,incomplete)]

        # The same history that inhibits repetition, now in the full state of the step.
        history = [(s.action,s.key,s.progress or s.advanced,s.cost) for s in steps]
        exact = now.key if steps else state

        meter = Meter(WORK)  # Selecting is bounded and never optional.
        best = {}
        for source,plan in routes:  # One route per action. The intention comes first in ties.
            rival = best.get(plan["steps"][0])
            if rival is None or (-plan["rate"],plan["cost"])<(-rival[1]["rate"],rival[1]["cost"]):
                best[plan["steps"][0]] = source,plan
        readings,foreign = {},{}
        for a in actions:
            item,mine = judged[a],[s for s in steps if s.action==a]
            same = [s for s in mine if s.last==now.last]
            route = best.get(a) if not item["veto"] else None
            readings[a] = found = {}
            # Access is not pertinence: what was read here may belong to another situation.
            foreign[a] = {"procedure",*(("stable","contrast") if item["contrast"] and not item["own"] else ())}
            # A step that opened a continuation, or that belongs to another position, is
            # not a failure here. A route already includes the episodes of its first link.
            if (predictions[a]["rate"] is not None and (same or not mine) and
                    not any(s.local and not s.progress for s in same) and
                    not (route and len(route[1]["steps"])>1)):
                found["stable"] = predictions[a]
            if item["contrast"]:
                found["contrast"] = item["contrast"]
            if not item["veto"]:  # Neither frequency nor reflection reopens a contradicted action.
                if item["object"] or item["retained"]:
                    found["prefix"] = item["object"] or item["retained"]
                if forms.get(a):
                    found["procedure"] = forms[a]
                if route:
                    found[route[0]] = travelled(route[1])
            if a in doubtful and (known or any(x and x["reading"] for x in relations.values())):
                foreign[a] |= {"stable","contrast","prefix"}  # Its own, but from another transformation.
        # Foreign evidence guides while nothing of one's own is sure. Then it is only reported.
        settled = any(r["progress"]>=SURE for a in actions if not judged[a]["veto"]
                      for source,r in readings[a].items() if source not in foreign[a])
        foreign = {a:sorted(foreign[a] & readings[a].keys()) for a in actions}
        if settled:
            readings = {a:{k:r for k,r in readings[a].items() if k not in foreign[a]} for a in actions}
        combined = {a:combine(readings[a],meter) for a in actions}
        allowed = tuple(a for a in actions if not judged[a]["veto"]) or actions
        action,competition = select(allowed,combined,history or episodes,exact,meter)
        ledger.parts["selection"] = meter.used
        coverage = self._coverage(action,judged,refs,asked,intention,trace,combined)
        sources = {x["source"] for x in combined[action]["attention"]}
        winner = next((best[action] for s in ("goal","reflection") if s in sources),None)
        trace = self._adopt(trace,winner,intention,self.engine.ctx,family,signals,actions,task)
        vetoed = {a:judged[a]["veto"] for a in actions if judged[a]["veto"]}
        abstain = len(vetoed)==len(actions)
        for name,status in coverage.items():
            totals[f"{name}.{status}"] += 1
        totals["resolution.opened"] = sum(len(judged[a]["opened"]) for a in actions)
        totals["incomplete"],totals["abstain"] = bool(incomplete),abstain
        if winner and len(winner[1]["steps"])>1:
            totals["goal.adopted"] = 1
        joint = dict(base_action=base,action=action,task=task,prefix=list(prefix),refs=refs,vetoed=vetoed,
                     abstain=abstain,coverage=coverage,readings={a:combined[a] for a in actions},
                     evidence={a:dict(path=[list(p) for p in judged[a]["path"]],opened=judged[a]["opened"],
                                      object=judged[a]["object_id"],support=(judged[a]["contrast"] or {}).get("support",0),
                                      own=judged[a]["own"],ambiguous=judged[a]["ambiguous"],
                                      retained=judged[a]["retained_id"],foreign=foreign[a])
                               for a in actions},
                     settled=settled,competition=competition,intention=intention,incomplete=incomplete,audit_work=0,
                     differences=dict(levels={k:[m for m,there in book.open(ref,Meter(WORK)).items() if there]
                                              for k,ref in now.change.items() if k!=HELD},
                                      names=names,refs=now.change,
                                      held=[int(i) for i in (book.open(now.change[HELD],Meter(WORK)) if HELD in now.change else ())]),
                     relations={a:relations.get(a) for a in actions},doubtful=doubtful)
        item = judged[action]
        shaped = item["contrast"] and item["contrast"]["progress"]>=.5
        relation = relations.get(action)
        return action,trace,joint,(ledger,totals,item["conditions"] if shaped else None,
                                   relation["conditions"] if relation and relation["forms"] else None)

    def _contradicted(self, plan, now, placed, judged, steps, book, meter, incomplete):
        """Each link of a route must survive the same restriction, in its own state."""
        for i,action in enumerate(plan["steps"]):
            if i==0:
                veto = judged[action]["veto"] if action in judged else None
            elif i<=len(plan["states"]):
                # Without a task there are no positions, neither here nor in the evidence.
                at = Step(plan["states"][i-1],{},(*now.prefix,*plan["steps"][:i]) if placed else ())
                item = self._judge(action,at,steps,{},book,meter)
                if not item["complete"]:
                    incomplete.append(f"validation:{action}")
                veto = item["veto"]
            else:
                veto = None
            if veto:
                return True
        return False

    @staticmethod
    def _coverage(action, judged, refs, asked, intention, trace, combined):
        """Trace evidence actually consumed. Never re-run selection without a source."""
        mine = judged[action]
        sources = {x["source"] for x in combined[action]["attention"] if x["share"]>0}
        path = [key for key,_ in mine["path"]]
        seen = any(x["contrast"] for x in judged.values())
        cases = dict(
            modulation=(seen,bool(path) and "contrast" in sources),
            contrast=(seen,"contrast" in sources or any(x["veto"] for x in judged.values())),
            reference=(bool(refs),any(k.startswith(("r.","d.")) for k in path)),
            resolution=(any(x["opened"] for x in judged.values()) or any(k.startswith("d.") for k in path),
                        any(k.startswith("d.") for k in path)),
            procedure=(asked,"procedure" in sources),
            prefix=(any(x["considered"] for x in judged.values()),"prefix" in sources),
            reflection=(bool(trace),"reflection" in sources),
            goal=(bool(intention),"goal" in sources))
        return {name:"used" if used else "consulted" if consulted else "absent"
                for name,(consulted,used) in cases.items()}

    @staticmethod
    def _adopt(trace, winner, intention, context, family, signals, actions, task):
        """Only the route that supports the executed action opens or continues an intention."""
        if not winner:
            if trace and trace["status"]=="direct":
                trace["status"] = "proposed"  # Found, but not what was executed.
            if trace:
                trace["task"] = task
            return trace
        source,plan = winner
        trace = trace or dict(question=dict(context=context,family=family,signals=dict(signals),actions=list(actions)),
                              kind="continuation",selected=None,alternatives=[],inhibited=[],depth=0,count=0,
                              work=0,goal=None,discarded=0,status="no_path")
        others = [p for p in (trace["selected"],*trace["alternatives"]) if p and p["steps"]!=plan["steps"]]
        long = len(plan["steps"])>1
        trace.update(selected=plan,alternatives=others,origin=source,task=task,
                     continues=intention["choice"] if source=="goal" else None,
                     goal=plan["states"][0] if long else None,status="pursuing" if long else "direct")
        return trace

    def record(self, db, ref, family, joint, signals, rest):
        """Keep the open step. Its credit waits for `Regulation.learn`."""
        ledger,totals,conditions,relation = rest
        ctx = self.engine.ctx
        ledger.parts["writing"] += 1
        joint["work"] = dict(ledger.parts,total=sum(ledger.parts.values()))
        db.execute("""INSERT INTO m13_step(choice,ctx,family,task,signals,refs,prefix,action,conditions,trace,
            change,relation) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)""",
            (ref,ctx,family,joint["task"],_dump(signals),_dump(joint["refs"]),json.dumps(joint["prefix"]),joint["action"],
             _dump(conditions) if conditions else None,_dump(joint),_dump(joint["differences"]["refs"]),
             _dump(relation) if relation else None))
        db.execute("""DELETE FROM m13_step WHERE ctx=? AND episode IS NULL AND choice NOT IN
            (SELECT id FROM m10_choice WHERE ctx=?)""",(ctx,ctx))
        db.execute("""UPDATE m13_step SET trace=NULL WHERE ctx=? AND trace IS NOT NULL AND choice NOT IN
            (SELECT choice FROM m13_step WHERE ctx=? ORDER BY choice DESC LIMIT ?)""",(ctx,ctx,tr.CAPACITY))
        self._count(db,totals+Counter({f"work.{k}":v for k,v in ledger.parts.items()}))

    # One outcome.

    def learn(self, db, ref, episode, progress, cost, changed, local):
        """Close the step with what was observed. Returns the work, or None if it is not one."""
        ctx = self.engine.ctx
        row = db.execute("""SELECT family,task,signals,refs,prefix,action,conditions,change,relation FROM m13_step
            WHERE choice=? AND ctx=? AND episode IS NULL""",(ref,ctx)).fetchone()
        if not row:
            return None
        family,task,signals,refs,prefix,action,conditions,change,relation = row
        advanced = progress or changed or local is True
        db.execute("UPDATE m13_step SET episode=?,local=?,advanced=?,progress=?,cost=? WHERE choice=?",
                   (episode,local,advanced,progress,cost,ref))
        ledger,totals = Ledger(WORK),Counter(resolved=1)
        ledger.parts["writing"] += 1
        if advanced and task is not None:
            ledger.parts["writing"] += db.execute("""UPDATE m13_task SET ops=json_insert(ops,'$[#]',?)
                WHERE id=? AND status='open'""",(action,task)).rowcount
        step = Step(json.loads(signals),json.loads(refs),tuple(json.loads(prefix)),action,episode,local,
                    advanced,progress,cost,json.loads(change or "{}"))
        if self.writes and local is not None:
            try:
                with ledger.part("objects") as meter:
                    ledger.parts["writing"] += self._shape(db,family,step,json.loads(conditions or "{}"),meter)
                if step.change and (told := related(step)):  # The same revision, one level up.
                    held = []
                    with ledger.part("relations") as meter:
                        ledger.parts["writing"] += self._shape(db,family+RELATED,told,json.loads(relation or "{}"),meter,held)
                    if held:  # What was met here is something to notice in the next step.
                        db.execute("UPDATE m13_step SET held=? WHERE choice=?",
                                   (_dump({str(i):local for i in held[-TRAITS:]}),ref))
            except Exhausted:
                totals["incomplete"] += 1
        plan = db.execute("SELECT plan,status FROM m12_trace WHERE choice=? AND ctx=?",(ref,ctx)).fetchone()
        if plan:
            trace = json.loads(plan[0])
            if trace.get("goal") is not None or trace.get("continues") is not None:
                totals[f"goal.{plan[1]}"] += 1  # reached, completed, discarded, refuted...
        # As with episodes: only the latest outcomes in one exact state, then the latest ones.
        db.execute("""DELETE FROM m13_step WHERE choice IN (SELECT choice FROM (
            SELECT choice,episode,ROW_NUMBER() OVER(PARTITION BY action,signals,refs,prefix ORDER BY episode DESC) AS age
            FROM m13_step WHERE ctx=? AND family=? AND episode IS NOT NULL)
            ORDER BY age>?,episode DESC LIMIT -1 OFFSET ?)""",(ctx,family,tr.CAPACITY,MEMORY))
        # A content is kept while a step or an object names it, so its return is recognized.
        db.execute("""DELETE FROM m13_ref WHERE ctx=? AND id NOT IN (
            SELECT j.value FROM m13_step s,json_each(s.refs) j WHERE s.ctx=? UNION
            SELECT j.value FROM m13_step s,json_each(s.change) j WHERE s.ctx=? UNION
            SELECT CAST(substr(j.key,instr(j.key,'#')+1) AS INTEGER) FROM m13_object o,json_each(o.conditions) j
            WHERE o.ctx=? AND j.key LIKE 'r.%')""",(ctx,ctx,ctx,ctx))
        self._count(db,totals+Counter({f"work.{k}":v for k,v in ledger.parts.items()}))
        return sum(ledger.parts.values())

    def _enclose(self, border, steps, book, meter):
        """Extend a frontier with the values of these successes. The latest ones are kept."""
        found = dict.fromkeys(map(tuple,border))
        for step in steps:
            shown = self._view(step,step.refs,book,meter)
            meter.take(len(shown))
            for pair in shown.items():
                found.pop(pair,None)
                found[pair] = None
        return list(map(list,found))[-BORDER:]

    def _shape(self, db, family, step, conditions, meter, held=None):
        """Revise the objects this outcome belongs to, and form one if it confirmed its reading.

        `held` receives those whose conditions this step meets.
        """
        ctx,book,n = self.engine.ctx,Contents(db),0
        known = self._objects(db,family,step.action)[step.action]
        mine = [step.episode,step.local,step.cost]
        rows = None

        def covered(conditions):
            nonlocal rows
            if rows is None:
                rows = [s for s in self._steps(db,family) if s.action==step.action and s.local is not None]
            return [s for s in rows if self._holds(conditions,s,book,meter)]

        for o in known:
            if self._holds(o["conditions"],step,book,meter):
                if held is not None:
                    held.append(o["id"])
                border,recent = o["border"],[*o["recent"],mine]
                if border is None:  # Stored before frontiers: rebuilt from what can still be read.
                    seen = covered(o["conditions"])
                    live = {s.episode for s in seen}
                    recent = [x for x in recent if x[0] in live]
                    border = self._enclose([],[s for s in seen if s.local],book,meter)
                elif step.local:
                    border = self._enclose(border,[step],book,meter)
                # A prefix alone has no discriminating condition to scope a counterexample.
                elif len(o["conditions"])>1 and not self._within(step.here,set(map(tuple,border)),book,meter):
                    recent = o["recent"]  # An exception beyond its frontier confirms it.
                n += db.execute("UPDATE m13_object SET hits=hits+?,misses=misses+?,recent=?,used=?,border=? WHERE id=?",
                                (step.local,not step.local,json.dumps(recent[-tr.CAPACITY:]),
                                 step.episode,json.dumps(border,ensure_ascii=False),o["id"])).rowcount
        if not step.local or not conditions or any(o["conditions"]==conditions for o in known):
            return n
        seen = covered(conditions)
        good = [s for s in seen if s.local]
        border = self._enclose([],good,book,meter)
        side = set(map(tuple,border))
        claimed = [s for s in seen if len(conditions)==1 or s.local or self._within(s.here,side,book,meter)]
        new = db.execute("""INSERT INTO m13_object(ctx,family,action,conditions,hits,misses,recent,used,border)
            VALUES(?,?,?,?,?,?,?,?,?)""",(ctx,family,step.action,_dump(conditions),len(good),len(seen)-len(good),
                                          json.dumps([[s.episode,s.local,s.cost] for s in claimed[-tr.CAPACITY:]]),
                                          step.episode,json.dumps(border,ensure_ascii=False))).lastrowid
        if held is not None:
            held.append(new)
        base = family.removesuffix(RELATED)  # Both levels share one limit.
        db.execute("""DELETE FROM m13_object WHERE id IN (SELECT id FROM m13_object
            WHERE ctx=? AND family IN (?,?) ORDER BY used DESC,id DESC LIMIT -1 OFFSET ?)""",
            (ctx,base,base+RELATED,MEMORY))
        return n+1

    def inspect(self):
        db,ctx = self.engine.db,self.engine.ctx
        size = lambda table,*fields: db.execute("SELECT count(*),COALESCE(sum("+"+".join(
            f"length(CAST(COALESCE({f},'') AS BLOB))" for f in fields)+f"),0) FROM {table} WHERE ctx=?",(ctx,)).fetchone()
        tables = dict(m13_task=("ops",),m13_ref=("region","content"),m13_object=("conditions","recent","border"),
                      m13_step=("signals","refs","prefix","conditions","trace","change","relation","held"))
        listed = lambda family: sorted((o for group in self._objects(db,family).values() for o in group),
                                       key=lambda o: o["id"])
        return dict(
            tasks=self.tasks(),objects=listed(FAMILY),relations=listed(FAMILY+RELATED),
            references=[dict(id=i,region=region,content=json.loads(content)) for i,region,content in
                        db.execute("SELECT id,region,content FROM m13_ref WHERE ctx=? ORDER BY id",(ctx,))],
            steps=[dict(choice=i,task=t,action=a,prefix=json.loads(p),local=None if ok is None else bool(ok),
                        advanced=bool(adv),progress=bool(done),cost=c) for i,t,a,p,ok,adv,done,c in db.execute(
                       """SELECT choice,task,action,prefix,local,advanced,progress,cost FROM m13_step
                       WHERE ctx=? AND episode IS NOT NULL ORDER BY episode""",(ctx,))],
            traces=[json.loads(t) for t, in db.execute(
                "SELECT trace FROM m13_step WHERE ctx=? AND trace IS NOT NULL ORDER BY choice DESC",(ctx,))],
            totals=dict(db.execute("SELECT name,value FROM m13_total WHERE ctx=? ORDER BY name",(ctx,))),
            stored={t:dict(zip(("rows","bytes"),size(t,*f))) for t,f in tables.items()})

    def discard(self, db, ref):
        db.execute("DELETE FROM m13_step WHERE choice=? AND ctx=?",(ref,self.engine.ctx))


def check_regions(regions):
    if not isinstance(regions,dict) or len(regions)>REGIONS:
        raise ValueError("Regiones fuera de rango")
    for region,content in regions.items():
        _name(region)
        if "." in region or "#" in region:
            raise ValueError("El nombre de una región no admite '.' ni '#'")
        _booleans(content)
        if not content:
            raise ValueError("Una región necesita al menos un rasgo")
