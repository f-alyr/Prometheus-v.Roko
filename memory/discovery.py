"""Bounded discovery from active episodes, independent of the seed sentence parser."""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
import re
import sqlite3

from .reasoner import label


@dataclass(frozen=True)
class Unit:
    text: str
    occurrences: int
    saving: int


@dataclass(frozen=True)
class Link:
    subject: str
    relation: str
    target: str
    episode: int
    source: str
    neighborhood: frozenset[str]
    phrase: str


@dataclass(frozen=True)
class Recall:
    status: str
    subject: str
    choices: tuple[Link, ...] = ()


class CapacityError(ValueError):
    pass


def units(sequences: list[tuple[str, ...]], width: int = 5, *, compact: bool = False) -> list[Unit]:
    """Candidate dictionary. Require variable neighbors and a net token saving."""
    positions = defaultdict(list)
    for k, seq in enumerate(sequences):
        for i in range(len(seq)):
            for size in range(2,min(width,len(seq)-i)+1):
                positions[seq[i:i+size]].append((k,i))
    found = []
    for part, indices in positions.items():
        n = len(part)
        if len(indices)*(n-1) <= n+1:
            continue
        left, right = set(), set()
        count = 0
        previous = (-1,0)
        for k,i in indices:
            if (k,i)<previous:
                continue
            previous = k,i+n
            seq = sequences[k]
            left.add(seq[i-1] if i else None)
            right.add(seq[i+n] if i+n<len(seq) else None)
            count += 1
        saving = count*(n-1)-n-1
        if saving>0 and len(left)>1 and len(right)>1:
            found.append(Unit(("" if compact else " ").join(part),count,saving))
    return sorted(found,key=lambda u:(-u.saving,u.text))


def segment(training: str, probe: str) -> list[str]:
    """Induce a character dictionary then minimize test token count by suffix DP."""
    if len(training)>8192 or len(probe)>4096:
        raise CapacityError("Flujo superior al límite de segmentación")
    vocabulary = {u.text for u in units([tuple(training)],8,compact=True)}
    best = [0]*(len(probe)+1)
    step = [1]*len(probe)
    for i in reversed(range(len(probe))):
        best[i] = 1+best[i+1]
        for j in range(i+2,min(i+8,len(probe))+1):
            if probe[i:j] in vocabulary and 1+best[j]<best[i]:
                best[i],step[i] = 1+best[j],j-i
    tokens = []
    i = 0
    while i<len(probe):
        tokens.append(probe[i:i+step[i]])
        i += step[i]
    return tokens


ARTICLES = {"el","la","los","las","un","una","unos","unas"}
UNSAFE = set("no tampoco si jamás nunca quizá quizás podría posiblemente parece según ni nadie sin".split())
GLUE = ARTICLES | set("de del con a al y o en por para que se su sus es son como".split())


def words(text: str) -> tuple[str, ...]:
    return tuple(re.findall(r"[^\W_]+",label(text)))


def cue_words(text: str) -> set[str]:
    return set(words(text))-GLUE


