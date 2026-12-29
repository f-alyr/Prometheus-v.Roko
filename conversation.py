"""Short, session-local focus over the discovered map."""
from __future__ import annotations

from .memory.discovery import CapacityError, cue_words, words
from .memory.reasoner import label


class Conversation:
    def __init__(self, engine, budget: int = 64):
        from .turns import Turns
        self.turns = Turns(engine,budget)
        self.engine = engine
        self.budget = budget
        self.subject = ""
        self.relation = ""
        self.cue = ""
        self.topic = ""
        self.explanation = ""

    def reply(self, text: str) -> str:
        handled = self.turns.handle(text)
        if handled is not None:
            self.explanation = ""
            return handled
        message = label(text).strip(" ¿?¡!.")
        if message=="por qué" and self.explanation:
            return self.explanation
        if message not in {"gracias","muchas gracias"}:
            self.explanation = ""
        if message in {"hola","buenas","buenos días","buenas tardes"}:
            return "Hola. ¿Sobre qué te gustaría hablar?"
        if message in {"gracias","muchas gracias"}:
            return "De nada."
        if message in {"cambia de tema","otro tema","olvida el tema"}:
            self.subject = self.relation = self.cue = self.topic = ""
            return "¿Qué tema te interesa?"
        if message.startswith("hablemos del "):
            self.subject = message[len("hablemos del "):]
            self.relation = self.cue = self.topic = ""
            return f"De acuerdo. Hablemos del {self.subject}."
        for prefix in ("hablemos de ","estamos hablando de ","volvamos a "):
            if message.startswith(prefix):
                self.topic = message[len(prefix):]
                self.subject = self.relation = self.cue = ""
                return f"De acuerdo. Hablemos de {self.topic}."
        follow = message.startswith(("y ","en ","con ")) or message in {"por qué","qué más"}
        follow = follow and "." not in message and len(message.split())<=7 and bool(self.subject or "?" in text)
        request = message.startswith(("háblame de ","cuéntame sobre ","qué sabes de ",
                                      "qué hace ","qué pasa con ","dónde ","cómo ","qué ","quién "))
        if not (("?" in text or "¿" in text) or follow or request):
            if message.startswith(("dime ","recuerdas ","sabes ","en qué ","cuál ","cuándo ","por qué ")):
                return "¿Podrías reformular la pregunta?"
            self.engine.assimilate(text,source="dialogue")
            return "Observación registrada."
        try:
            view = self.engine.discovery.build(self.budget)
            return self._answer(view,message,follow,text)
        except CapacityError as exc:
            if follow or message.startswith(("háblame de ","cuéntame sobre ")):
                return str(exc)
            self.subject = self.relation = self.cue = ""
            return self._fallback(text)

    def _fallback(self, text):
        answer = self.engine.ask(text,budget=self.budget)
        if answer.startswith("No puedo responder con la evidencia disponible"):
            return "No he podido relacionar esa pregunta con mis recuerdos. ¿Puedes nombrar la persona y el dato que buscas?"
        return answer

    def _answer(self, view, message, follow, original):
        padded = " "+" ".join(words(message))+" "
        names = [a for a in view.links if " "+a+" " in padded]
        if names:
            names = [a for a in names if not any(a!=b and " "+a+" " in " "+b+" " for b in names)]
        if len(names)>1:
            return "¿A cuál te refieres, " + " o ".join(sorted(names)) + "?"
        subject = names[0] if names else self.subject if follow else ""
        if not subject:
            if follow:
                return "¿Sobre qué tema?"
            self.subject = self.relation = self.cue = ""
            return self._fallback(original)
        links = view.links[subject]
        relations = {edge.relation for edge in links}
        explicit = [r for r in relations if " "+r+" " in padded]
        relation = max(explicit,key=len) if explicit else ""
        if not relation and follow and self.relation in relations:
            relation = self.relation
        neighborhood = set().union(*(e.neighborhood for e in links))
        hints = (cue_words(message)-cue_words(subject)-cue_words(relation)) & neighborhood
        cue = " ".join(sorted(hints))
        if not cue and not follow:
            cue = self.topic
        if follow and not names and message.startswith(("y en ","en ","y con ","con ")) and not hints:
            cue = message.removeprefix("y ")
            if view.recall(subject,cue,relation).choices:
                hints = cue_words(cue)
        if not cue and follow and subject==self.subject:
            cue = self.cue
        if follow and not names and message.startswith(("y en ","en ","y con ")) and not hints:
            return "No encuentro evidencia en ese contexto. ¿Puedes precisar el tema?"
        if follow and not names and message.startswith("y ") and not hints and not explicit:
            return "No reconozco esa referencia. ¿Sobre qué tema quieres preguntar?"
        if not explicit and not follow and message.startswith(("qué ","quién ")) and not message.startswith(
                ("qué sabes de ","qué pasa con ")):
            for frame in sorted(view.frames,key=len,reverse=True):
                role = " ".join(frame)
                if " "+role+" " in padded and not cue:
                    path = view.predict(subject,role,self.budget)
                    if path:
                        self.subject,self.relation,self.cue = subject,role,""
                        self.explanation = "Ruta propuesta: " + " -> ".join(path)
                        return f"Mi hipótesis es {path[-1]}. Puedo mostrarte la ruta."
            if not message.startswith("qué hace ") or any(
                " "+" ".join(frame)+" " in padded for frame in view.frames if len(frame)>1
            ):
                return self._fallback(original)
        self.subject,self.relation,self.cue = subject,relation,cue
        result = view.recall(subject,cue,relation)
        if not result.choices:
            return "No tengo información suficiente en ese contexto."
        if len(result.choices)>1:
            sets = [e.neighborhood for e in result.choices]
            candidates = sorted(set().union(*sets)-set.intersection(*(set(s) for s in sets)))
            if candidates:
                return "¿En qué contexto? Encontré referencias a " + ", ".join(candidates[:5]) + "."
            return "Tengo varias lecturas. ¿Qué relación te interesa? " + ", ".join(sorted(relations))
        edge = result.choices[0]
        self.relation = edge.relation
        phrase = edge.phrase
        if message=="por qué":
            return f"Lo reconstruí del episodio {edge.episode} de {edge.source}. Es una asociación textual."
        return f"{phrase}. [episodio {edge.episode}]"
