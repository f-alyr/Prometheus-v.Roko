"""Curvas longitudinales en SVG y sus datos en CSV, a partir de results.json. No ejecuta motores ni pilotos.

    py -3.12 experiments/learning_dynamics/curves.py            crea o rehace curves/
    py -3.12 experiments/learning_dynamics/curves.py --check    comprueba que curves/ sale de results.json, sin escribir

Las figuras, las medidas y las escalas están fijadas aquí antes de que existan resultados. Una medida
que debería existir y falta es un error. Una pregunta que ese brazo no hace se indica en su panel.
Cada línea es la media de las semillas y cada banda va de la semilla más baja a la más alta.
"""
from __future__ import annotations

import argparse
import csv
from dataclasses import dataclass
from html import escape
import io
from itertools import accumulate
import json
from math import ceil, floor, log2, log10
from pathlib import Path
import sys
import textwrap

HERE = Path(__file__).resolve().parent
ENGINES = {"actual":("Motor actual","#257de0"),"referencia":("Referencia","#f47230")}
INK,SOFT,GRID,AXIS,SHADE,PAPER = "#191919","#666666","#e7e7e7","#c2c2c2","#f4f4f4","#ffffff"
FONT = "system-ui, -apple-system, 'Segoe UI', Helvetica, Arial, sans-serif"
WIDTH,LEFT,RIGHT,GAP,PLOT = 1000,62,18,20,112
SHARE,LAW = "proporción","estricta"
MATCHED = (8,16,24,32)  # Dosis con el mismo multiconjunto de escenas (PROTOCOL.md).
OPTIONS = {"variacion":7,"compuesta":8}  # Acciones posibles. En las demás preguntas son cinco.


# --- Qué se dibuja. ---

@dataclass(frozen=True)
class Row:
    """Una fila de paneles. `measures` puede variar por brazo: se usa la primera que ese brazo pregunta."""
    title: str
    measures: tuple[str,...]
    unit: str = SHARE
    only_current: bool = False  # La referencia no declara relaciones sin nombres.
    first: bool = False         # En el retorno, añade el primer aprendizaje del tronco.


@dataclass(frozen=True)
class Figure:
    name: str
    title: str
    note: str
    arms: tuple[str,...]
    rows: tuple[Row,...]
    matched: bool = False


ARMS = dict(
    diversa="Un dominio nuevo por unidad",repetida="La primera unidad, una y otra vez",
    superficial="Un dominio, detalles irrelevantes nuevos",estrecha="Dominios nuevos, un solo contexto",
    local="Una regla propia por dominio",bloques="Las escenas de diversa, por contextos",
    valores="El contexto es un valor, sin nombre estable",rara="1 excepción de cada 8 escenas",
    frecuente="1 excepción de cada 4, repartidas",inicio="Como frecuente, excepciones al principio",
    final="Como frecuente, excepciones al final",relleno="Base diversa. Escenas ajenas y retorno",
    inversion="Base diversa. Ley contraria y retorno",cadena="Base diversa. Lecciones encadenadas",
    cadena_local="Base local. Las mismas lecciones",cadena_vacia="Sin base. Las mismas lecciones",
    compuesta="Base diversa. Lecciones de tres piezas")
