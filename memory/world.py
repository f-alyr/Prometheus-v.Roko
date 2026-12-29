"""A small, indexed dialogue model. Rebuildable from the local episode log."""
from __future__ import annotations

from dataclasses import dataclass
import re
import sqlite3
from .reasoner import label


ART = r"(?:(?:el|la|las|los|una?|unos|unas) )?"
WORD = r"[^\W\d_]\w*(?:-\w+)?"
RISK = re.compile(r"\b(si|según|quizás?|tal vez|ojalá|supón|supongamos|dijo|dicen|cree|creo|"
                  r"imagina|podría|habría|probablemente|parece|sería|asegura|pregunta|duda)\b")
CORRECT = re.compile(r"^(?:(?:digo, no|me equivoqué|rectifico|corrección|perdón|en realidad|quise decir|corrijo|disculpa)[,:]? +)+")
ROLES = {"reside":"vive", "habita":"vive", "labora":"trabaja", "nació":"nació",
         "se llama":"nombre", "se encuentra":"está", "queda":"está", "se dedica":"trabaja"}
VERBS = r"se llama|se encuentra|se dedica|vive|reside|habita|trabaja|labora|nació|está|queda|estudia|produce|usa|visita|come|bebe|prefiere|cuida|dirige|ayuda|conoce|admira|busca|viaja|lee|cultiva|fabrica|compra|vende|renta|tiene|toca|practica|enseña|prepara|diseña|construye|escribe|interpreta|habla|viste"
CLAIM = re.compile(rf"{ART}({WORD}(?: {WORD}){{0,2}}?) (no |nunca |ya no )?({VERBS}) (?:(en|a|al|de|como|con) )?(.+)")
FAMILY = r"mamá|papá|madre|padre|hermana|hermano|tía|tío|prima|primo|amiga|amigo|abuelo|abuela|hija|hijo|jefa|jefe|vecino|vecina|esposo|esposa|capital"
def canonical(text: str) -> str:
    text = re.sub(rf"^(?:mi|su) (?:{FAMILY}) (?={WORD})","",text)
    return re.sub(r" (?:actualmente|ahora|hoy)$","",entity(text))


PERSONAL = re.compile(r"(me llamo|vivo|trabajo|estudio|nací|prefiero|uso|leo|visito|como) (?:(en|como|a) )?(.+)")
PERSON = dict(zip("llamo vivo trabajo estudio nací prefiero uso leo visito como".split(),
                  "nombre vive trabaja estudia nació prefiere usa lee visita come".split()))
LINK = re.compile(rf"({WORD}) es (?:la |el )?({FAMILY}) de ({WORD})")
PRONOUNS = {"ella","él","el mismo","ella misma","esa persona","este","esta"}


def entity(text: str) -> str:
    return re.sub(r"^(el|la|los|las|un|una) ","",label(text)).strip(" .")


@dataclass(frozen=True)
class Claim:
    who: str
    role: str
    value: str
    positive: bool = True
    correction: bool = False
    reason: str = ""


def parse(text: str, focus: str = "") -> list[Claim]:
    """Parse explicit assertions only. Unsupported clauses do not become facts."""
    text = re.sub(r"^(?:hola|buenas|oye|por cierto|mira), +","",label(text).strip(" .!"))
    text = re.sub(r"^(?:ahora|actualmente|hoy en día) +","",text)
    if (not text or any(c in text for c in '?¿"«»|') or RISK.search(text)
            or text.startswith(("qué ","quién ","dónde ","cómo ","cuándo ","por qué "))):
        return []
    corrected = bool(CORRECT.match(text))
    text = CORRECT.sub("",text)
    text, _, reason = text.partition(" porque ")
    if reason:
        event = re.fullmatch(rf"({WORD}) ({WORD}(?: {WORD}){{0,6}})",text)
        if event and not CLAIM.fullmatch(text) and not PERSONAL.fullmatch(text) and not re.search(
                r"\b(no|nunca|ni|nadie)\b", text):
            return [Claim(event[1],"causa",event[2],True,corrected,reason)]
    kin = LINK.fullmatch(text)
    if kin:
        return [Claim(kin[3],kin[2],kin[1],True,corrected,reason)]
    attribute = re.fullmatch(rf"({WORD}(?: {WORD}){{0,2}}?) (no )?es ({WORD})",text)
    if attribute and attribute[1] not in {"qué","quién","esto","eso"}:
        return [Claim(canonical(attribute[1]),"atributo",attribute[3],not attribute[2],corrected,reason)]
    preference = re.fullmatch(rf"a (.+?) (?:le gusta|le encanta|le fascina) (?:más )?({WORD}(?: {WORD}){{0,2}})", text)
    if preference:
        return [Claim(canonical(preference[1]),"gusta",entity(preference[2]),True,corrected,reason)]
    result = []
    for i,part in enumerate(re.split(rf"(?:; | y |, )(?:también )?(?=(?:{WORD} )?(?:no )?(?:{VERBS}|vivo|trabajo|estudio|nací|prefiero|uso|leo|visito|como) )",text)):
        own = PERSONAL.fullmatch(part)
        if own and own[1]=="leo" and (CLAIM.fullmatch(part) or " de " in part):
            own = None
        if own:
            who,role,value,neg = "yo",PERSON[own[1].split()[-1]],own[3],False
        else:
            if (i or corrected) and focus and re.match(rf"^(?:no )?(?:{VERBS}) ",part):
                part = f"{focus} {part}"
            match = CLAIM.fullmatch(part)
            if not match:
                return []
            who,neg,role,_,value = match.groups()
            role = ROLES.get(role,role)
            who = canonical(who)
            if who in PRONOUNS:
                who = focus
            if not who or set(who.split()) & {"no","nunca","nadie","ayer","pero","en","y","hoy","que"}:
                return []
        if role=="tiene" and " en " in value:
            return []
        if role=="trabaja" and (" trabaja como " in part or part.startswith("trabajo como ")):
            role = "oficio"
        if not re.fullmatch(rf"{WORD}(?: {WORD}){{0,5}}",value) or " y " in value:
            return []
        result.append(Claim(who,role,entity(value),not neg,corrected,reason))
        focus = who
    return result


