"""Vocabulary-free episodic induction. No legacy parser or domain rules."""
from __future__ import annotations

from collections import defaultdict
from dataclasses import asdict, dataclass, replace
from . import abstraction as ab, trajectory as tr
import json
from pathlib import Path
import re
import sqlite3
from unicodedata import normalize

X, Y = "{0}", "{1}"


def tokens(text: str) -> tuple[str, ...]:
    if len(text) > 1024:
        raise ValueError("Texto demasiado largo")
    result = tuple(re.findall(r"\w+", normalize("NFC", text).casefold()))
    if not 1 <= len(result) <= 32:
        raise ValueError("Usa entre 1 y 32 unidades por ejemplo")
    return result


def norm(text: str) -> str:
    return " ".join(tokens(text))


class Exhausted(Exception):
    pass


@dataclass
class Meter:
    limit: int
    used: int = 0

    def take(self, n: int = 1) -> None:
        if n > self.limit - self.used:
            raise Exhausted
        self.used += n


@dataclass(frozen=True)
class Answer:
    state: str
    text: str = ""
    proof: tuple = ()
    gaps: tuple = ()
    cost: int = 0
    decisions: tuple[tr.Jump, ...] = ()
    trial: int | None = None
    attention: tuple[tr.Focus, ...] = ()
    question: ab.Question | None = None  # What the engine would ask next.
    question_context: str | None = None
    provenance: tuple[dict, ...] = ()  # Transferred operations used by the proof.


def bind(pattern: str, row: tuple[str, ...]):
    parts = pattern.split()
    # Anchors delimit variable spans. Multiple possible parses require abstention.
    missing = len(row)-len(parts)
    if missing<0 or missing>6:
        return None
    parsed = []
    for xsize in range(1,min(4,missing+1)+1):
        sizes = {X:xsize,Y:missing+2-xsize}
        if Y in parts and sizes[Y]>4:
            continue
        slots = {}
        offset = 0
        for marker in parts:
            if marker in sizes:
                stop = offset+sizes[marker]
                if stop>len(row):
                    break
                slots[marker] = " ".join(row[offset:stop])
                offset = stop
            elif offset<len(row) and marker==row[offset]:
                offset += 1
            else:
                break
        else:
            if offset==len(row):
                parsed.append(slots)
    return parsed[0] if len(parsed)==1 else None


def frames(lessons, meter: Meter):
    """Find independently varying slots shared across a prompt and its reply."""
    votes = defaultdict(set)
    for _,q,a in lessons:
        if not q:
            continue
        prompt, reply = q.split(), a.split()
        if len(prompt)<2 or len(reply)<3:
            continue
        for i,x in enumerate(prompt):
            meter.take()
            if prompt.count(x)!=1 or reply.count(x)!=1:
                continue
            form = prompt.copy()
            form[i] = X
            for j,y in enumerate(reply):
                meter.take()
                if y==x or y in prompt:
                    continue
                relation = reply.copy()
                relation[reply.index(x)],relation[j] = X,Y
                votes[" ".join(form)," ".join(relation)].add((x,y))
    result = []
    for (q,r),examples in sorted(votes.items()):
        meter.take(len(examples))
        if min(len({t[i] for t in examples}) for i in (0,1))>=2:
            result.append([q,r])
    return result


def extract(rows, relations, meter):
    graph = defaultdict(lambda: defaultdict(dict))
    for ref,_,text in rows:
        row = tuple(text.split())
        for relation in relations:
            meter.take()
            slots = bind(relation,row)
            if slots:
                graph[slots[X]][relation].setdefault(slots[Y],ref)
    return graph