MAIN = ("diversa","repetida","superficial","estrecha","local")
WORK,SQL = "unidades de trabajo","instrucciones SQLite"
PRACTICE = Row("Trabajo acumulado de práctica, con el del tronco",("practica.trabajo_acumulado",),WORK)
FIGURES = (
    Figure("1_adquisicion","Adquisición y generalización según la experiencia",
           "Mismas preguntas en todos los brazos y dosis. Solo cambia lo practicado.",MAIN,(
        Row("Dominio nuevo (estricta)",("acierto.estricta",)),
        Row("Con todos los nombres cambiados (renombrada)",("acierto.renombrada",)),
        Row("Con más acciones y rasgos (variacion)",("acierto.variacion",)),
        Row("Contracaso que solo difiere en el contexto (contexto)",("acierto.contexto",)),
        Row("Contracaso que solo difiere en la transformación (transformacion)",("acierto.transformacion",)))),
    Figure("2_excepciones","Regla y excepciones según su frecuencia y distribución",
           "Frecuente, inicio y final contienen las mismas escenas en 8, 16, 24 y 32 (líneas verticales). Solo ahí se comparan entre sí.",
           ("diversa","rara","frecuente","inicio","final"),(
        Row("Aplica la excepción (excepcion)",("acierto.excepcion",)),
        Row("Aplica la regla en el mismo dominio (ancla)",("acierto.ancla",)),
        Row("Distingue: acierta la regla y su excepción en la misma situación",("discriminacion",)),
        Row("Conserva la regla en dominios nuevos (estricta)",("acierto.estricta",))),True),
    Figure("3_orden","Orden de los contextos y discriminación",
           "Bloques y diversa contienen las mismas escenas en 8, 16, 24 y 32 (líneas verticales). Solo ahí se comparan entre sí.",
           ("diversa","bloques","estrecha","valores"),(
        Row("Dominio nuevo, todas las situaciones (estricta)",("acierto.estricta",)),
        Row("Solo contexto quieto",("acierto.estricta.contexto_quieto",)),
        Row("Solo contexto que alterna",("acierto.estricta.contexto_alterna",)),
        Row("Ventaja de la opción elegida: estricta menos desconocida",("separacion",),"diferencia de ventaja")),True),
    Figure("4_memoria","Memoria y uso de las representaciones",
           "Las filas sin referencia muestran relaciones sin nombres, que solo declara el motor actual.",MAIN,(
        Row("Objetos guardados",("memoria.objetos",),"objetos"),
        Row("Pasos guardados",("memoria.pasos",),"pasos"),
        Row("Relaciones guardadas que usan diferencias, solo motor actual",("relaciones.con_diferencias",),"relaciones",True),
        Row("Hay lectura favorable a la respuesta (estricta), solo motor actual",("disponible.estricta",),SHARE,True),
        Row("Usa una relación al responder (estricta), solo motor actual",("usada.estricta",),SHARE,True))),
    Figure("5_recuperacion","Interferencia, inversión de la ley y recuperación",
           "Las ramas parten de la base de diversa con 16 unidades. El retorno repite la estructura de sus primeras unidades, con otros nombres.",
           ("relleno","inversion"),(
        Row("Responde según la ley original (estricta)",("acierto.estricta",),first=True),
        Row("Responde con la otra apertura, la que pide la ley contraria (estricta)",("otra.estricta",),first=True),
        Row("Recuerda la primera unidad (identica)",("acierto.identica",)),
        Row("Hay lectura favorable a la ley original (estricta), solo motor actual",("disponible.estricta",),SHARE,True,True),
        Row("Relaciones guardadas que usan diferencias, solo motor actual",("relaciones.con_diferencias",),"relaciones",True),
        PRACTICE)),
    Figure("6_recursion","Composición y recursión sobre lo estabilizado",
           "Las ramas parten de un tronco con 16 unidades. Cadena_vacia parte de cero. Las preguntas compuestas solo se hacen en su rama.",
           ("cadena","cadena_local","cadena_vacia","compuesta"),(
        Row("Tarea de composición (encadenada, o compuesta en su rama)",("acierto.encadenada","acierto.compuesta")),
        Row("Usa una relación superior (encadenada), solo motor actual",("uso_superior",),SHARE,True),
        Row("Relaciones superiores guardadas, solo motor actual",("relaciones.superiores",),"relaciones",True),
        Row("Conserva la relación simple (estricta)",("acierto.estricta",)),
        PRACTICE)),
    Figure("7_costes","Costes de practicar y de resolver",
           "Resolver acumula las baterías de preguntas en los puntos comunes a todos los brazos. No forma parte de la práctica.",MAIN,(
        Row("Práctica, trabajo acumulado",("practica.trabajo_acumulado",),WORK),
        Row("Resolución, trabajo acumulado",("resolucion.trabajo_acumulado",),WORK),
        Row("Práctica, SQLite acumulado",("practica.sql_acumulado",),SQL),
        Row("Resolución, SQLite acumulado",("resolucion.sql_acumulado",),SQL),
        Row("Resolver una pregunta (estricta)",("trabajo.estricta",),f"{WORK} por pregunta"),
        Row("Errores al practicar, desde el punto anterior dibujado",("practica.errores_por_escena",),"errores por escena"))))


