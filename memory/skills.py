"""Small relational learner. Role labels are shared by the participating domains."""
from __future__ import annotations

from collections import defaultdict
from dataclasses import asdict, dataclass, replace
import json
import re
import sqlite3

from micro_cognitive_engine.core.models import CognitiveObject
from .reasoner import label, TERM


@dataclass(frozen=True)
class Concept:
    traits: tuple[str, ...]
    members: tuple[str, ...]
    saved_links: int
    hypotheses: tuple[str, ...] = ()


@dataclass(frozen=True)
class Plan:
    status: str
    answer: str | None
    roles: tuple[str, ...]
    trace: tuple[tuple[str, str, str, str], ...]
    cost: int
    decisions: int
    risk: float | None
    support: int
    trial: int | None = None


class Skills:
    """Induce functional paths from demonstrations, then replay under guards."""

    def __init__(self, db: sqlite3.Connection):
        self.db = db
        db.executescript("""
            CREATE TABLE IF NOT EXISTS skill_edge(
                a TEXT, role TEXT, b TEXT, source TEXT, PRIMARY KEY(a,role,b,source));
            CREATE INDEX IF NOT EXISTS skill_source ON skill_edge(source);
            CREATE INDEX IF NOT EXISTS skill_traits ON skill_edge(role,a,b);
            CREATE TABLE IF NOT EXISTS skill_demo(
                task TEXT, route TEXT, start TEXT, goal TEXT, source TEXT,
                PRIMARY KEY(task,route,start));
            CREATE TABLE IF NOT EXISTS skill_route(
                task TEXT, route TEXT, support INTEGER, PRIMARY KEY(task,route));
            CREATE INDEX IF NOT EXISTS skill_ready ON skill_route(task,route) WHERE support>=2;
            CREATE TRIGGER IF NOT EXISTS skill_add AFTER INSERT ON skill_demo BEGIN
                INSERT INTO skill_route VALUES(NEW.task,NEW.route,1)
                ON CONFLICT(task,route) DO UPDATE SET support=support+1;
            END;
            CREATE TRIGGER IF NOT EXISTS skill_drop AFTER DELETE ON skill_demo BEGIN
                UPDATE skill_route SET support=support-1 WHERE task=OLD.task AND route=OLD.route;
                DELETE FROM skill_route WHERE task=OLD.task AND route=OLD.route AND support=0;
            END;
            CREATE INDEX IF NOT EXISTS skill_demo_source ON skill_demo(source);
            CREATE TABLE IF NOT EXISTS skill_witness(
                task TEXT, route TEXT, start TEXT, source TEXT, PRIMARY KEY(task,route,start,source));
            CREATE INDEX IF NOT EXISTS witness_source ON skill_witness(source);
            CREATE TRIGGER IF NOT EXISTS witness_drop AFTER DELETE ON skill_demo BEGIN
                DELETE FROM skill_witness WHERE task=OLD.task AND route=OLD.route AND start=OLD.start;
            END;
            INSERT OR IGNORE INTO skill_witness SELECT d.task,d.route,d.start,d.source
                FROM skill_demo d WHERE NOT EXISTS (SELECT 1 FROM skill_witness w
                    WHERE w.task=d.task AND w.route=d.route AND w.start=d.start);
            CREATE TABLE IF NOT EXISTS skill_guard(
                a TEXT, role TEXT, task TEXT, route TEXT, start TEXT,
                PRIMARY KEY(a,role,task,route,start));
            CREATE INDEX IF NOT EXISTS skill_dependency ON skill_guard(task,route,start);
            CREATE TABLE IF NOT EXISTS skill_trial(
                id INTEGER PRIMARY KEY, task TEXT, route TEXT, prediction TEXT,
                outcome TEXT, error INTEGER);
            CREATE INDEX IF NOT EXISTS skill_recent
                ON skill_trial(task,route,id) WHERE error IS NOT NULL;
            CREATE TRIGGER IF NOT EXISTS skill_cleanup AFTER DELETE ON skill_demo BEGIN
                DELETE FROM skill_guard WHERE task=OLD.task AND route=OLD.route AND start=OLD.start;
            END;
        """)

    def _invalidate(self, a: str, role: str) -> None:
        self.db.execute("""
            DELETE FROM skill_demo WHERE (task,route,start) IN
            (SELECT task,route,start FROM skill_guard WHERE a=? AND role=?)
        """, (a, role))

    def index(self, objects: list[CognitiveObject]) -> None:
        for obj in objects:
            for line in re.split(r"[.\n;]+", obj.raw_text):
                text = label(line)
                trait = re.fullmatch(rf"({TERM}?) tiene ({TERM})", text)
                parts = [trait[1], "tiene", trait[2]] if trait else [
                    item.strip() for item in text.split("|")]
                if len(parts) != 3 or not all(re.fullmatch(TERM, x) for x in parts):
                    continue
                a, role, b = parts
                inserted = self.db.execute("INSERT OR IGNORE INTO skill_edge VALUES(?,?,?,?)",
                                           (a, role, b, obj.metadata["source"])).rowcount
                if inserted and not self.db.execute(
                    "SELECT 1 FROM skill_edge WHERE a=? AND role=? AND b=? LIMIT 1 OFFSET 1",
                    (a,role,b)).fetchone():
                    self._invalidate(a, role)

    def retract(self, source: str) -> int:
        triples = self.db.execute("SELECT a,role,b FROM skill_edge WHERE source=?",
                                  (source,)).fetchall()
        self.db.execute("DELETE FROM skill_edge WHERE source=?", (source,))
        for a, role, b in triples:
            if not self.db.execute("SELECT 1 FROM skill_edge WHERE a=? AND role=? AND b=? LIMIT 1",
                                   (a,role,b)).fetchone():
                self._invalidate(a, role)
        witnesses = self.db.execute("SELECT task,route,start FROM skill_witness WHERE source=?",
                                    (source,)).fetchall()
        self.db.execute("DELETE FROM skill_witness WHERE source=?", (source,))
        for key in witnesses:
            if not self.db.execute("SELECT 1 FROM skill_witness WHERE task=? AND route=? AND start=?",
                                   tuple(key)).fetchone():
                self.db.execute("DELETE FROM skill_demo WHERE task=? AND route=? AND start=?", tuple(key))
        return len(triples)

    def concepts(self, limit: int = 4096, *, probe: str = "") -> list[Concept]:
        """Factor traits with equal extensions. A partial scan cannot certify equality."""
        if limit < 1:
            raise ValueError("Límite inválido")
        rows = self.db.execute(
            "SELECT a,b FROM skill_edge WHERE role='tiene' LIMIT ?", (limit+1,)).fetchall()
        if len(rows) > limit:
            raise ValueError("Presupuesto de rasgos agotado")
        members = defaultdict(set)
        probe = label(probe)
        known = set()
        for a, b in rows:
            if a == probe:
                known.add(b)
            else:
                members[b].add(a)
        groups = defaultdict(list)
        for trait, extension in members.items():
            groups[tuple(sorted(extension))].append(trait)
        result = []
        for ext, traits in groups.items():
            saved = len(ext)*len(traits) - len(ext) - len(traits)
            if saved > 0 and (not probe or len(known.intersection(traits)) >= 2):
                missing = tuple(sorted(set(traits) - known)) if probe else ()
                result.append(Concept(tuple(sorted(traits)), ext, saved, missing))
        return sorted(result, key=lambda c: (-c.saved_links, c.traits))

    def teach(self, task: str, start: str, goal: str, *, source: str = "demo",
              depth: int = 3, budget: int = 128) -> int:
        """Find all bounded, unambiguous paths that reproduce the observed goal."""
        task, start, goal = map(label, (task, start, goal))
        if not all((task, start, goal)) or not 1 <= depth <= 8 or budget < 1:
            raise ValueError("Demostración inválida")
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            stack = [(start, (start,), ())]
            found = 0
            while stack:
                node, nodes, roles = stack.pop()
                rows = self.db.execute(
                    "SELECT role,b FROM skill_edge WHERE a=? LIMIT ?", (node, budget+1)).fetchall()
                budget -= len(rows) + 1
                if budget < 0:
                    raise ValueError("Presupuesto de demostración agotado")
                edges = defaultdict(set)
                for role, target in rows:
                    edges[role].add(target)
                for role, targets in edges.items():
                    if len(targets) != 1 or role == "tiene":
                        continue
                    target = next(iter(targets))
                    if target in nodes:
                        continue
                    steps = roles + (role,)
                    if target == goal:
                        key = json.dumps(steps)
                        added = self.db.execute(
                            "INSERT OR IGNORE INTO skill_demo VALUES(?,?,?,?,?)",
                            (task, key, start, goal, source)).rowcount
                        self.db.execute("INSERT OR IGNORE INTO skill_witness VALUES(?,?,?,?)",
                                        (task,key,start,source))
                        if added:
                            self.db.executemany("INSERT INTO skill_guard VALUES(?,?,?,?,?)",
                                [(a, r, task, key, start) for a, r in zip(nodes, steps)])
                            found += 1
                    elif len(steps) < depth:
                        stack.append((target, nodes+(target,), steps))
            return found

    def _risk(self, task: str, route: str) -> tuple[float, int]:
        rows = self.db.execute("""
            SELECT error FROM skill_trial WHERE task=? AND route=? AND error IS NOT NULL
            ORDER BY id DESC LIMIT 8""", (task,route)).fetchall()
        return (1 + sum(row[0] for row in rows))/(2 + len(rows)), len(rows)

    def solve(self, task: str, start: str, *, budget: int = 64, record: bool = False,
              policy: str = "adaptive", expanded: bool = False) -> Plan:
        """Choose once, reserving enough units to check each step and return."""
        if budget < 1 or policy not in {"adaptive","cheap","explore"}:
            raise ValueError("Política o presupuesto inválido")
        task, start = label(task), label(start)
        with self.db:
            self.db.execute("BEGIN IMMEDIATE" if record else "BEGIN")
            result = self._select(task, start, budget, policy, expanded)
            if record and result.answer is not None:
                cursor = self.db.execute(
                    "INSERT INTO skill_trial(task,route,prediction) VALUES(?,?,?)",
                    (task, json.dumps(result.roles), json.dumps(asdict(result))))
                return replace(result, trial=cursor.lastrowid)
            return result

    def _select(self, task: str, start: str, budget: int, policy: str, expanded: bool) -> Plan:
        empty = Plan("presupuesto agotado", None, (), (), 1, 0, None, 0)
        if budget < 3:
            return empty
        # Read one counter per executable route, independent of the number of examples.
        rows = self.db.execute("SELECT route,support FROM skill_route WHERE task=? AND support>=2 LIMIT ?",
                               (task, budget-2)).fetchall()
        cost = 2 + len(rows)
        if cost >= budget:
            return replace(empty, cost=cost)
        options = []
        for route, support in rows:
            roles = tuple(json.loads(route))
            if cost + 1 > budget:
                return replace(empty, cost=cost)
            risk, samples = self._risk(task, route)
            cost += 1
            decisions = len(roles) if expanded else 1
            work = decisions + len(roles)
            priority = {"cheap": 0, "adaptive": risk, "explore": samples}[policy]
            options.append((priority, work, roles, risk, support, decisions))
        if not options:
            return replace(empty, status="sin procedimiento", cost=cost)
        for _, work, roles, risk, support, decisions in sorted(options):
            if cost + work > budget:
                continue
            trace = []
            spent = 0
            node = start
            for position, role in enumerate(roles):
                spent += 1 + int(expanded or position == 0)
                if expanded:
                    # Re-select the next operation from the compatible procedures.
                    prefix = roles[:position]
                    selected = next(item for item in sorted(options)
                                    if item[2][:position] == prefix and item[1]+cost <= budget)
                    role = selected[2][position]
                rows = self.db.execute("""
                    SELECT b,source FROM skill_edge WHERE a=? AND role=? ORDER BY b,source LIMIT 1
                """, (node,role)).fetchone()
                if not rows or self.db.execute(
                    "SELECT 1 FROM skill_edge WHERE a=? AND role=? AND b>? LIMIT 1",
                    (node,role,rows[0])).fetchone() or rows[0] in {start, *(s[2] for s in trace)}:
                    return Plan("guarda cerrada", None, roles, tuple(trace),
                                  cost+spent, position+1 if expanded else 1, risk, support)
                trace.append((node, role, rows[0], rows[1]))
                node = rows[0]
            return Plan("candidata", node, roles, tuple(trace), cost+spent, decisions, risk, support)
        return replace(empty, cost=cost)

    def resolve(self, trial: int, actual: str) -> bool:
        actual = label(actual)
        if not actual:
            raise ValueError("Falta el resultado observado")
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            row = self.db.execute(
                "SELECT prediction FROM skill_trial WHERE id=? AND outcome IS NULL", (trial,)).fetchone()
            if not row:
                raise ValueError("Ensayo inexistente o ya resuelto")
            correct = json.loads(row[0])["answer"] == actual
            self.db.execute("UPDATE skill_trial SET outcome=?,error=? WHERE id=?",
                            (actual, int(not correct), trial))
            return correct
