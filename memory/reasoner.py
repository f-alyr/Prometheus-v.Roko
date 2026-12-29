"""Evidence-backed classification. Only positive is-a edges compose."""
from __future__ import annotations

from collections import deque, OrderedDict
from dataclasses import asdict, dataclass, replace
import json
import re
import sqlite3
from unicodedata import normalize

from micro_cognitive_engine.core.models import CognitiveObject


def label(text: str) -> str:
    return " ".join(normalize("NFC", text).casefold().split())


TERM = r"[\w-]+(?: [\w-]+){0,5}"
FACT = re.compile(rf"({TERM}?) (no )?es (?:un|una) ({TERM})")
QUERY = re.compile(rf"¿?({TERM}) es (?:un|una) ({TERM})\?")


@dataclass(frozen=True)
class Step:
    subject: str
    category: str
    weight: float
    evidence: tuple[tuple[str, str, int], ...]


@dataclass(frozen=True)
class Prediction:
    status: str
    revision: int
    paths: tuple[tuple[Step, ...], ...]
    inspected: int
    cached: bool = False
    trial_id: int | None = None
    risk: float | None = None
    samples: int = 0
    withheld: bool = False

    @property
    def decision(self) -> str:
        return "abstención por riesgo" if self.withheld else self.status

    def render(self) -> str:
        lines = [self.decision] + ([f"Ensayo {self.trial_id}"] if self.trial_id else [])
        if self.risk is not None and self.samples:
            lines.append(f"Riesgo histórico={self.risk:.2f} (n={self.samples})")
        for path in self.paths:
            for step in path:
                lines.append(f"{step.subject} -> {step.category} (W={step.weight:.3f})")
                for source, quote, chunk in step.evidence:
                    lines.append(f"  [{source}, chunk {chunk}] {quote}")
        return "\n".join(lines)