# --- Lectura. ---

def kind(measure):
    """Tipo de pregunta del que depende una medida, o None."""
    if measure in ("discriminacion","separacion","uso_superior"):
        return dict(discriminacion="excepcion",separacion="desconocida",uso_superior="encadenada")[measure]
    head,*rest = measure.split(".")
    return rest[0] if head in ("acierto","otra","trabajo","disponible","usada") else None


class Data:
    """Series por brazo, motor y medida: un valor por punto y semilla."""

    def __init__(self, results):
        self.seeds,self.design,self.summary = results["semillas"],results["diseno"],results["resumen"]
        self.sound = results["criterios"]["L18_integridad"]["cumple"]
        self.fork,self.top = self.design["bifurcacion"],self.design["dosis_ramas"][-1]
        self.engines = {c:results["motores"][c]["sha256"][:8] for c in ENGINES}
        self.runs = {(r["brazo"],r["configuracion"],r["semilla"]):r for r in results["corridas"]}

    def base(self, arm):
        """Tronco del que parte una rama."""
        return self.design["ramas"][arm][0] if arm in self.design["ramas"] else None

    def branch(self, arm):
        return arm not in self.design["troncos"]

    def points(self, arm, engine):
        return [(p["fase"],p["dosis"]) for p in self.summary[arm][engine]["puntos"]]

    def asks(self, arm, measure):
        return kind(measure) in (None,*self.design["sondas"][arm])

    def values(self, arm, engine, measure):
        """Matriz [punto][semilla]. Los acumulados que el resumen no trae se suman desde `corridas`.

        `diversa` se pregunta en más puntos. Resolver se suma solo en los comunes, para que sea comparable.
        """
        part,name = measure.split(".",1) if "." in measure else (measure,"")
        if name=="sql_acumulado" or measure=="resolucion.trabajo_acumulado":
            field,scale = ("sql_miles",1000) if name=="sql_acumulado" else ("trabajo",1)
            counts = lambda p: part=="practica" or self.branch(arm) or p["dosis"] in self.design["dosis_dispersas"]
            columns = [accumulate(p[part][field]*scale if counts(p) else 0 for p in self.runs[arm,engine,s]["puntos"]) for s in self.seeds]
            found = [list(row) for row in zip(*columns,strict=True)]
        else:
            found = self.summary[arm][engine]["medidas"].get(measure)
        if found is None:
            raise ValueError(f"Falta la medida {measure} en {arm}, {engine}")
        if len(found)!=len(self.points(arm,engine)) or any(len(row)!=len(self.seeds) for row in found):
            raise ValueError(f"Puntos o semillas incompletos en {measure}, {arm}, {engine}")
        return found

    def series(self, arm, engine, measure):
        """Puntos (origen, fase, dosis, valores). En una rama, el primero es la base heredada del tronco."""
        found = [(arm,*p,v) for p,v in zip(self.points(arm,engine),self.values(arm,engine,measure),strict=True)]
        if measure.startswith("resolucion.") and not self.branch(arm):
            found = [p for p in found if p[2] in self.design["dosis_dispersas"]]
        trunk = self.base(arm)
        if trunk and self.asks(trunk,measure):
            found = [p for p in self.series(trunk,engine,measure) if p[2]==self.fork]+found
        return found


