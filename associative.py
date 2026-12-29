"""Vocabulary-free episodic induction. No legacy parser or domain rules."""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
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


def compose(graph,meter):
    """Induce partial operation equalities from triangles. A counterexample vetoes."""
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
        if key not in rejected and min(len({w[i] for w in rows}) for i in range(3))>=2:
            rules.append([*key,rows])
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
        self._cache = None

    def __enter__(self):
        return self

    def __exit__(self,*args):
        self.close()

    def close(self):
        self.db.close()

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

    def sleep(self, budget: int = 50000) -> dict:
        if not 1<=budget<=1000000:
            raise ValueError("Presupuesto fuera del intervalo permitido")
        meter = Meter(budget)
        try:
            with self.db:
                self.db.execute("BEGIN IMMEDIATE")
                rev,old = self.db.execute("SELECT revision,model FROM m8_state WHERE ctx=?",
                                          (self.ctx,)).fetchone()
                if old is not None:
                    return dict(state="current",cost=0,revision=rev)
                rows = []
                for row in self.db.execute("SELECT id,q,a FROM m8_memory WHERE ctx=? ORDER BY id",
                                           (self.ctx,)):
                    meter.take(1+len(row[1].split())+len(row[2].split()))
                    rows.append(row)
                patterns = frames(rows,meter)
                relations = sorted({r for _,r in patterns})
                graph = extract(rows,relations,meter)
                rules = compose(graph,meter)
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
                self.db.execute("UPDATE m8_state SET model=? WHERE ctx=?",
                                (json.dumps(model,ensure_ascii=False),self.ctx))
                return dict(state="ready",revision=rev,cost=meter.used,frames=len(patterns),
                            rules=len(rules),meta=len(meta))
        except Exhausted:
            return dict(state="budget",cost=meter.used)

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

    def ask(self, question: str, *, context=(), budget: int = 512, depth: int = 4,
            analogy: bool = True, meta: bool = True, inquiry: bool = True) -> Answer:
        """Read a consistent snapshot. Only observations enter the temporary graph."""
        if not 1<=depth<=8 or not 1<=budget<=100000:
            raise ValueError("Límites de consulta inválidos")
        meter = Meter(budget)
        q = norm(question)
        try:
            with self.db:
                self.db.execute("BEGIN")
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
                    if inquiry and (parent is not None or not any(rule[0]==role for rule in model["rules"])):
                        gaps.add(prompts[role].format(node))
                    if not analogy or not remaining:
                        return {}
                    result = {}
                    branch = seen | {(node,role)}
                    for index,(target,left,right,witnesses) in enumerate(model["rules"]):
                        meter.take()
                        if target!=role:
                            continue
                        if parent is not None and meta and (parent[0],index,parent[1]) not in joins:
                            continue
                        mids = search(node,left,remaining-1,branch,(index,0))
                        for mid,p1 in mids.items():
                            if mid==node:
                                continue
                            for end,p2 in search(mid,right,remaining-1,branch,(index,1)).items():
                                if end in (node,mid):
                                    continue
                                result[end] = ("compose",index,p1,p2)
                    if len(result)>1:
                        conflicts.add((node,role))
                    return result

                conclusions = {}
                for start,goal in sorted(matches):
                    for end,proof in search(start,goal,depth,frozenset()).items():
                        sentence = goal.format(start,end)
                        if sentence not in conclusions or proof[0]=="fact":
                            conclusions[sentence] = proof
                if conflicts or len(conclusions)>1:
                    return Answer("conflict",cost=meter.used)
                if not conclusions:
                    return Answer("unknown",gaps=tuple(sorted(gaps)),cost=meter.used)
                sentence,proof = next(iter(conclusions.items()))
                if literal and sentence not in literal:
                    return Answer("conflict",cost=meter.used)
                state = "observed" if proof[0]=="fact" else "hypothesis"
                return Answer(state,sentence,proof,cost=meter.used)
        except Exhausted:
            return Answer("budget",cost=meter.used)
