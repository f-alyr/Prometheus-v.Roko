"""Induce shallow Spanish relations and functional compositions from observations."""
from __future__ import annotations

from dataclasses import dataclass, replace
import re
import sqlite3
from .reasoner import label

WORD = r"[a-záéíóúüñ][\w-]*"
DET = r"(?:el|la|los|las|un|una|unos|unas)"
SENTENCE = re.compile(
    rf"(?:{DET} )?({WORD}) (no )?({WORD}) (?:a |al )?(?:{DET} )?({WORD})")
NOUN = rf"{WORD}(?: {WORD}){{0,2}}?"
EXTENDED = re.compile(rf"{DET} ({NOUN}) (no )?({WORD}) (?:a )?{DET} ({NOUN})")
QUESTION = re.compile(rf"¿?(?:qué|a quién) ({WORD}) (?:{DET} )?({NOUN})\?")
STOP = set("si que qué quien quizá quizás puede podría debe suele tal nunca jamás nadie "
           "se le les me te nos lo la los las el un una es son fue fueron era está hay "
           "sin ni no y o pero porque cuando para con de del a al también ya hoy ayer".split())


@dataclass(frozen=True)
class Reading:
    status: str
    answer: str | None = None
    sources: tuple[str, ...] = ()
    route: tuple[str, ...] = ()
    inspected: int = 0
    risk: float | None = None
    trial: int | None = None

    def render(self) -> str:
        detail = " -> ".join(self.route)
        return f"{self.status}: {self.answer or 'sin conclusión'} [{', '.join(self.sources)}] {detail}".strip()