def panels(data):
    """Cada panel con sus series ya leídas. Es lo único que se dibuja y lo único que se exporta."""
    found = {}
    for figure in FIGURES:
        for r,row in enumerate(figure.rows):
            for arm in figure.arms:
                measure = next((m for m in row.measures if data.asks(arm,m)),None)
                lines = {}
                if measure:
                    for engine in ENGINES:
                        if engine=="actual" or not row.only_current:
                            lines[engine] = data.series(arm,engine,measure)
                    if row.first and "retorno" in {p[1] for p in lines["actual"]}:
                        again = [p[2] for p in lines["actual"] if p[1]=="retorno"]
                        lines["primero"] = [p for p in data.series(data.base(arm),"actual",measure) if p[2] in again]
                found[figure.name,r,arm] = measure,lines
    return found


def tidy(data, drawn):
    """Una fila por semilla, punto, motor y medida. Sin repetir lo que aparece en varias figuras."""
    units = {m:row.unit for f in FIGURES for row in f.rows for m in row.measures}
    rows = {}
    for measure,lines in drawn.values():
        for line,series in lines.items():
            engine = "actual" if line=="primero" else line
            for arm,phase,dose,values in series:
                for seed,value in zip(data.seeds,values,strict=True):
                    rows[measure,arm,engine,phase,dose,seed] = value
    order = {name:n for n,name in enumerate([p for a in ARMS for e in ENGINES for p in [(a,e,*q) for q in data.points(a,e)]])}
    out = io.StringIO()
    table = csv.writer(out,lineterminator="\n")
    table.writerow(("medida","unidad","brazo","tipo_brazo","base","motor","fase","dosis_fase","semilla","valor"))
    for key in sorted(rows,key=lambda k: (k[0],order[k[1:5]],k[5])):
        measure,arm,engine,phase,dose,seed = key
        value = rows[key]
        base = f"{data.base(arm)}@{data.fork}" if data.base(arm) else ""
        table.writerow((measure,units[measure],arm,"rama" if base else "desde_cero" if data.branch(arm) else "tronco",base,
                        engine,phase,dose,seed,"" if value is None else value))
    return out.getvalue()


# --- Dibujo. ---

def number(value):
    """Con coma decimal y sin ceros sobrantes."""
    return f"{value:.4f}".rstrip("0").rstrip(".").replace(".",",").replace("-","−")


def tag(name, content=None, **attributes):
    told = "".join(f' {k.replace("_","-")}="{escape(str(round(v,2) if isinstance(v,float) else v))}"' for k,v in attributes.items())
    return f"<{name}{told}/>" if content is None else f"<{name}{told}>{content}</{name}>"


def text(x, y, content, size=12, fill=INK, anchor="start", weight=400):
    return tag("text",escape(content),x=x,y=y,font_size=size,fill=fill,text_anchor=anchor,font_weight=weight)


def extent(content, size=12):
    """Anchura estimada por exceso, porque la fuente depende del lector."""
    return len(content)*size*.58


def scale(row, lines):
    """Límites, marcas y divisor comunes a toda una fila."""
    if row.unit==SHARE:
        return 0,1,(0,.5,1),1,row.unit
    seen = [v for series in lines for p in series for v in p[3] if v is not None]
    low,high = min((0,*seen)),max((0,*seen))
    if low==high:
        high = 1
    raw = (high-low)/3
    power = 10**floor(log10(raw))
    step = next(m*power for m in (1,2,5,10) if m*power>=raw)
    if row.unit in ("objetos","pasos","relaciones"):
        step = max(1,ceil(step))
    first,last = floor(low/step+1e-9),ceil(high/step-1e-9)
    factor,prefix = next(((f,p) for f,p in ((10**6,"millones de "),(10**4,"miles de ")) if high>=f),(1,""))
    factor = 1000 if factor==10**4 else factor
    return first*step,last*step,[n*step for n in range(first,last+1)],factor,prefix+row.unit