class Map:
    """Read-only view. Hypotheses are not inserted into the factual graph."""
    def __init__(self, rows, budget: int):
        self.links = defaultdict(list)
        corpus = {}
        self.neighbors = defaultdict(set)
        denials = defaultdict(list)
        used = 0
        for row in rows:
            episode, source, text = row
            used += len(text)
            if used>budget*64:
                raise CapacityError("Texto superior al presupuesto de análisis")
            context = cue_words(text)
            if len(context)<=16 and not UNSAFE.intersection(words(text)) and "?" not in text:
                for token in context:
                    self.neighbors[token].update(context-{token})
            for raw in re.split(r"[.;!\n]+",text):
                seq = words(raw)
                negative = {"no","nunca","jamás","tampoco"}
                if negative.intersection(seq) and "?" not in raw:
                    key = tuple(t for t in seq if t not in ARTICLES and t not in negative)
                    denials[key].append(context-set(seq))
                if ("?" in raw or "," in raw or "|" in raw or not 3<=len(seq)<=24
                        or UNSAFE.intersection(seq)):
                    continue
                corpus.setdefault(seq,[]).append((episode,source,context,raw.strip()))
        self.denials = denials
        self.units = units(list(corpus))
        supports = defaultdict(set)
        for seq in corpus:
            for i in range(1,len(seq)-1):
                if seq[i] in GLUE:
                    continue
                for j in range(i+1,min(len(seq),i+6)):
                    k = j+int(seq[j] in ARTICLES)
                    if k<len(seq) and seq[j-1] not in ARTICLES:
                        supports[seq[i:j]].add((seq[:i],seq[k:]))
        self.frames = {}
        for frame, pairs in supports.items():
            # Each slot must vary immediately next to the proposed frame.
            if len({x[-1] for x,y in pairs})>=2 and len({y[0] for x,y in pairs})>=2:
                self.frames[frame] = len(pairs)
        for seq, evidence in corpus.items():
            candidates = []
            for i in range(1,len(seq)-1):
                for j in range(i+1,min(len(seq),i+6)):
                    frame = seq[i:j]
                    if frame not in self.frames:
                        continue
                    left = seq[int(seq[0] in ARTICLES):i]
                    right = seq[j+int(seq[j] in ARTICLES):]
                    if not left or not right or max(len(left),len(right))>5:
                        continue
                    if left[-1] in GLUE or right[0] in GLUE:
                        continue
                    candidates.append(((len(frame),self.frames[frame]),left,frame,right))
            candidates.sort(reverse=True)
            if not candidates or len(candidates)>1 and candidates[0][0]==candidates[1][0]:
                continue
            _,left,frame,right = candidates[0]
            a,r,b = (" ".join(t) for t in (left,frame,right))
            negated = denials.get(tuple(t for t in seq if t not in ARTICLES),())
            for episode,source,context,phrase in evidence:
                neighborhood = frozenset(context-set(seq))
                if any(not c or not neighborhood or neighborhood & c for c in negated):
                    continue
                self.links[a].append(Link(a,r,b,episode,source,neighborhood,phrase))

    def recall(self, subject: str, cue: str = "", relation: str = "") -> Recall:
        subject = label(subject)
        options = [edge for edge in self.links.get(subject,())
                   if not relation or edge.relation==label(relation)]
        if not options:
            return Recall("desconocido",subject)
        hints = cue_words(cue)
        if hints:
            score = [len(hints & e.neighborhood) for e in options]
            if not max(score):
                # One indirect hop; exclude the subject and possible answers as bridges.
                banned = cue_words(subject)
                for edge in options:
                    banned.update(cue_words(edge.target+" "+edge.relation))
                expanded = set().union(*(self.neighbors.get(w,set()) for w in hints-banned))
                score = [len((expanded-banned) & e.neighborhood) for e in options]
                if not max(score):
                    return Recall("sin contexto",subject)
            options = [e for e,s in zip(options,score) if s==max(score)]
        by_pair = {(e.relation,e.target):e for e in options}
        return Recall("candidata" if len(by_pair)==1 else "ambiguo",subject,tuple(by_pair.values()))

    def predict(self, subject: str, relation: str, budget: int = 256) -> tuple[str, ...]:
        """Induce a two-step mapping only when its demonstrations agree."""
        subject, relation = label(subject), label(relation)
        if self.recall(subject,relation=relation).choices:
            return ()
        graph = defaultdict(lambda: defaultdict(set))
        for a, edges in self.links.items():
            for edge in edges:
                graph[a][edge.relation].add(edge.target)
        support = defaultdict(set)
        rejected = set()
        for a, relations in graph.items():
            if a==subject or relation not in relations:
                continue
            for first, mids in relations.items():
                if first==relation or len(mids)!=1:
                    continue
                mid = next(iter(mids))
                if mid in {subject,a}:
                    continue
                for second, targets in graph.get(mid,{}).items():
                    budget -= 1
                    if budget<0:
                        raise CapacityError("Presupuesto de composición agotado")
                    if second==relation:
                        continue
                    key = first,second
                    if len(targets)!=1 or targets!=relations[relation]:
                        rejected.add(key)
                    else:
                        support[key].add((mid,next(iter(targets))))
        results = set()
        for (first,second), pairs in support.items():
            if (first,second) in rejected or min(len({p[i] for p in pairs}) for i in (0,1))<2:
                continue
            mids = graph.get(subject,{}).get(first,())
            if len(mids)!=1:
                continue
            mid = next(iter(mids))
            targets = graph.get(mid,{}).get(second,())
            if len(targets)==1:
                target = next(iter(targets))
                denied = tuple(t for t in words(f"{subject} {relation} {target}") if t not in ARTICLES)
                if len({subject,mid,target})==3 and denied not in self.denials:
                    results.add((subject,first,mid,second,target))
        return next(iter(results)) if len(results)==1 else ()


class Discovery:
    def __init__(self, db: sqlite3.Connection):
        self.db = db
        self.key = self.value = None
        db.executescript("""
            CREATE TABLE IF NOT EXISTS discovery_rev(id INTEGER PRIMARY KEY, n INTEGER);
            INSERT OR IGNORE INTO discovery_rev VALUES(1,0);
            CREATE INDEX IF NOT EXISTS active_episodes ON episode(id) WHERE active=1;
            CREATE TRIGGER IF NOT EXISTS refresh_episode AFTER INSERT ON episode BEGIN
                UPDATE discovery_rev SET n=n+1;
            END;
            CREATE TRIGGER IF NOT EXISTS refresh_text AFTER UPDATE OF text,active,source ON episode BEGIN
                UPDATE discovery_rev SET n=n+1;
            END;
            CREATE TRIGGER IF NOT EXISTS remove_episode AFTER DELETE ON episode BEGIN
                UPDATE discovery_rev SET n=n+1;
            END;
        """)

    def build(self, budget: int = 256) -> Map:
        if not 1<=budget<=1024:
            raise CapacityError("El presupuesto de descubrimiento debe estar entre 1 y 1024")
        revision = self.db.execute("SELECT n FROM discovery_rev WHERE id=1").fetchone()[0]
        key = (budget,revision)
        if self.key != key:
            rows = self.db.execute(
                "SELECT id,source,text FROM episode WHERE active=1 ORDER BY id LIMIT ?",
                (budget+1,)).fetchall()
            if len(rows)>budget:
                raise CapacityError("Hay más episodios activos que presupuesto")
            value = Map(rows,budget)
            self.key,self.value = key,value
        return self.value
