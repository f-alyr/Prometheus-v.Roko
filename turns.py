"""Dialogue state, grounded references and short explanations."""
from __future__ import annotations

import re
from .memory.world import (CORRECT, PRONOUNS, RISK, ROLES, VERBS, WORD,
                           entity, parse, FAMILY, canonical)
from .memory.reasoner import label

ASK = re.compile(rf"(?:en qué (?:ciudad|lugar)|dónde|qué|a quién|cómo|cuál) ({VERBS})(?: (.+))?")
KIN = re.compile(rf"(?:la |el )?({FAMILY}) de ({WORD})")
SHORT = {"vivo":"vive","trabajo":"trabaja","estudio":"estudia","nací":"nació","prefiero":"prefiere",
         "me llamo":"nombre","leo":"lee","uso":"usa"}
DISPLAY = {"oficio":"trabaja como","vive":"vive en","trabaja":"trabaja en","nació":"nació en","está":"está en",
           "nombre":"se llama","viaja":"viaja a"}
MISSING = {"vive":"¿Dónde vive {}?", "trabaja":"¿Dónde trabaja {}?", "estudia":"¿Qué estudia {}?"}


def title(s: str) -> str:
    return s[:1].upper()+s[1:]


def render(who,role,value):
    if role in {"vive","nació","nombre","viaja"}:
        value = title(value)
    if role=="gusta":
        return f"A {title(who)} le gusta {value}."
    if role=="atributo":
        return f"{title(who)} es {value}."
    if who=="yo":
        verb = {"vive":"vives en","trabaja":"trabajas en","estudia":"estudias","nombre":"te llamas",
                "prefiere":"prefieres","nació":"naciste en","lee":"lees","usa":"usas"}.get(role,role)
        return f"{title(verb)} {value}."
    if KIN.fullmatch(f"{role} de x"):
        return f"{title(value)} es {role} de {title(who)}."
    return f"{title(who)} {DISPLAY.get(role,role)} {value}."