def marker(line, x, y, inherited=False):
    """Motor por color y forma. Un rombo hueco es la base heredada, que no se vivió en la rama."""
    fill = SOFT if line=="primero" else ENGINES[line][1]
    if inherited:
        r = 5 if line=="actual" else 7.5
        return tag("path",d=f"M{x:.1f} {y-r:.1f}l{r} {r}l-{r} {r}l-{r}-{r}z",fill=PAPER,stroke=fill,stroke_width=2)
    if line=="actual":
        return tag("circle",cx=x,cy=y,r=3.6,fill=fill,stroke=PAPER,stroke_width=1)
    if line=="referencia":
        return tag("rect",x=x-4.2,y=y-4.2,width=8.4,height=8.4,fill=fill)
    return tag("path",d=f"M{x:.1f} {y-4.2:.1f}l4 7.2h-8z",fill=fill,stroke=PAPER,stroke_width=1)


def stroke(line, points):
    """La referencia es más ancha y va debajo: donde ambos motores coinciden, se ven los dos."""
    if line=="primero":
        look = dict(stroke=SOFT,stroke_width=1.5,stroke_dasharray="2 3")
    else:
        look = dict(stroke=ENGINES[line][1],**(dict(stroke_width=2) if line=="actual" else dict(stroke_width=5.5,stroke_opacity=.45)))
    return tag("polyline",points=" ".join(f"{x:.1f},{y:.1f}" for x,y in points),fill="none",stroke_linejoin="round",**look)


def panel(data, figure, arm, drawn, box, bounds):
    """Un panel. En una rama, cada fase tiene su propia zona y su propia cuenta de unidades."""
    (measure,lines),(left,top,width),(low,high,ticks,factor,_) = drawn,box,bounds
    out,branch = [],data.branch(arm)
    phases = list(dict.fromkeys(p for p,_ in data.points(arm,"actual")))
    longest = max(len(set(p for p,_ in data.points(a,"actual"))) for a in figure.arms)
    inner,start = width-16,left+8

    def across(origin, phase, dose):
        if branch:
            at = 0 if origin!=arm else phases.index(phase)*data.top+dose
            return start+inner*at/(data.top*longest)
        return start+inner*log2(1+dose)/log2(1+data.design["dosis"][-1])

    def height(value):
        return top+PLOT*(1-(value-low)/(high-low))
    if branch:
        for n,phase in enumerate(phases):
            a,b = across(arm,phase,0),across(arm,phase,data.top)
            if n%2:
                out.append(tag("rect",x=a,y=top,width=left+width-a,height=PLOT,fill=SHADE))
                out.append(tag("line",x1=a,x2=a,y1=top,y2=top+PLOT,stroke=AXIS,stroke_width=1))
            told = dict(relleno="escenas ajenas",inversion="ley contraria",cadena="encadenadas",compuesta="tres piezas").get(phase,phase)
            out.append(text((a+b)/2,top-7,told,12,SOFT,"middle"))
    else:
        out.append(text(left+width/2,top-7,arm,12,SOFT,"middle"))
    if figure.matched and not branch:
        out += [tag("line",x1=x,x2=x,y1=top,y2=top+PLOT,stroke=GRID,stroke_width=1) for x in (across(arm,None,d) for d in MATCHED)]
    out += [tag("line",x1=left,x2=left+width,y1=height(t),y2=height(t),stroke=AXIS if t==0 else GRID,stroke_width=1) for t in ticks]
    asked = kind(measure) if measure else None
    if measure and measure.startswith("acierto."):
        y = height(1/OPTIONS.get(asked,5))
        out.append(tag("line",x1=left,x2=left+width,y1=y,y2=y,stroke=SOFT,stroke_width=1,stroke_dasharray="1 3"))
    marks = [(across(arm,p,d),d) for p,d in data.points(arm,"actual")]
    if branch and data.base(arm):
        marks.insert(0,(across(None,None,0),0))
    shown = marks if branch else [m for m in marks if m[1] in (0,1,2,4,8,16,32)]
    out += [text(x,top+PLOT+15,str(d),12,SOFT,"middle") for x,d in shown]
    if not measure:
        return [*out,tag("rect",x=left+width/2-50,y=top+PLOT/2-10,width=100,height=20,fill=PAPER),
                text(left+width/2,top+PLOT/2+4,"No se pregunta",12,SOFT,"middle")]
    bands,curves,dots = [],[],[]
    for line in ("primero","referencia","actual"):  # El actual queda encima.
        run = []
        for origin,phase,dose,values in (*lines.get(line,()),(None,None,None,None)):
            if values is not None and None not in values:
                x = across(arm,"retorno",dose) if line=="primero" else across(origin,phase,dose)
                run.append((x,[height(v) for v in values],height(sum(values)/len(values)),origin!=arm and line!="primero"))
                continue
            if run:  # Un punto sin valor en alguna semilla corta la línea.
                if line!="primero" and len(data.seeds)>1:
                    edge = [(x,min(v)) for x,v,_,_ in run]+[(x,max(v)) for x,v,_,_ in reversed(run)]
                    bands.append(tag("polygon",points=" ".join(f"{x:.1f},{y:.1f}" for x,y in edge),fill=ENGINES[line][1],fill_opacity=.12))
                curves.append(stroke(line,[(x,y) for x,_,y,_ in run]))
                dots += [marker(line,x,y,inherited) for x,_,y,inherited in run]
            run = []
    return out+bands+curves+dots