class Language:
    def __init__(self, db: sqlite3.Connection):
        self.db = db
        db.executescript("""
            CREATE TABLE IF NOT EXISTS nl_fact(
                a TEXT, r TEXT, b TEXT, sign INTEGER, source TEXT, epoch INTEGER,
                PRIMARY KEY(a,r,b,sign,source));
            CREATE INDEX IF NOT EXISTS nl_role ON nl_fact(r,a,b);
            CREATE INDEX IF NOT EXISTS nl_source ON nl_fact(source);
            CREATE INDEX IF NOT EXISTS nl_age ON nl_fact(epoch);
            CREATE TABLE IF NOT EXISTS nl_trial(
                id INTEGER PRIMARY KEY, a TEXT, role TEXT, answer TEXT, risk REAL, error INTEGER);
            CREATE INDEX IF NOT EXISTS nl_pending ON nl_trial(a,role) WHERE error IS NULL;
            CREATE INDEX IF NOT EXISTS nl_score ON nl_trial(role,id) WHERE error IS NOT NULL;
            CREATE TABLE IF NOT EXISTS nl_clock(id INTEGER PRIMARY KEY, tick INTEGER);
            INSERT OR IGNORE INTO nl_clock VALUES(1,0);
        """)

        from .semantics import Semantics
        self.semantics = Semantics(db)

    @staticmethod
    def _facts(obj):
        clauses = re.split(r"[.;]+", obj.raw_text)
        if obj.metadata.get("continued_start"):
            clauses = clauses[1:]
        if obj.metadata.get("continued_end"):
            clauses = clauses[:-1]
        for sentence in clauses:
            normalized = label(sentence)
            match = SENTENCE.fullmatch(normalized) or EXTENDED.fullmatch(normalized)
            if not match:
                continue
            a, neg, role, b = match.groups()
            if set((a+" "+role+" "+b).split()) & STOP or role == "tiene":
                continue
            yield a, role, b, int(not neg), obj.metadata["source"]

    def index(self, objects) -> None:
        self.semantics.observe(objects)
        facts = [fact for obj in objects for fact in self._facts(obj)]
        if facts:
            self.db.execute("UPDATE nl_clock SET tick=tick+1")
            self.db.executemany("""
                INSERT INTO nl_fact VALUES(?,?,?,?,?,(SELECT tick FROM nl_clock))
                ON CONFLICT(a,r,b,sign,source) DO UPDATE SET epoch=excluded.epoch
            """, facts)

    def reconcile(self, objects, limit: int = 64) -> int:
        """Score at most one pending forecast per observed pair, after the whole document."""
        if not self.db.execute("SELECT 1 FROM nl_trial WHERE error IS NULL LIMIT 1").fetchone():
            return 0
        pairs = set()
        for obj in objects:
            for a,role,_,_,_ in self._facts(obj):
                pairs.add((a,role))
                if len(pairs) >= limit:
                    break
            if len(pairs) >= limit:
                break
        scored = 0
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            for a,role in sorted(pairs):
                trial = self.db.execute("""
                    SELECT id,answer FROM nl_trial WHERE a=? AND role=? AND error IS NULL
                    ORDER BY id DESC LIMIT 1
                """,(a,role)).fetchone()
                if not trial:
                    continue
                direct = self.read(a,role)
                if direct.status != "observación":
                    continue
                self.db.execute("UPDATE nl_trial SET error=? WHERE id=?",
                                (int(direct.answer != trial[1]),trial[0]))
                scored += 1
        return scored

    def retire(self, age: int, limit: int = 128, *, apply: bool = False) -> list[tuple]:
        """Explicit opt-in. Only uncorroborated, isolated positive observations."""
        if age < 1 or limit < 1:
            raise ValueError("Edad y límite deben ser positivos")
        with self.db:
            self.db.execute("BEGIN IMMEDIATE" if apply else "BEGIN")
            rows = self.db.execute("""
                SELECT rowid,a,r,b,source FROM nl_fact AS f
                WHERE sign=1 AND epoch <= (SELECT tick FROM nl_clock)-?
                AND NOT EXISTS (SELECT 1 FROM nl_fact AS g
                    WHERE g.a=f.a AND g.r=f.r AND g.rowid<>f.rowid)
                AND NOT EXISTS (SELECT 1 FROM nl_fact AS h WHERE h.r=f.r AND h.a<>f.a)
                ORDER BY epoch,rowid LIMIT ?
            """, (age,limit)).fetchall()
            if apply:
                self.db.executemany("DELETE FROM nl_fact WHERE rowid=?", [(r[0],) for r in rows])
            return [tuple(row)[1:] for row in rows]

    def _snapshot(self, budget: int):
        if budget < 1:
            raise ValueError("Presupuesto inválido")
        rows = self.db.execute("SELECT a,r,b,sign,source FROM semantic_fact LIMIT ?", (budget+1,)).fetchall()
        if len(rows) > budget:
            return None
        graph = {}
        for a,r,b,sign,source in rows:
            graph.setdefault((a,r), {}).setdefault(b, {}).setdefault(sign, []).append(source)
        return graph

    @staticmethod
    def _read(graph, a: str, role: str) -> Reading:
        outcomes = graph.get((a,role), {})
        positive = [b for b in outcomes if 1 in outcomes[b]]
        sources = tuple(sorted({s for signs in outcomes.values() for group in signs.values() for s in group}))
        if len(positive) > 1 or any(0 in outcomes[b] for b in positive):
            return Reading("ambigüedad", sources=sources)
        if not positive:
            return Reading("sin evidencia", sources=sources)
        return Reading("observación", positive[0], sources, (a,role,positive[0]))

    def recognizes(self, role: str) -> bool:
        return bool(self.db.execute("SELECT 1 FROM semantic_fact WHERE r=? LIMIT 1",
                                    (label(role),)).fetchone())

    def read(self, a: str, role: str, budget: int = 64) -> Reading:
        a, role = label(a), label(role)
        if budget < 1:
            raise ValueError("Presupuesto inválido")
        rows = self.db.execute("SELECT b,sign,source FROM semantic_fact WHERE a=? AND r=? LIMIT ?",
                               (a,role,budget+1)).fetchall()
        if len(rows)>budget:
            return Reading("presupuesto agotado", inspected=budget)
        graph = {(a,role): {}}
        for b,sign,source in rows:
            graph[a,role].setdefault(b,{}).setdefault(sign,[]).append(source)
        result = self._read(graph,a,role)
        status = result.status
        if result.answer and not self.db.execute(
            "SELECT 1 FROM nl_fact WHERE a=? AND r=? AND b=? AND sign=1 LIMIT 1",
            (a,role,result.answer)).fetchone():
            status = "paráfrasis aprendida"
        return Reading(status,result.answer,result.sources,result.route,len(rows))

    def _local(self, a, role, budget, assume):
        """Read only demonstration subjects and one layer of intermediates."""
        if budget < 1:
            raise ValueError("Presupuesto inválido")
        table = "semantic_fact" if self.db.execute("SELECT 1 FROM grammar LIMIT 1").fetchone() else "nl_fact"
        roots = self.db.execute(f"SELECT a FROM {table} WHERE r=? LIMIT ?",(role,budget+1)).fetchall()
        used = len(roots)
        subjects = {a, *(row[0] for row in roots)}
        graph = {}
        seen = set()
        for level in range(2):
            pending = set()
            keys = sorted(subjects-seen)
            if used+len(keys)>budget:
                return None, budget
            seen.update(keys)
            used += len(keys)
            stride = 1 if len(keys)<=4 else 128
            for start in range(0,len(keys),stride):
                batch = keys[start:start+stride]
                clause = "a=?" if stride==1 else "a IN (" + ",".join("?" for _ in batch) + ")"
                edges = self.db.execute(
                    f"SELECT a,r,b,sign,source FROM {table} WHERE {clause} LIMIT ?",
                    (*batch,budget-used+1)).fetchall()
                used += len(edges)
                if used > budget:
                    return None, budget
                for x,r,b,sign,source in edges:
                    graph.setdefault((x,r),{}).setdefault(b,{}).setdefault(sign,[]).append(source)
                    if sign and r != role:
                        pending.add(b)
            subjects = pending
            if assume:
                subjects.add(label(assume[2]))
        return graph, used

    def infer(self, a: str, role: str, budget: int = 256, *,
              assume: tuple[str,str,str] | None = None) -> Reading:
        """Learn r(x)=g(f(x)) on two distinct starts; reserve the query subject."""
        if not self.db.in_transaction:
            with self.db:
                self.db.execute("BEGIN")
                return self.infer(a, role, budget, assume=assume)
        a, role = label(a), label(role)
        graph, used = self._local(a,role,budget,assume)
        if graph is None:
            return Reading("presupuesto agotado", inspected=budget)
        direct = self._read(graph,a,role)
        if assume is None and (direct.answer or direct.sources):
            return replace(direct, inspected=used)
        outgoing = {}
        for x,r in graph:
            outgoing.setdefault(x,[]).append(r)
        support = {}
        rejected = set()
        # Build candidate functions exclusively from the original observations.
        for (x,r) in graph:
            if r != role or (x == a and not assume):
                continue
            goal = self._read(graph,x,r)
            if not goal.answer and not goal.sources:
                continue
            for first in outgoing[x]:
                if first == role:
                    continue
                used += 1
                if used > budget:
                    return Reading("presupuesto agotado", inspected=budget)
                mid = self._read(graph,x,first)
                if not mid.answer or mid.answer in {x,a,goal.answer}:
                    continue
                for second in outgoing.get(mid.answer,()):
                    if second == role:
                        continue
                    used += 1
                    if used > budget:
                        return Reading("presupuesto agotado", inspected=budget)
                    end = self._read(graph,mid.answer,second)
                    if end.answer and (end.answer != goal.answer and
                                       (goal.answer or end.answer in graph[x,r])):
                        rejected.add((first,second))
                    if x != a and end.answer and end.answer == goal.answer:
                        support.setdefault((first,second),{})[x] = (
                            mid.answer, goal.answer, goal.sources+mid.sources+end.sources)
        if assume:
            if direct.status == "ambigüedad":
                return direct
            node,r,b = map(label,assume)
            graph[node,r] = {b:{1:["supuesto"]}}
        candidates = {}
        for (first,second), demos in sorted(support.items()):
            if (first,second) in rejected:
                continue
            if min(len({v[i] for v in demos.values()}) for i in (0,1)) < 2:
                continue
            used += 2
            if used > budget:
                return Reading("presupuesto agotado", inspected=budget)
            mid = self._read(graph,a,first)
            if not mid.answer or mid.answer == a:
                continue
            end = self._read(graph,mid.answer,second)
            if assume and "supuesto" not in mid.sources+end.sources:
                continue
            if end.answer and 0 in graph.get((a,role),{}).get(end.answer,{}):
                continue
            if not end.answer or end.answer in {a,mid.answer}:
                continue
            sources = set(mid.sources+end.sources)
            for _,_,refs in demos.values():
                sources.update(refs)
            candidates[end.answer] = Reading("simulación" if assume else "hipótesis",
                end.answer,tuple(sorted(sources)),(a,first,mid.answer,second,end.answer),used)
        if len(candidates) != 1:
            return Reading("ambigüedad" if candidates else "sin evidencia", inspected=used)
        return replace(next(iter(candidates.values())), inspected=used)

    def forecast(self, a: str, role: str, budget: int = 256, *, record: bool = False,
                 max_risk: float = 1.0) -> Reading:
        """Assess risk before the composition search. Never score a simulation."""
        role, a = label(role), label(a)
        if not 0 <= max_risk <= 1:
            raise ValueError("Riesgo inválido")
        with self.db:
            self.db.execute("BEGIN IMMEDIATE" if record else "BEGIN")
            errors = self.db.execute(
                "SELECT error FROM nl_trial WHERE role=? AND error IS NOT NULL ORDER BY id DESC LIMIT 8",
                (role,)).fetchall()
            risk = (1+sum(e[0] for e in errors))/(2+len(errors))
            if risk > max_risk:
                return Reading("abstención por riesgo", risk=risk)
            result = self.infer(a,role,budget)
            if result.status != "hipótesis":
                return result
            trial = None
            if record:
                pending = self.db.execute(
                    "SELECT id,answer,risk FROM nl_trial WHERE a=? AND role=? AND error IS NULL",
                    (a,role)).fetchone()
                if pending:
                    if pending[1] != result.answer:
                        return result
                    return replace(result,risk=pending[2],trial=pending[0])
                trial = self.db.execute(
                    "INSERT INTO nl_trial(a,role,answer,risk) VALUES(?,?,?,?)",
                    (a,role,result.answer,risk)).lastrowid
            return replace(result,risk=risk,trial=trial)

    def evaluate(self, trial: int, actual: str) -> bool:
        actual = label(actual)
        if not actual:
            raise ValueError("Falta el resultado")
        with self.db:
            row = self.db.execute("""
                UPDATE nl_trial SET error=(answer<>?) WHERE id=? AND error IS NULL RETURNING error
            """, (actual,trial)).fetchone()
            if row is None:
                raise ValueError("Ensayo inválido")
            return not row[0]

    def hierarchy(self, budget: int = 512, depth: int = 3) -> list[dict]:
        """Recursively factor shared relation-target pairs, keeping exceptions outside."""
        if not 1 <= depth <= 8:
            raise ValueError("Profundidad inválida")
        graph = self._snapshot(budget)
        if graph is None:
            raise ValueError("Presupuesto agotado")
        traits = {}
        for a,r in graph:
            value = self._read(graph,a,r)
            if value.answer:
                traits.setdefault(a,set()).add((r,value.answer))
        output = []
        remaining = budget

        def group(members, known, parent, level):
            nonlocal remaining
            if level > depth:
                return
            sets = {}
            for member in members:
                for feature in traits[member] - known:
                    remaining -= 1
                    if remaining < 0:
                        raise ValueError("Presupuesto agotado")
                    sets.setdefault(feature,set()).add(member)
            clusters = {}
            for feature, extension in sets.items():
                clusters.setdefault(tuple(sorted(extension)),set()).add(feature)
            for ext, extra in sorted(clusters.items(),key=lambda item:(-len(item[0]),item[0])):
                if len(ext)*len(extra) <= len(ext)+len(extra):
                    continue
                if any(set(ext) < set(c["members"]) for c in output if c["parent"] == parent):
                    continue
                index = len(output)
                output.append(dict(id=index,parent=parent,members=ext,features=sorted(extra)))
                group(ext, known | extra, index, level+1)
        group(sorted(traits),set(),None,1)
        return output