class Reasoner:
    def __init__(self, connection: sqlite3.Connection):
        from .skills import Skills
        self.db = connection
        self.skills = Skills(connection)
        from .language import Language
        self.language = Language(connection)
        self.cache: OrderedDict[tuple, Prediction] = OrderedDict()
        self.db.executescript("""
            CREATE TABLE IF NOT EXISTS mc_state (
                id INTEGER PRIMARY KEY, revision INTEGER NOT NULL
            );
            INSERT OR IGNORE INTO mc_state VALUES (1,0);
            CREATE TABLE IF NOT EXISTS mc_fact (
                a TEXT, b TEXT, source TEXT, quote TEXT, chunk INTEGER, positive INTEGER,
                PRIMARY KEY(a,b,source,quote)
            );
            CREATE INDEX IF NOT EXISTS mc_source ON mc_fact(source);
            CREATE TABLE IF NOT EXISTS mc_feedback (
                a TEXT, b TEXT, pos REAL, neg REAL, PRIMARY KEY(a,b)
            );
            CREATE TABLE IF NOT EXISTS mc_history (
                seq INTEGER PRIMARY KEY, hops INTEGER, error INTEGER
            );
            CREATE INDEX IF NOT EXISTS mc_hops ON mc_history(hops,seq);
            CREATE TABLE IF NOT EXISTS mc_trial (
                id INTEGER PRIMARY KEY, a TEXT, b TEXT, trace TEXT, outcome INTEGER, error REAL
            );
        """)

    def _changed(self) -> None:
        self.db.execute("UPDATE mc_state SET revision=revision+1 WHERE id=1")
        self.cache.clear()

    def index(self, objects: list[CognitiveObject]) -> None:
        """Participates in the same transaction as the original objects."""
        self.skills.index(objects)
        self.language.index(objects)
        before = self.db.total_changes
        for obj in objects:
            for sentence in re.split(r"[.\n;]+", obj.raw_text):
                quote = label(sentence)
                match = FACT.fullmatch(quote)
                if match:
                    a, negative, b = match.groups()
                    if a.startswith(("si ", "no ", "quizá ", "tal vez ")) or " es " in quote.split(" es ",1)[1]:
                        continue
                    self.db.execute("INSERT OR IGNORE INTO mc_fact VALUES(?,?,?,?,?,?)",
                                    (a, b, obj.metadata["source"], quote,
                                     obj.metadata["chunk_index"], int(not negative)))
        if self.db.total_changes != before:
            self._changed()

    def retract(self, source: str) -> int:
        """Withdraw from classification and role graphs. Preserve raw archive and trials."""
        with self.db:
            count = self.db.execute("DELETE FROM mc_fact WHERE source=?", (source,)).rowcount
            if count:
                self._changed()
            self.language.semantics.retract(source)
            removed = self.db.execute("DELETE FROM nl_fact WHERE source=?", (source,)).rowcount
            return count + self.skills.retract(source) + removed

    def predict(self, a: str, b: str, *, depth: int = 3, budget: int = 64,
                focus: str = "", record: bool = False, cold: bool = False,
                regulate: bool = False) -> Prediction:
        a, b, focus = map(label, (a, b, focus))
        if not a or not b or min(depth, budget) < 1:
            raise ValueError("Se requieren dos términos y límites positivos")
        with self.db:
            self.db.execute("BEGIN IMMEDIATE" if record else "BEGIN")
            rev = self.db.execute("SELECT revision FROM mc_state").fetchone()[0]
            key = (rev, a, b, depth, budget, focus)
            if not cold and key in self.cache:
                result = replace(self.cache[key], cached=True, inspected=0)
            else:
                result = self._walk(a, b, depth, budget, focus, rev)
                if not cold:
                    self.cache[key] = result
                    if len(self.cache) > 128:
                        self.cache.popitem(last=False)
            # Keep the raw prediction for scoring even when the policy abstains.
            if result.status in ("sí", "no"):
                hops = len(result.paths[0])
                errors = self.db.execute(
                    "SELECT error FROM mc_history WHERE hops=? ORDER BY seq DESC LIMIT 8",
                    (hops,)).fetchall()
                risk = (1 + sum(e[0] for e in errors)) / (2 + len(errors))
                result = replace(result, risk=risk, samples=len(errors),
                                 withheld=regulate and len(errors) >= 4 and risk > .5)
            if record:
                cursor = self.db.execute("INSERT INTO mc_trial(a,b,trace) VALUES(?,?,?)",
                                (a, b, json.dumps(asdict(result), ensure_ascii=False)))
                result = replace(result, trial_id=cursor.lastrowid)
            return result

    def _walk(self, a: str, b: str, depth: int, budget: int, focus: str, rev: int) -> Prediction:
        queue = deque([(a, ())])
        seen = {a}
        inspected = 0
        proofs = {}
        blocked = set()
        while queue:
            node, path = queue.popleft()
            rows = self.db.execute("""
                SELECT f.*, COALESCE(t.pos,0) AS p, COALESCE(t.neg,0) AS n
                FROM mc_fact f LEFT JOIN mc_feedback t ON f.a=t.a AND f.b=t.b
                WHERE f.a=? ORDER BY f.b, f.source, f.quote LIMIT ?
            """, (node, budget - inspected + 1)).fetchall()
            if len(rows) > budget - inspected:
                return Prediction("presupuesto agotado", rev, (), budget)
            inspected += len(rows)
            groups = {}
            for row in rows:
                groups.setdefault(row["b"], []).append(row)
            candidates = []
            for target, facts in groups.items():
                signs = {r["positive"] for r in facts}
                # One observation per normalized quotation, even across mirrors.
                positives = len({r["quote"] for r in facts if r["positive"]})
                negatives = len({r["quote"] for r in facts if not r["positive"]})
                p, n = positives + facts[0]["p"], negatives + facts[0]["n"]
                step = Step(node, target, (1+p)/(2+p+n),
                            tuple((r["source"], r["quote"], r["chunk"]) for r in facts))
                if not path and (0 in signs or p <= n):
                    blocked.add(target)
                if path and (len(signs) > 1 or (target in blocked and target != b)):
                    continue
                if target == b:
                    if 1 in signs and (p > n or len(signs) > 1):
                        proofs.setdefault(True, path + (step,))
                    if 0 in signs and not path and (n > p or len(signs) > 1):
                        proofs.setdefault(False, path + (step,))
                elif signs == {1} and p > n and target not in seen and len(path)+1 < depth:
                    candidates.append(step)
            for step in sorted(candidates, key=lambda s: (s.category != focus, -s.weight, s.category)):
                seen.add(step.category)
                queue.append((step.category, path + (step,)))
        # A corrected composite prediction blocks reuse without blaming its premises.
        feedback = self.db.execute("SELECT pos, neg FROM mc_feedback WHERE a=? AND b=?",
                                   (a,b)).fetchone()
        if len(proofs) == 1 and True in proofs and len(proofs[True]) > 1 and feedback:
            if feedback["neg"] > feedback["pos"]:
                proofs.clear()
        status = ("conflicto" if len(proofs) == 2 else "sí" if True in proofs
                  else "no" if False in proofs else "sin evidencia")
        return Prediction(status, rev, tuple(proofs.values()), inspected)

    def trials(self) -> list[dict]:
        return [dict(row) for row in self.db.execute("SELECT * FROM mc_trial ORDER BY id")]

    def resolve(self, trial: int, outcome: bool | None, *, rho: float = 1, credit: float = 1) -> None:
        """Discount per resolved pair. Never assign path error to intermediate edges."""
        if not 0 <= rho <= 1 or not 0 <= credit <= 1 or type(outcome) not in (bool, type(None)):
            raise ValueError("Resultado o parámetros inválidos")
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            row = self.db.execute("SELECT * FROM mc_trial WHERE id=? AND outcome IS NULL", (trial,)).fetchone()
            if row is None:
                raise ValueError("Ensayo inexistente o ya resuelto")
            status = json.loads(row["trace"])["status"]
            error = int((status == "sí") != outcome) if outcome is not None and status in ("sí","no") else None
            if error is not None:
                hops = len(json.loads(row["trace"])["paths"][0])
                self.db.execute("INSERT INTO mc_history(hops,error) VALUES(?,?)", (hops,error))
                self.db.execute("""
                    DELETE FROM mc_history WHERE hops=? AND seq < (
                        SELECT seq FROM mc_history WHERE hops=? ORDER BY seq DESC LIMIT 1 OFFSET 7
                    )
                """, (hops,hops))
            self.db.execute("UPDATE mc_trial SET outcome=?,error=? WHERE id=?",
                            (-1 if outcome is None else int(outcome), error, trial))
            self.db.execute("""
                INSERT INTO mc_feedback VALUES(?,?,?,?)
                ON CONFLICT(a,b) DO UPDATE SET pos=?*pos+excluded.pos, neg=?*neg+excluded.neg
            """, (row["a"], row["b"], credit if outcome is True else 0,
                  credit if outcome is False else 0, rho, rho))
            self._changed()