def legend(data, figure):
    """(dibujo, texto) de cada clave que aparece en la figura."""
    items = [((lambda x,y,e=e: stroke(e,[(x,y),(x+26,y)])+marker(e,x+13,y)),f"{name}, media") for e,(name,_) in ENGINES.items()]
    if len(data.seeds)>1:
        items.append((lambda x,y: "".join(tag("rect",x=x+13*n,y=y-6,width=13,height=12,fill=c,fill_opacity=.2) for n,(_,c) in enumerate(ENGINES.values())),
                      "de la semilla más baja a la más alta"))
    if any(m.startswith("acierto.") for r in figure.rows for m in r.measures):
        items.append((lambda x,y: tag("line",x1=x,x2=x+26,y1=y,y2=y,stroke=SOFT,stroke_width=1.5,stroke_dasharray="1 3"),"acierto al azar"))
    if any(data.base(a) for a in figure.arms):
        items.append((lambda x,y: marker("actual",x+5,y,True)+marker("referencia",x+20,y,True),"base heredada del tronco"))
    if any(r.first for r in figure.rows):
        items.append((lambda x,y: stroke("primero",[(x,y),(x+26,y)])+marker("primero",x+13,y),"primer aprendizaje, motor actual en diversa"))
    return items


def draw(data, figure, drawn):
    out,branch = [text(LEFT,34,figure.title,20,weight=600)],data.branch(figure.arms[0])
    y = 56
    for line in textwrap.wrap(figure.note,int((WIDTH-LEFT-RIGHT)/7.3)):
        out.append(text(LEFT,y,line,13,SOFT))
        y += 18
    if not data.sound:
        out.append(text(LEFT,y+2,"L18 (integridad) no se cumple. Según el protocolo, estas curvas no se interpretan.",13,"#dc3c3d",weight=600))
        y += 20
    x,y = LEFT,y+8
    for key,name in legend(data,figure):
        if x+34+extent(name)>WIDTH-RIGHT:
            x,y = LEFT,y+22
        out += [key(x,y),text(x+34,y+4,name,12)]
        x += 34+extent(name)+18
    count = len(figure.arms)
    width = (WIDTH-LEFT-RIGHT-GAP*(count-1))/count
    lefts = [LEFT+n*(width+GAP) for n in range(count)]
    y += 34
    told = [textwrap.wrap(ARMS[a],int(width/6.6)) for a in figure.arms]
    for left,arm,lines in zip(lefts,figure.arms,told):
        out.append(text(left,y,arm,14,weight=600))
        out += [text(left,y+17+15*n,line,12,SOFT) for n,line in enumerate(lines)]
    y += 17+15*max(map(len,told))+14
    for r,row in enumerate(figure.rows):
        cells = [drawn[figure.name,r,a] for a in figure.arms]
        bounds = scale(row,[s for _,lines in cells for s in lines.values()])
        out.append(tag("text",escape(row.title)+tag("tspan",escape(f"  ·  {bounds[4]}"),fill=SOFT,font_weight=400),
                       x=LEFT,y=y,font_size=13,fill=INK,font_weight=600))
        top = y+30
        low,high,ticks,factor,_ = bounds
        out += [text(LEFT-8,top+PLOT*(1-(t-low)/(high-low))+4,number(t/factor),12,SOFT,"end") for t in ticks]
        for left,arm,cell in zip(lefts,figure.arms,cells):
            out += panel(data,figure,arm,cell,(left,top,width),bounds)
        y = top+PLOT+44
    axis = ("Unidades de práctica dentro de cada fase (1 unidad = 4 escenas). El 0 es el inicio de la rama." if branch else
            "Unidades de práctica (1 unidad = 4 escenas), en escala log₂(1 + unidades)")
    out.append(text(LEFT+(WIDTH-LEFT-RIGHT)/2,y-8,axis,13,INK,"middle"))
    engines = " · ".join(f"{ENGINES[c][0].lower()} {data.engines[c]}" for c in ENGINES)
    seeds = ", ".join(map(str,data.seeds))
    out.append(text(LEFT,y+16,f"Semillas: {seeds}. Huellas: {engines}. Datos por semilla en curvas.csv.",12,SOFT))
    total = y+32
    body = "\n".join((tag("title",escape(figure.title)),tag("desc",escape(f"{figure.note} Brazos: {', '.join(figure.arms)}. Datos en curvas.csv.")),
                      tag("rect",width=WIDTH,height=total,fill=PAPER),*out))
    return tag("svg",f"\n{body}\n",xmlns="http://www.w3.org/2000/svg",viewBox=f"0 0 {WIDTH} {total}",width=WIDTH,height=total,
               role="img",font_family=FONT)+"\n"