class Turns:
    def __init__(self, engine, budget):
        self.engine = engine
        self.world = engine.language.semantics.world
        self.limit = min(budget,128)
        self.reset()

    def reset(self):
        self.focus = self.role = self.proof = ""
        self.pending = self.confirmation = self.unresolved = None
        self.ambiguous = False

    def answer(self,who,role):
        if self.unresolved and role==self.unresolved:
            return "Hay una corrección pendiente. ¿Puedes repetirla con el nombre de la persona?"
        prefix = ""
        kin = KIN.fullmatch(who)
        if kin:
            kin_role,owner = kin.groups()
            state,links,_ = self.world.recall(owner,kin_role,self.limit)
            if state!="known":
                return f"¿A qué {kin_role} de {title(owner)} te refieres?"
            who = links[0]["value"]
            prefix = f"{title(who)} es {kin_role} de {title(owner)} (episodio {links[0]['episode']}). "
        if not who or who in PRONOUNS:
            if not self.focus or self.ambiguous:
                return "¿A quién te refieres?"
            who = self.focus
        state,active,history = self.world.recall(who,role,self.limit)
        if state=="missing" and role in {"abuelo","abuela"}:
            paths = []
            for parent in ("madre","padre","mamá","papá"):
                s,p,_ = self.world.recall(who,parent,self.limit)
                if s!="known":
                    continue
                for ancestor in (("madre","mamá") if role=="abuela" else ("padre","papá")):
                    status,g,_ = self.world.recall(p[0]["value"],ancestor,self.limit)
                    if status=="known":
                        paths.append((g[0],p[0],ancestor,parent))
            if len({p[0]["value"] for p in paths})==1:
                g,p,ancestor,parent = paths[0]
                self.proof = (f"{title(g['value'])} es {ancestor} de {title(p['value'])} "
                              f"(episodio {g['episode']}) y {title(p['value'])} es {parent} "
                              f"de {title(who)} (episodio {p['episode']}).")
                return f"{title(g['value'])} es una de las personas que identifico como {role} de {title(who)}."
            if paths:
                return "Conozco más de una rama familiar. ¿Cuál te interesa?"
        if state=="missing" and not self.world.known(who) and not prefix:
            return None
        if role=="produce" and state=="conflict" and history and all(
                r["source"]!="dialogue" for r in history):
            return None
        self.focus,self.role,self.ambiguous = who,role,False
        if state=="limit":
            return "Necesito revisar más versiones de ese dato."
        if state=="missing":
            if role in MISSING and who!="yo":
                self.pending = (who,role)
                return "Aún no lo sé. "+MISSING[role].format(title(who))
            return "Me falta ese dato."
        if role=="vive" and state=="denied":
            rental,leases,_ = self.world.recall(who,"renta",self.limit)
            if rental=="known":
                self.confirmation = (who,leases[0]["value"])
                return f"{title(who)} alquila en {title(leases[0]['value'])}. ¿También vive allí?"
        if state=="denied":
            return f"Solo tengo una negación vigente para {who}. No puedo dar una respuesta afirmativa."
        if state=="conflict":
            self.pending = (who,role)
            choices = " o ".join(f"{r['value']} ({r['source']})" for r in active)
            return f"Tengo versiones distintas sobre {title(who)}. ¿Cuál es la correcta, {choices}?"
        row = active[0]
        if state=="pattern":
            self.proof = prefix + f"Interpreté una construcción aprendida en {row['source']}."
            return "Por la forma de la frase, entiendo que "+render(who,role,row["value"])
        self.proof = prefix + f"Lo registré en el episodio {row['episode']} de {row['source']}."
        if row["reason"]:
            self.proof += " La razón que me diste fue «"+row["reason"]+"»."
        return render(who,role,row["value"])

    def handle(self, text: str) -> str | None:
        msg = label(text).strip(" ¿?¡!.")
        msg = re.sub(r"^(?:entonces|bien|oye|a ver|por cierto|dime|y), *¿?","",msg)
        msg = re.sub(r"^(?:te acuerdas|recuerdas|me recuerdas|puedes recordarme|me dices|sabes) (?:de )?","",msg)
        if msg.startswith(("es seguro que ","es cierto que ","es verdad que ")):
            claim = parse(msg.split(" que ",1)[1])
            if len(claim)==1:
                c = claim[0]
                state,active,_ = self.world.recall(c.who,c.role,self.limit)
                if state=="known" and active[0]["value"]==c.value and c.positive:
                    return "Coincide con lo que me contaste. No tengo verificación independiente."
            return "No tengo evidencia suficiente para confirmarlo."
        if msg in {"hola","buenas","buenos días","buenas tardes","gracias","muchas gracias"}:
            return None
        if msg in {"por qué","cómo lo sabes","de dónde sacaste eso","quién te lo dijo"} and self.proof:
            return self.proof
        self.proof = ""
        if msg in {"otro tema","cambia de tema","olvida el tema"} or msg.startswith(
                ("hablemos de ","hablemos del ","volvamos a ","estamos hablando de ")):
            self.reset()
            return None
        confirm,self.confirmation = self.confirmation,None
        if confirm and msg in {"sí","sí, así es","si","correcto","no"} and "?" not in text:
            if msg=="no":
                return "De acuerdo. Dejo pendiente el lugar de residencia."
            return self.handle(f"Rectifico: {confirm[0]} vive en {confirm[1]}.")
        pending,self.pending = self.pending,None
        question = "?" in text or "¿" in text
        if msg in {"buenas noches","hasta luego","adiós","vale","ok","está bien","perfecto"}:
            return "De acuerdo."
        if msg in {"no sé","no lo sé","no estoy seguro","no estoy segura","no importa"}:
            return "De acuerdo. Lo dejo sin resolver."
        if msg in {"qué recuerdas de mí","qué sabes de mí","qué sabes sobre mí"}:
            msg = "qué sabes de yo"
        why = re.fullmatch(rf"por qué (.+) ({WORD})",msg)
        if why:
            event,who = why.groups()
            state,_,items = self.world.recall(who,"causa",self.limit)
            reasons = {r["reason"] for r in items if r["value"]==event or r["value"].startswith(event+" ")}
            if len(reasons)==1:
                return "Porque "+reasons.pop()+"."
            return "No tengo una causa inequívoca."
        kin = re.fullmatch(rf"(?:y )?quién es (?:la |el )?({FAMILY}) de ({WORD})",msg)
        if kin:
            return self.answer(kin[2],kin[1]) or "Todavía no lo sé."
        summary = re.fullmatch(r"(?:qué sabes de|qué recuerdas de|cuéntame sobre|háblame de) (.+)",msg)
        if summary:
            who = entity(summary[1])
            roles = self.world.roles(who)
            if not roles or roles==["produce"]:
                return None
            bits = []
            for role in roles:
                state,active,_ = self.world.recall(who,role,self.limit)
                if state=="known":
                    if role!="causa":
                        bits.append(render(who,role,active[0]["value"]))
                elif state=="conflict":
                    bits.append(f"Hay desacuerdo sobre «{role}».")
            self.focus,self.ambiguous = who,False
            return " ".join(bits) or "No tengo datos afirmativos vigentes."
        clean = re.sub(r"^(?:y |sabes |recuerdas |me puedes decir |puedes decirme |dime )","",msg)
        clean = re.sub(r"^(donde|que|como|a quien) ",lambda m:{"donde":"dónde","que":"qué",
                        "como":"cómo","a quien":"a quién"}[m[1]]+" ",clean)
        clean = re.sub(r"^en qué (?:ciudad|lugar) ","dónde ",clean)
        occupation = re.fullmatch(r"(?:a qué se dedica|qué profesión tiene|de qué trabaja) (.+)",clean)
        if occupation:
            who = canonical(occupation[1])
            for role in ("oficio","atributo"):
                if self.world.recall(who,role,self.limit)[0]=="known":
                    return self.answer(who,role)
            return "No me consta su profesión."
        clean = re.sub(rf"^(?:cuándo|en qué (?:mes|año)) nació ", "dónde nació ",clean)
        clean = re.sub(rf"^qué {WORD} (?=(?:{VERBS}) )","qué ",clean)
        for pronoun in SHORT:
            if clean in ("dónde "+pronoun,"qué "+pronoun,"cómo "+pronoun):
                return self.answer("yo",SHORT[pronoun]) or "Todavía no me lo has contado."
        q = None if " la persona que " in clean else ASK.fullmatch(clean)
        if q:
            role = ROLES.get(q[1],q[1])
            who = canonical(q[2] or "")
            if who.startswith("su ") and self.focus:
                who = who[3:]+" de "+self.focus
            if role=="produce" and not self.world.known(who):
                return None
            reply = self.answer(who,role)
            if reply is None and role in MISSING and who:
                self.pending = (who,role)
                return "No lo sé todavía. "+MISSING[role].format(title(who))
            return reply
        relative = re.fullmatch(rf"qué (?:{WORD} )?({VERBS}) la persona que ({VERBS}) (?:en )?(.+)",msg)
        if relative:
            wanted,via,value = relative.groups()
            rows = self.world.db.execute("""
                SELECT DISTINCT who FROM utterance WHERE role=? AND value=? LIMIT 9
            """,(via,entity(value))).fetchall()
            if len(rows)>8:
                return "Necesito una pista adicional para identificar a la persona."
            candidates = []
            for (name,) in rows:
                status,values,_ = self.world.recall(name,via,self.limit)
                if status=="known" and values[0]["value"]==entity(value):
                    candidates.append(name)
            if len(candidates)==1:
                return self.answer(candidates[0],wanted)
            return "¿A qué persona te refieres?"
        if msg.startswith("y ") and self.role and self.world.known(entity(clean)):
            return self.answer(entity(clean),self.role)
        if msg.startswith(("te acuerdas ","sabes ","recuerdas ","me recuerdas ","puedes decirme ")) and not question:
            return "¿Puedes concretar qué dato buscas?"
        if question or msg.startswith(("qué ","quién ","dónde ","cómo ","cuándo ","cuál ","por qué ",
                "háblame ","cuéntame ","en qué ","sabes ","dime ","recuerdas ")):
            return None
        if RISK.search(msg) or any(mark in text for mark in '"«»'):
            return "Lo tomo como una posibilidad o una cita. No lo guardaré como hecho."
        valid_reply = False
        if pending and not question:
            state,options,_ = self.world.recall(*pending,self.limit)
            valid_reply = (msg.startswith("en ") or
                           (state=="conflict" and msg in {r["value"] for r in options}))
        if valid_reply and re.fullmatch(rf"(?:en )?{WORD}(?: {WORD}){{0,2}}",msg) and not re.search(
                rf"\b(?:{VERBS}|no|hola|mejor|quizá|yo|sí)\b", msg):
            who,role = pending
            msg = "rectifico: "+who+" "+role+" "+msg.removeprefix("en ")
        emphasis = re.fullmatch(rf"lo que ({VERBS}) es (.+)",msg)
        if emphasis and self.focus and not self.ambiguous:
            msg = f"{self.focus} {emphasis[1]} {emphasis[2]}"
        if re.fullmatch(rf"(?:{VERBS}) .+",msg) and self.focus and not self.ambiguous:
            msg = self.focus+" "+msg
        if re.match(r"^(ella|él|esa persona) ",msg):
            if self.ambiguous or not self.focus:
                return "¿A quién te refieres?"
            msg = re.sub(r"^(ella|él|esa persona) ",self.focus+" ",msg)
        extra = ""
        if CORRECT.match(msg):
            msg,_,extra = msg.partition(";")
            msg = re.sub(r", no en [^,]+$","",msg)
            rest = CORRECT.sub("",msg)
            if re.match(rf"(?:no )?(?:{VERBS}) ",rest):
                if not self.focus or self.ambiguous:
                    fields = parse("alguien "+rest)
                    self.unresolved = fields[0].role if fields else None
                    return "¿De quién quieres corregir el dato?"
                msg = "rectifico: "+self.focus+" "+rest
        rental = re.fullmatch(rf"(?:ahora |actualmente )?(?:alquila|renta) (?:una? )?(?:departamento|piso|casa|apartamento) en ({WORD}(?: {WORD}){{0,2}})",msg)
        if rental and self.focus and not self.ambiguous:
            self.confirmation = (self.focus,rental[1])
            self.engine.assimilate(f"{self.focus} renta en {rental[1]}.",source="dialogue")
            return "He registrado el alquiler. ¿Es también su residencia?"
        claims = parse(msg)
        if not claims:
            if CORRECT.match(msg):
                self.unresolved = self.role
                return "¿Puedes indicar el sujeto y el dato que quieres corregir?"
            self.focus = self.role = ""
            self.ambiguous = True
            return None
        self.engine.assimilate(msg+".",source="dialogue")
        last = claims[-1]
        self.focus,self.role = last.who,last.role
        self.ambiguous = len({claim.who for claim in claims})>1 or last.role in {"conoce","admira","cuida","ayuda","visita"}
        self.proof = ""
        if last.correction:
            self.unresolved = None
            suffix = " La otra cláusula queda sin confirmar." if extra else ""
            return "He actualizado el dato de "+title(last.who)+"."+suffix
        if not last.positive:
            return "Anoté la negación."
        return "Entendido. "+render(last.who,last.role,last.value)