def compose(graph,meter,partial=None):
    """Induce partial operation equalities from triangles. A counterexample vetoes.

    Unrefuted equalities with too few witnesses are appended to `partial`.
    """
    witnesses = defaultdict(list)
    rejected = set()
    for a,edges in graph.items():
        for r,mids in edges.items():
            for mid,ref in mids.items():
                meter.take()
                if mid==a:
                    continue
                for s,ends in graph.get(mid,{}).items():
                    for goal,targets in edges.items():
                        meter.take()
                        if goal in (r,s):
                            continue
                        key = goal,r,s
                        if len(mids)!=1 or len(ends)!=1 or len(targets)!=1 or ends.keys()!=targets.keys():
                            rejected.add(key)
                            continue
                        end = next(iter(ends))
                        if end not in (a,mid):
                            witnesses[key].append([a,mid,end,ref,ends[end],targets[end]])
    rules = []
    for key,rows in sorted(witnesses.items()):
        meter.take(len(rows))
        if key in rejected:
            continue
        if min(len({w[i] for w in rows}) for i in range(3))>=2:
            rules.append([*key,rows])
        elif partial is not None:
            # One record read under two relations is not a triangle.
            rows = [w for w in rows if len(set(w[3:]))==3]
            if rows:
                partial.append([*key,rows])
    return rules


