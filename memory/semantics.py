"""Context-local episode log, construction learning and contrastive questions."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import re
import sqlite3

from .reasoner import label
from .language import STOP, WORD, SENTENCE


def context_path(path: str | Path, context: str) -> str:
    """Keep the default 0.4 file untouched. Never use user text as a path."""
    name = label(context)
    if not name or str(path) == ":memory:":
        return str(path)
    token = name.encode().hex()
    if len(token) > 120:
        raise ValueError("Contexto demasiado largo")
    return f"{path}.ctx-{token}.sqlite"


@dataclass(frozen=True)
class Contrast:
    candidates: tuple[str, ...]
    question: str | None
    partitions: tuple[tuple[str, tuple[str, ...]], ...] = ()


class Semantics:
    def __init__(self, db: sqlite3.Connection):
        from .world import World
        self.world = World(db)
        self.db = db
        db.executescript("""
            CREATE TABLE IF NOT EXISTS episode(
                id INTEGER PRIMARY KEY AUTOINCREMENT, source TEXT, observed TEXT,
                text TEXT, active INTEGER DEFAULT 1, repeats INTEGER DEFAULT 1);
            CREATE INDEX IF NOT EXISTS episode_source ON episode(source,active);
            CREATE TABLE IF NOT EXISTS alignment(
                form TEXT, role TEXT, rev INTEGER, a TEXT, b TEXT, source TEXT,
                PRIMARY KEY(form,role,rev,a,b,source));
            CREATE INDEX IF NOT EXISTS align_end ON alignment(form,role,rev,b);
            CREATE INDEX IF NOT EXISTS align_source ON alignment(source);
            CREATE TABLE IF NOT EXISTS phrase(
                form TEXT, first TEXT, last TEXT, sign INTEGER, source TEXT,
                PRIMARY KEY(form,first,last,sign,source));
            CREATE INDEX IF NOT EXISTS phrase_source ON phrase(source);
            CREATE INDEX IF NOT EXISTS phrase_first ON phrase(first,form);
            CREATE INDEX IF NOT EXISTS phrase_last ON phrase(last,form);
            CREATE TABLE IF NOT EXISTS grammar(
                form TEXT PRIMARY KEY, role TEXT, rev INTEGER, support INTEGER);
            CREATE INDEX IF NOT EXISTS grammar_role ON grammar(role);
            CREATE TABLE IF NOT EXISTS pending(form TEXT PRIMARY KEY);
            CREATE VIEW IF NOT EXISTS semantic_fact AS
                SELECT a,r,b,sign,source FROM nl_fact
                UNION ALL
                SELECT first,role,last,sign,source FROM phrase JOIN grammar USING(form) WHERE rev=0
                UNION ALL
                SELECT last,role,first,sign,source FROM phrase JOIN grammar USING(form) WHERE rev=1;
        """)

    def _dirty(self, form: str) -> None:
        self.db.execute("DELETE FROM grammar WHERE form=?", (form,))
        self.db.execute("INSERT OR IGNORE INTO pending VALUES(?)", (form,))

    def observe(self, objects) -> None:
        for obj in objects:
            source = obj.metadata["source"]
            changed = self.db.execute("""UPDATE episode SET repeats=repeats+1
                WHERE id=(SELECT max(id) FROM episode) AND active=1 AND source=? AND text=?""",
                (source,obj.raw_text)).rowcount
            if not changed:
                self.db.execute("""INSERT INTO episode(source,observed,text)
                    VALUES(?,strftime('%Y-%m-%dT%H:%M:%fZ','now'),?)""", (source,obj.raw_text))
                if not obj.metadata.get("continued_start") and not obj.metadata.get("continued_end"):
                    episode = self.db.execute("SELECT last_insert_rowid()").fetchone()[0]
                    self.world.index(episode,obj.raw_text)
            clauses = re.split(r"[.;]+",obj.raw_text)
            if obj.metadata.get("continued_start"):
                clauses = clauses[1:]
            if obj.metadata.get("continued_end"):
                clauses = clauses[:-1]
            anchor = None
            for clause in clauses:
                text = label(clause)
                active = SENTENCE.fullmatch(text)
                if active:
                    a,neg,r,b = active.groups()
                    anchor = (a,r,b) if not neg and a != b and not {a,r,b} & STOP and r != "tiene" else None
                    continue
                from .world import parse
                direct = parse(text)
                if len(direct)==1 and direct[0].who!="yo" and direct[0].positive and not direct[0].correction:
                    claim = direct[0]
                    anchor = (claim.who,claim.role,claim.value)
                    continue
                tokens = text.split()
                if not 4 <= len(tokens) <= 10 or not all(re.fullmatch(WORD,t) for t in tokens):
                    anchor = None
                    continue
                first,*middle,last = tokens
                if first in STOP or last in STOP or first == last or set(middle) & {
                    "si","que","quizá","puede","nunca","jamás","podría","ni","nadie","sin","no"
                }:
                    anchor = None
                    continue
                form = " ".join(middle)
                self.db.execute("INSERT OR IGNORE INTO phrase VALUES(?,?,?,?,?)",
                                (form,first,last,1,source))
                if anchor and {first,last} == {anchor[0],anchor[2]}:
                    a,r,b = anchor
                    if self.db.execute("INSERT OR IGNORE INTO alignment VALUES(?,?,?,?,?,?)",
                                       (form,r,int(first==b),a,b,source)).rowcount:
                        existing = self.db.execute(
                            "SELECT role,rev FROM grammar WHERE form=?", (form,)).fetchone()
                        if not existing or tuple(existing) != (r,int(first==b)):
                            self._dirty(form)
                anchor = None

    def retract(self, source: str) -> None:
        for row in self.db.execute("SELECT DISTINCT form FROM alignment WHERE source=?", (source,)).fetchall():
            self._dirty(row[0])
        self.db.execute("DELETE FROM alignment WHERE source=?", (source,))
        self.db.execute("DELETE FROM phrase WHERE source=?", (source,))
        self.db.execute("UPDATE episode SET active=0 WHERE source=? AND active=1", (source,))

    def rest(self, budget: int = 8) -> int:
        """One unit per form. Indexed extrema certify diversity and a unique orientation."""
        if not 1 <= budget <= 256:
            raise ValueError("Presupuesto de reposo fuera de 1..256")
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            forms = self.db.execute("SELECT form FROM pending ORDER BY rowid LIMIT ?", (budget,)).fetchall()
            for (form,) in forms:
                low = self.db.execute("""
                    SELECT role,rev,a FROM alignment WHERE form=?
                    ORDER BY role,rev,a LIMIT 1""",(form,)).fetchone()
                high = self.db.execute("""
                    SELECT role,rev,a FROM alignment WHERE form=?
                    ORDER BY role DESC,rev DESC,a DESC LIMIT 1""",(form,)).fetchone()
                if low and low[:2]==high[:2] and low[2]!=high[2]:
                    args = (form,low[0],low[1])
                    first = self.db.execute("""
                        SELECT min(b) FROM alignment WHERE form=? AND role=? AND rev=?""",args).fetchone()
                    last = self.db.execute("""
                        SELECT max(b) FROM alignment WHERE form=? AND role=? AND rev=?""",args).fetchone()
                    if first[0] != last[0]:
                        # Lower bound, independent of repeated sources.
                        self.db.execute("INSERT INTO grammar VALUES(?,?,?,2)",args)
                self.db.execute("DELETE FROM pending WHERE form=?", (form,))
            return len(forms)

    def episodes(self, limit: int = 10) -> list[dict]:
        if not 1 <= limit <= 256:
            raise ValueError("Límite fuera de 1..256")
        rows = self.db.execute("SELECT * FROM episode ORDER BY id DESC LIMIT ?", (limit,))
        return list(reversed([dict(row) for row in rows]))

    def say(self, subject: str, role: str, *, alternate: bool = True) -> str | None:
        """Render only a unique grounded proposition, retaining its polarity."""
        a,r = label(subject), label(role)
        rows = self.db.execute("SELECT b,sign FROM semantic_fact WHERE a=? AND r=? LIMIT 65",
                               (a,r)).fetchall()
        values = {tuple(row) for row in rows}
        if len(values)!=1 or len(rows)>64:
            return None
        b,positive = values.pop()
        if alternate and positive and " " not in a+b:
            rule = self.db.execute(
                "SELECT form,rev FROM grammar WHERE role=? ORDER BY support DESC,form LIMIT 1",(r,)).fetchone()
            if rule:
                form,rev = rule
                return f"{b if rev else a} {form} {a if rev else b}."
        return f"{a} {'' if positive else 'no '}{r} {b}."

    def distinguish(self, subject: str, names: list[str], budget: int = 64) -> Contrast:
        """Find possible operational aliases, never merge them on similarity alone."""
        subject = label(subject)
        names = sorted(set(map(label,names))-{subject})
        if not 1 <= len(names) <= 32 or not 1 <= budget <= 4096:
            raise ValueError("Candidatos o presupuesto inválidos")
        profiles = {}
        for name in [subject,*names]:
            rows = self.db.execute("SELECT r,b,sign FROM semantic_fact WHERE a=? LIMIT ?",
                                   (name,budget+1)).fetchall()
            budget -= 1+len(rows)
            if budget < 0:
                raise ValueError("Presupuesto agotado")
            traits = {}
            for r,b,sign in rows:
                traits.setdefault(r,set()).add((b,sign))
            profiles[name] = traits
        known = profiles[subject]
        candidates = []
        for name in names:
            traits = profiles[name]
            shared = known.keys() & traits.keys()
            if len(shared)>=2 and all(len(known[r])==1 and traits[r]==known[r] for r in shared):
                candidates.append(name)
        if len(candidates)<2:
            return Contrast(tuple(candidates),None)
        common = set.intersection(*(set(profiles[n]) for n in candidates))-known.keys()
        ranks = []
        for r in common:
            groups = {}
            for n in candidates:
                if len(profiles[n][r])!=1:
                    break
                b,sign = next(iter(profiles[n][r]))
                if not sign:
                    break
                groups.setdefault(b,[]).append(n)
            else:
                if len(groups)>1:
                    ranks.append((sum(len(g)**2 for g in groups.values()),r,groups))
        if not ranks:
            return Contrast(tuple(candidates),None)
        _,role,groups = min(ranks)
        return Contrast(tuple(candidates),f"¿Qué {role} {subject}?",
                        tuple((b,tuple(g)) for b,g in sorted(groups.items())))