class World:
    def __init__(self, db: sqlite3.Connection):
        self.db = db
        db.executescript("""
            CREATE TABLE IF NOT EXISTS utterance(
                id INTEGER PRIMARY KEY, episode INTEGER, who TEXT, role TEXT, value TEXT,
                positive INTEGER, correction INTEGER, reason TEXT);
            CREATE INDEX IF NOT EXISTS utterance_lookup ON utterance(who,role,id DESC);
            CREATE INDEX IF NOT EXISTS utterance_reverse ON utterance(role,value,who);
            CREATE INDEX IF NOT EXISTS utterance_episode ON utterance(episode);
            CREATE TABLE IF NOT EXISTS indexed_episode(id INTEGER PRIMARY KEY);
        """)

    def index(self, episode: int, text: str, focus: str="") -> None:
        if not self.db.execute("INSERT OR IGNORE INTO indexed_episode VALUES(?)",(episode,)).rowcount:
            return
        for line in re.split(r"[.!]+",text):
            claims = parse(line,focus)
            for c in claims:
                self.db.execute("""INSERT INTO utterance(episode,who,role,value,positive,correction,reason)
                    VALUES(?,?,?,?,?,?,?)""",(episode,c.who,c.role,c.value,c.positive,c.correction,c.reason))
                focus = c.who
            if claims and claims[-1].role in {"conoce","admira","cuida","ayuda","visita"}:
                focus = ""
            if line.strip() and not claims:
                focus = ""

    def backfill(self, budget: int) -> int:
        if not 1<=budget<=1024:
            raise ValueError("Presupuesto inválido")
        with self.db:
            rows = self.db.execute("""SELECT id,text FROM episode e WHERE active=1 AND
                NOT EXISTS(SELECT 1 FROM indexed_episode i WHERE i.id=e.id) ORDER BY id LIMIT ?""",
                (budget,)).fetchall()
            for row in rows:
                self.index(*row)
            return len(rows)

    def recall(self, who: str, role: str, limit: int = 64):
        rows = self.db.execute("""SELECT u.*,e.source FROM utterance u JOIN episode e ON e.id=u.episode
            WHERE u.who=? AND u.role=? AND e.active=1 ORDER BY u.id DESC LIMIT ?""",
            (who,role,limit+1)).fetchall()
        positives, negatives, history = {}, set(), []
        for i,row in enumerate(rows):
            if i>=limit:
                return "limit",[],history
            history.append(row)
            if row["positive"]:
                positives.setdefault(row["value"],row)
            else:
                negatives.add(row["value"])
            if row["correction"] and row["positive"]:
                break
        if not history:
            # Reuse the reversible constructions learned in the current context.
            forms = self.db.execute("""
                SELECT p.last AS value,p.source FROM grammar g JOIN phrase p USING(form)
                WHERE g.role=? AND g.rev=0 AND p.first=?
                UNION ALL
                SELECT p.first,p.source FROM grammar g JOIN phrase p USING(form)
                WHERE g.role=? AND g.rev=1 AND p.last=? LIMIT ?
            """,(role,who,role,who,limit+1)).fetchall()
            if len(forms)>limit:
                return "limit",[],[]
            if forms:
                unique = {r["value"]:dict(r) for r in forms}
                return ("pattern" if len(unique)==1 else "conflict"),list(unique.values()),[]
            return "missing",[],[]
        active = [v for k,v in positives.items() if k not in negatives]
        if not active:
            return "denied",[],history
        return ("known" if len(active)==1 else "conflict"), active,history

    def roles(self, who: str) -> list[str]:
        return [r[0] for r in self.db.execute("""SELECT DISTINCT role FROM utterance u
            JOIN episode e ON e.id=u.episode WHERE u.who=? AND e.active=1 ORDER BY role LIMIT 12""",(who,))]

    def known(self, who: str) -> bool:
        return bool(self.db.execute("""SELECT 1 FROM utterance u JOIN episode e ON e.id=u.episode
            WHERE u.who=? AND e.active=1 LIMIT 1""",(who,)).fetchone())