class AssociativeEngine:
    """All persisted learning is scoped to the supplied SQLite file and context."""

    def __init__(self, path: str | Path = ":memory:", context: str = ""):
        self.ctx = normalize("NFC",context).strip().casefold()
        self.db = sqlite3.connect(str(path))
        self.db.executescript("""
            CREATE TABLE IF NOT EXISTS m8_memory(
                id INTEGER PRIMARY KEY AUTOINCREMENT, ctx TEXT, source TEXT,
                q TEXT, a TEXT, UNIQUE(ctx,source,q,a));
            CREATE INDEX IF NOT EXISTS m8_query ON m8_memory(ctx,q);
            CREATE TABLE IF NOT EXISTS m8_state(
                ctx TEXT PRIMARY KEY, revision INTEGER DEFAULT 0, model TEXT);
        """)
        with self.db:
            self.db.execute("INSERT OR IGNORE INTO m8_state(ctx) VALUES(?)",(self.ctx,))
        tr.install(self.db)
        self._cache = None

    def __enter__(self):
        return self

    def __exit__(self,*args):
        self.close()

    def close(self):
        self.db.close()

    def educate(self, text: str, source: str = "input") -> int:
        """Accept short accounts or adjacent question and answer turns."""
        count = 0
        pending = ""
        items = []
        lines = (part for line in text.splitlines() for part in
                 ([line] if "=>" in line else re.split(r"(?<=[.!?])\s+",line.strip())))
        for sentence in lines:
            if not sentence.strip():
                continue
            if "=>" in sentence:
                if pending:
                    raise ValueError("Pregunta sin respuesta")
                q,a = sentence.split("=>",1)
                items.append((norm(q),norm(a)))
            elif sentence.endswith("?"):
                if pending:
                    raise ValueError("Pregunta sin respuesta")
                pending = norm(sentence)
            else:
                items.append((pending,norm(sentence)))
                pending = ""
        if pending:
            raise ValueError("Pregunta sin respuesta")
        with self.db:
            for q,a in items:
                count += self.db.execute("INSERT OR IGNORE INTO m8_memory(ctx,source,q,a) VALUES(?,?,?,?)",
                                         (self.ctx,source,q,a)).rowcount
            if count:
                self._invalidate()
        return count

    def _invalidate(self):
        self.db.execute("UPDATE m8_state SET revision=revision+1,model=NULL WHERE ctx=?", (self.ctx,))
        self._cache = None

    def teach(self, question: str, answer: str, source: str = "input") -> bool:
        return self._write(norm(question),norm(answer),source)

    def observe(self, statement: str, source: str = "input") -> bool:
        if "?" in statement or "¿" in statement:
            raise ValueError("Una pregunta no es una observación")
        return self._write("",norm(statement),source)

    def _write(self,q,a,source):
        with self.db:
            return self._insert(q,a,source)

    def _insert(self,q,a,source):
        """The caller owns the transaction."""
        added = self.db.execute("INSERT OR IGNORE INTO m8_memory(ctx,source,q,a) VALUES(?,?,?,?)",
                                (self.ctx,source,q,a)).rowcount
        if added:
            self._invalidate()
        return bool(added)

    def retract(self,source: str) -> int:
        with self.db:
            count = self.db.execute("DELETE FROM m8_memory WHERE ctx=? AND source=?",
                                    (self.ctx,source)).rowcount
            if count:
                self._invalidate()
            return count

    def needs_sleep(self) -> bool:
        """New observations invalidate the snapshot. A clean read needs no writer lock."""
        return bool(self.db.execute("SELECT model IS NULL FROM m8_state WHERE ctx=?",
                                    (self.ctx,)).fetchone()[0])

    def sleep(self, budget: int = 50000) -> dict:
        if not 1<=budget<=1000000:
            raise ValueError("Presupuesto fuera del intervalo permitido")
        meter = Meter(budget)
        try:
            with self.db:
                self.db.execute("BEGIN IMMEDIATE")
                return self._consolidate(meter)
        except Exhausted:
            return dict(state="budget",cost=meter.used)

    def _consolidate(self,meter):
        """The caller owns the transaction and rolls it back if this raises Exhausted."""
        rev,old,paths,schemas = self.db.execute("""SELECT revision,
            json_extract(model,'$.version'),json_type(model,'$.divergences'),
            json_type(model,'$.schemas') FROM m8_state WHERE ctx=?""",(self.ctx,)).fetchone()
        if old == 9 and paths and schemas:
            return dict(state="current",cost=0,revision=rev)
        rows = []
        for row in self.db.execute("SELECT id,q,a FROM m8_memory WHERE ctx=? ORDER BY id",
                                   (self.ctx,)):
            meter.take(1+len(row[1].split())+len(row[2].split()))
            rows.append(row)
        patterns = frames(rows,meter)
        relations = sorted({r for _,r in patterns})
        graph = extract(rows,relations,meter)
        partial = []
        rules = compose(graph,meter,partial)
        # A rule is itself an operation. Record higher-order expansion opportunities.
        meta = []
        for i,(goal,left,right,outer_rows) in enumerate(rules):
            for j,(inner,_,_,inner_rows) in enumerate(rules):
                meter.take()
                if i==j or inner not in (left,right):
                    continue
                meter.take(len(outer_rows)+len(inner_rows))
                known = {(w[0],w[2]):w[5] for w in inner_rows}
                for side,required in enumerate((left,right)):
                    if inner!=required:
                        continue
                    bridges = {(w[side],w[side+1]) for w in outer_rows} & known.keys()
                    if min(len({p[k] for p in bridges}) for k in (0,1))>=2:
                        meta.append([i,j,side,[known[p] for p in sorted(bridges)]])
        model = dict(patterns=patterns,rules=rules,meta=meta,edges=graph)
        model.update(tr.crystallize(graph,rules,meta,meter))
        try:
            model["divergences"] = tr.divergences(graph,meter)
        except Exhausted:
            pass  # They only guide attention, so a later sleep can add them.
        try:
            model["schemas"],model["transfers"] = ab.induce(rules,partial,model["plans"],meter)
        except Exhausted:
            pass  # The basic model works without them.
        self._cache = None
        self.db.execute("UPDATE m8_state SET model=? WHERE ctx=?",
                        (json.dumps(model,ensure_ascii=False),self.ctx))
        return dict(state="ready",revision=rev,cost=meter.used,frames=len(patterns),
                    rules=len(rules),meta=len(meta),plans=len(model["plans"]),
                    projections=len(model["projections"]), paths_ready="divergences" in model,
                    schemas=len(model.get("schemas",())),
                    transfers=len(model.get("transfers",())),schemas_ready="schemas" in model)

    def inspect(self):
        row = self.db.execute("SELECT model FROM m8_state WHERE ctx=?",(self.ctx,)).fetchone()
        return json.loads(row[0]) if row[0] else {}

    def _load(self,meter):
        rev,size = self.db.execute("SELECT revision,length(CAST(model AS BLOB)) FROM m8_state WHERE ctx=?",
                                    (self.ctx,)).fetchone()
        if not size:
            return {}
        meter.take((size+255)//256)
        if not self._cache or self._cache[0]!=rev:
            self._cache = rev,self.inspect()
        return self._cache[1]

    def threshold(self, situation=""):
        return tr.baseline(self.db,self.ctx,situation.strip().casefold())

    def resolve(self, trial: int, actual: str, rho: float = 1.0):
        return tr.resolve(self.db,self.ctx,trial,norm(actual),rho)

    def initiative(self, budget: int = 512) -> Answer:
        """Propose, unprompted, the question that best tests a transferred operation.

        Read-only: neither the question nor its predictions are stored. Only an answer
        taught by the user, followed by sleep, can confirm or refute the operation.
        """
        if not 1<=budget<=100000:
            raise ValueError("Límites de consulta inválidos")
        meter = Meter(budget)
        try:
            with self.db:
                self.db.execute("BEGIN")
                model = self._load(meter)
                if not model.get("transfers"):
                    return Answer("unknown",cost=meter.used)
                meter.take(len(model["patterns"]))
                prompts = {}
                for form,role in model["patterns"]:
                    prompts.setdefault(role,form)
                question = ab.probe(model,prompts,meter)
                return Answer("question" if question else "unknown",cost=meter.used,question=question,
                              question_context=self.ctx if question else None)
        except Exhausted:
            return Answer("budget",cost=meter.used)

    def ask(self, question: str, *, context=(), budget: int = 512, depth: int = 4,
            analogy: bool = True, meta: bool = True, inquiry: bool = True,
            situation: str = "", acceptance: float | None = None, jumps: bool = True,
            strict: bool = False, indexed: bool = True, record: bool = False) -> Answer:
        """Read a consistent snapshot. Only observations enter the temporary graph."""
        if not 1<=depth<=tr.DEPTH or not 1<=budget<=100000:
            raise ValueError("Límites de consulta inválidos")
        situation = situation.strip().casefold()
        if acceptance is not None and not 0<=acceptance<=1:
            raise ValueError("Umbral fuera de rango")
        meter = Meter(budget)
        decisions = []
        q = norm(question)
        try:
            with self.db:
                self.db.execute("BEGIN IMMEDIATE" if record else "BEGIN")
                def threshold(kind,origin,destination):
                    meter.take()
                    key = json.dumps([situation,goal,kind,origin,destination],ensure_ascii=False)
                    return (acceptance if acceptance is not None else tr.local_threshold(self.db,self.ctx,key)),key
                literal = {}
                for ref,a in self.db.execute("SELECT id,a FROM m8_memory WHERE ctx=? AND q=?",
                                             (self.ctx,q)):
                    meter.take()
                    literal.setdefault(a,ref)
                model = self._load(meter)
                if not model:
                    if len(literal)==1:
                        return Answer("memory",next(iter(literal)),tuple(literal.values()),cost=meter.used)
                    return Answer("conflict" if literal else "unknown",cost=meter.used)
                prompts = {}
                matches = set()
                for form,role in model["patterns"]:
                    meter.take()
                    prompts.setdefault(role,form)
                    slots = bind(form,tuple(q.split()))
                    if slots:
                        matches.add((slots[X],role))
                if not matches and len(literal)==1:
                    return Answer("memory",next(iter(literal)),tuple(literal.values()),cost=meter.used)
                if not matches or len(literal)>1:
                    return Answer("conflict" if matches or len(literal)>1 else "unknown",cost=meter.used)
                local = []
                for i,line in enumerate(context):
                    meter.take()
                    if "?" in line or "¿" in line:
                        raise ValueError("El contexto solo admite observaciones")
                    local.append((f"context:{i}","",norm(line)))
                overlay = extract(local,prompts,meter)
                gaps = set()
                meter.take(len(model["meta"]))
                joins = {tuple(item[:3]) for item in model["meta"]}
                conflicts = set()
                opened = None
                plans = {(i,j,side):n for i,j,side,n in model.get("plans",())}
                meter.take(len(plans))
                borrowed = defaultdict(list)  # Transferred operations, if ordinary search fails.
                missing = {}
                divergent = {}

                def search(node,role,remaining,seen,parent=None):
                    meter.take()
                    if (node,role) in seen:
                        return {}
                    direct = model["edges"].get(node,{}).get(role,{})
                    extra = overlay.get(node,{}).get(role,{})
                    meter.take(len(direct)+len(extra))
                    edges = {**direct,**extra}
                    if len(edges)>1:
                        conflicts.add((node,role))
                        return {}
                    if edges:
                        return {b:("fact",node,role,b,ref) for b,ref in edges.items()}
                    alternatives = {}
                    if jumps and analogy and not strict and remaining:
                        if parent and parent[1]==1:
                            alternatives = tr.bridge(node,role,model,overlay,meter,decisions,threshold,opened)
                        for other,proof in model.get("projections",{}).get(role,()):
                            meter.take()
                            known = model["edges"].get(node,{}).get(other,{})
                            current = overlay.get(node,{}).get(other,{})
                            meter.take(len(known)+len(current))
                            values = {**known,**current}
                            if len(values)!=1:
                                continue
                            if tr.accept(decisions,"projection",role,other,len(proof),threshold,node,opened):
                                b,ref = next(iter(values.items()))
                                alternatives[b] = ("project",node,other,b,ref,len(decisions)-1)
                        if len(alternatives)>1:
                            conflicts.add((node,role))
                    if inquiry and (parent is not None or role not in model.get("index",{})):
                        gaps.add(prompts[role].format(node))
                    if not analogy or not remaining:
                        return {}
                    result = alternatives
                    branch = seen | {(node,role)}

                    def combine(kind,index,ref,left,right,jump_id):
                        mids = search(node,left,remaining-1,branch,(index,0))
                        if kind=="schema" and not mids:
                            missing.setdefault((node,left),(0.,ref))
                        for mid,p1 in mids.items():
                            if mid==node:
                                continue
                            ends = search(mid,right,remaining-1,branch,(index,1))
                            if kind=="schema" and not ends:
                                missing[mid,right] = .5,ref  # One of its two steps is known.
                            for end,p2 in ends.items():
                                if end in (node,mid):
                                    continue
                                result[end] = (kind,ref,p1,p2,jump_id)

                    indices = (model["index"].get(role,()) if indexed and "index" in model
                               else range(len(model["rules"])))
                    for index in indices:
                        target,left,right,witnesses = model["rules"][index]
                        meter.take()
                        if target!=role:
                            continue
                        jump_id = None
                        if parent is not None and meta:
                            key = (parent[0],index,parent[1])
                            if key not in joins:
                                if strict or not jumps or key not in plans:
                                    continue
                                if not tr.accept(decisions,"join",model["rules"][parent[0]][0],
                                                 target,plans[key],threshold,node,opened):
                                    continue
                                jump_id = len(decisions)-1
                        combine("compose",index,index,left,right,jump_id)
                    for k in borrowed.get(role,()):
                        meter.take()
                        index = len(model["rules"])+k
                        # Nested use needs a schema that nests it in the same place.
                        if parent is not None and (parent[0],index,parent[1]) not in joins:
                            continue
                        item = model["transfers"][k]
                        _,left,right = item["rule"]
                        if tr.accept(decisions,"schema",role,[left,right],item["support"],
                                     threshold,node,opened):
                            combine("schema",index,k,left,right,len(decisions)-1)
                    if len(result)>1:
                        conflicts.add((node,role))
                        used = set().union(*map(ab.borrowed,result.values()))
                        if used:
                            divergent.setdefault((node,role),(tuple(result),used))
                    return result

                def conclude():
                    nonlocal goal
                    found = {}
                    for start,goal in sorted(matches):
                        for end,proof in search(start,goal,depth,frozenset()).items():
                            sentence = goal.format(start,end)
                            if sentence not in found or proof[0]=="fact":
                                found[sentence] = proof
                    return found

                def inquire(answer):
                    """Attach the question that would settle a transferred operation."""
                    if not inquiry or not borrowed:
                        return answer
                    try:
                        found = None
                        if answer.state=="conflict":
                            # Contradictory observations are not a choice between analogies.
                            if divergent and conflicts<=divergent.keys():
                                inner = [key for key in divergent if key not in matches]
                                if inner:
                                    ends,used = divergent[inner[0]]
                                    found = ab.compose_question(model,prompts,inner[0],"divergence",
                                                                ends,used,meter)
                                else:  # Repeating the user's question would not help.
                                    found = ab.probe(model,prompts,meter,{role for _,role in divergent})
                        else:
                            key = ab.choose({key:score for key,(score,_) in missing.items()
                                             if key not in matches},meter)
                            if key:
                                found = ab.compose_question(model,prompts,key,"gap",(),
                                                            {missing[key][1]},meter)
                        return replace(answer,question=found,cost=meter.used,
                                       question_context=self.ctx if found else None)
                    except Exhausted:
                        return replace(answer,cost=meter.used)

                def store(answer,keys):
                    trace = json.dumps(dict(asdict(answer),credit=list(keys)),ensure_ascii=False)
                    trial = self.db.execute("""INSERT INTO m9_trial(ctx,scene,question,prediction,trace)
                            VALUES(?,?,?,?,?)""",(self.ctx,situation,q,answer.text,trace)).lastrowid
                    return replace(answer,trial=trial)

                goal = ""
                conclusions = conclude()
                if (not conclusions and not conflicts and jumps and analogy and not strict
                        and model.get("transfers")):
                    plain = Answer("unknown",gaps=tuple(sorted(gaps)),decisions=tuple(decisions))
                    try:
                        for k,item in enumerate(model["transfers"]):
                            meter.take(1+len(item["joins"]))
                            borrowed[item["rule"][0]].append(k)
                            joins.update(map(tuple,item["joins"]))
                        decisions.clear()
                        conclusions = conclude()
                    except Exhausted:
                        return replace(plain,cost=meter.used)
                if conflicts or len(conclusions)>1:
                    return inquire(Answer("conflict",cost=meter.used,decisions=tuple(decisions)))
                if not conclusions:
                    answer = inquire(Answer("unknown",gaps=tuple(sorted(gaps)),cost=meter.used,
                                            decisions=tuple(decisions)))
                    if not record or acceptance is not None:
                        return answer
                    inhibited = [d for d in decisions if tr.NEUTRAL <= d.score < d.threshold]
                    if not inhibited:
                        return answer
                    self.db.execute("SAVEPOINT probe")
                    try:
                        # A blocked step can conceal contradictory premises from the first search.
                        for node in {d.node for d in inhibited}:
                            for role,values in overlay.get(node,{}).items():
                                saved = model["edges"].get(node,{}).get(role,{})
                                meter.take(1+len(values)+len(saved))
                                if len(values.keys() | saved.keys())>1:
                                    return replace(answer,state="conflict",cost=meter.used)
                        field = tr.activation({start for start,_ in matches},overlay,model["edges"],meter)
                        familiar = {}
                        if len({d.policy for d in inhibited})>1:
                            familiar = tr.familiarity(inhibited,model,overlay,meter,depth)

                        def traced():
                            return tuple(replace(d,familiarity=familiar.get((d.policy,d.node),0.))
                                         for d in decisions)

                        focus = tr.reconsider(self.db,self.ctx,inhibited,field,meter,familiar)
                        answer = replace(answer,decisions=traced())
                        if focus:
                            opened = focus[0].key
                            decisions.clear()
                            conclusions = conclude()
                            if conflicts or len(conclusions)>1:
                                answer = Answer("conflict",decisions=traced())
                            elif conclusions:
                                sentence,proof = next(iter(conclusions.items()))
                                if tr.credit(proof,decisions)=={opened} and (not literal or sentence in literal):
                                    source = ab.explain(model,ab.borrowed(proof),meter)
                                    answer = store(Answer("hypothesis",sentence,proof,cost=meter.used,
                                        decisions=traced(),attention=focus,provenance=source),{opened})
                            tr.spend(self.db,self.ctx,opened,answer.trial)
                        return replace(answer,cost=meter.used,attention=focus)
                    except Exhausted:
                        self.db.execute("ROLLBACK TO probe")
                        return replace(answer,cost=meter.used)
                    finally:
                        self.db.execute("RELEASE probe")
                sentence,proof = next(iter(conclusions.items()))
                if literal and sentence not in literal:
                    return Answer("conflict",cost=meter.used)
                state = "observed" if proof[0]=="fact" else "hypothesis"
                source = ab.explain(model,ab.borrowed(proof),meter)
                answer = Answer(state,sentence,proof,cost=meter.used,decisions=tuple(decisions),
                                provenance=source)
                keys = tr.credit(proof,decisions) if record else set()
                if len(keys)==1:
                    answer = store(answer,keys)
                return answer
        except Exhausted:
            return Answer("budget",cost=meter.used)