def artifacts(results):
    """Nombre de archivo -> contenido. Determinista."""
    data = Data(results)
    drawn = panels(data)
    return {"curvas.csv":tidy(data,drawn),**{f"{f.name}.svg":draw(data,f,drawn) for f in FIGURES}}


def main():
    parser = argparse.ArgumentParser(description="Curvas longitudinales desde results.json, sin ejecutar motores")
    parser.add_argument("--resultados",type=Path,default=HERE/"results.json")
    parser.add_argument("--salida",type=Path,default=HERE/"curves")
    parser.add_argument("--check",action="store_true",help="compara con lo guardado sin escribir")
    args = parser.parse_args()
    if not args.resultados.exists():
        parser.error(f"No existe {args.resultados}. Lo crea pilot.py --reservas, que exige orden expresa")
    made = artifacts(json.loads(args.resultados.read_text(encoding="utf-8")))
    if args.check:
        wrong = [n for n,content in made.items() if not (p := args.salida/n).exists() or p.read_text(encoding="utf-8")!=content]
        print("Idéntico" if not wrong else "DIFERENTE: "+", ".join(wrong))
        return bool(wrong)
    args.salida.mkdir(parents=True,exist_ok=True)
    for name,content in made.items():
        (args.salida/name).write_text(content,encoding="utf-8",newline="\n")
        print(args.salida/name)
    return 0


if __name__=="__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
