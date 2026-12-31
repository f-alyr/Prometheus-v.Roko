"""Which traits veto the right action, and do orphan references add an obstacle? Observation only.

Results in DETAIL.md. Run with:
    py -3.12 experiments/diagnostics/detail.py --ensayo    debug seed, stores nothing
    py -3.12 experiments/diagnostics/detail.py             lives 160-167, creates detail.json

`diagnose.py` is loaded as it is: its `measure` compares every life with the published one, and
its `Watch` is extended in the memory of each process. Nothing is stored unless the whole
results.json is obtained again.
"""
from __future__ import annotations

import argparse
from collections import Counter
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
OUTPUT = HERE/"detail.json"
BACK = ("retorno_A","retencion_A")
SURE,KEEP = .75,4  # Reliability an object needs to speak, and outcomes it remembers.

spec = importlib.util.spec_from_file_location("diagnose",HERE/"diagnose.py")
sys.modules["diagnose"] = d = importlib.util.module_from_spec(spec)
spec.loader.exec_module(d)


def enough(outcomes):
    return (1+sum(outcomes))/(2+len(outcomes))>=SURE


class Detail(d.Watch):
    """The published observer, plus the path of each veto and the fate of the objects of A."""

    def __init__(self, config, path):
        super().__init__(config,path)
        self.refs,self.cohorts = {},{}  # Every reference ever named. Objects of A by phase.
        Detail.last_one = self

    # States and conditions, with the engine's own pure functions.

    def open(self, ref, meter):
        """Stands for `Contents`, and also knows the references already deleted."""
        return self.refs[ref]

    def step(self, signals, refs, prefix):
        from micro_cognitive_engine import integration as layer
        return layer.Step(json.loads(signals),json.loads(refs),tuple(json.loads(prefix)))

    def alive(self):
        return {i for i, in self.query("SELECT id FROM m13_ref WHERE ctx='tareas'")}

    def objects(self):
        return [dict(id=i,action=a,conditions=json.loads(c),recent=json.loads(r)) for i,a,c,r in
                self.query("SELECT id,action,conditions,recent FROM m13_object WHERE ctx='tareas' AND family='query'")]

    @staticmethod
    def named(conditions):
        """References named by some conditions: (region, number)."""
        pairs = [name[2:].rsplit("#",1) for name in conditions if name.startswith("r.")]
        return [(region,int(ref)) for region,ref in pairs]

    def holds(self, conditions, step):
        """Whether they hold by number, as the engine asks, and whether they hold by content."""
        from micro_cognitive_engine.associative import Meter
        from micro_cognitive_engine.integration import Integration
        ask = lambda c: Integration._holds(c,step,self,Meter(d.LOTS))
        same = (ask({k:v for k,v in conditions.items() if not k.startswith("r.")}) and
                all(region in step.refs and self.refs[step.refs[region]]==self.refs[ref]
                    for region,ref in self.named(conditions)))
        return ask(conditions),same

    # Hooks of the published observer.

    def begin_phase(self, phase, life):
        super().begin_phase(phase,life)
        if self.joint:
            domain,alive,kept = life.domains["A"],self.alive(),self.kept["m13_step"]
            self.cohorts[phase] = [dict(
                o,con_ref=bool(self.named(o["conditions"])),
                huerfana=any(ref not in alive for _,ref in self.named(o["conditions"])),
                viva=any(e in kept for e,*_ in o["recent"]),
                suficiente=enough([ok for e,ok,_ in o["recent"] if e in kept]),renovada=False,perdida=False)
                for o in self.objects() if o["action"] in set(domain.actions)-{domain.close}]

    def decided(self, choice, spent, proposal):
        if self.joint:
            self.refs |= {i:json.loads(c) for i,c in self.query("SELECT id,content FROM m13_ref WHERE ctx='tareas'")}
        super().decided(choice,spent,proposal)
        if not self.joint or self.taught:
            return
        now = self.step(*self.query("""SELECT signals,refs,prefix FROM m13_step WHERE ctx='tareas'
            AND episode IS NULL ORDER BY choice DESC LIMIT 1""")[0])
        if self.row["correcta_vetada"] and self.row["motivo"]=="condition":
            self.veto(choice["integration"],now)
        if self.phase in BACK and self.row["primero"]:
            self.row["objeto"] = self.speech(choice["integration"],now)

    def learned(self, choice, outcome, spent, before):
        super().learned(choice,outcome,spent,before)
        x = self.log[max(self.log)]
        if self.joint and self.phase in BACK and x["local"] is not None:
            for o in self.cohorts[self.phase]:
                if o["action"]==x["action"]:
                    own,same = self.holds(o["conditions"],self.step(*x["exact"]))
                    o["renovada"] |= own
                    o["perdida"] |= same and not own

    # The path of one veto.

    def veto(self, joint, now):
        from micro_cognitive_engine import integration as layer
        from micro_cognitive_engine.associative import Meter
        best, = self.task.correct()
        found,meter = joint["evidence"][best],Meter(d.LOTS)
        path,slots = [name for name,_ in found["path"]],[o["region"] for o in found["opened"]]
        view = lambda s: layer.Integration._view(s,slots,self,meter)
        here = {**view(now),layer.RECENT:True}
        logged = [self.log[e] for e in self.readable(best,now.last)]
        rows = [(frozenset(view(s).items()),x["local"],x["key"],s) for x in logged for s in [self.step(*x["exact"])]]
        if found["object"] is None:
            offers = layer.contrast(here,[r[:3] for r in rows],meter)  # First link only.
            ties = sorted(f"{self.role(k)} {'a favor' if relation=='supports' else 'en contra'}" for k,(g,relation,_)
                          in offers.items() if k!=path[0] and abs(g-offers[path[0]][0])<1e-9)
            pool = rows
            for name in path:
                pool = pool[len(pool)//2:] if name==layer.RECENT else [r for r in pool if (name,here[name]) in r[0]]
        else:
            conditions = next(o["conditions"] for o in self.objects() if o["id"]==found["object"])
            pool,ties = [r for r in rows if self.holds(conditions,r[3])[0]],[]
        hits = sum(ok for _,ok,*_ in pool)
        if len(pool)!=found["support"] or layer.smooth(hits,len(pool))>layer.AGAINST:
            raise RuntimeError("El camino reconstruido no da el veto observado")
        labels = [self.role(name) for name in path]
        self.row.update(
            camino_veto=" > ".join(labels),tipos="+".join(sorted({x.split(".")[0] for x in labels})),
            rasgos="uno" if len(path)==1 else "varios",via="busqueda" if found["object"] is None else "objeto",
            empates=" + ".join(ties) or "sin_empate",vecindad=f"{hits} de {len(pool)}",
            rechazos="+".join(sorted({self.origin(key) for _,ok,key,_ in pool if not ok})))

    def role(self, name):
        """Name of a trait by its part in the world, equal for every seed."""
        domain = self.task.domain
        kind,_,rest = name.partition(".")
        if kind=="p" or rest.startswith("tras"):
            return "prefijo."+("previa" if kind=="p" else "señal_")+rest.split("=")[0]
        if kind=="s":
            return "señal."+{domain.rare:"rara",domain.noise:"ruido",domain.blocked:"bloqueo"}[rest]
        if kind=="r":
            return "referencia."+self.part(rest.split("#")[0])
        if kind=="d":
            region,trait = rest.split(".")
            inside = domain.traits[domain.regions.index(region)].index(trait)
            return "interior."+next((n for n,(i,j,_) in (("decisivo",domain.decisive),("distractor",domain.distractor))
                                     if (domain.regions[i],j)==(region,inside)),"neutro")
        return "reciente"

    def part(self, region):
        domain = self.task.domain
        at = domain.regions.index(region)
        return "decisiva" if at==domain.decisive[0] else "distractora" if at==domain.distractor[0] else "neutra"

    def origin(self, key):
        mine = self.row["clave"]
        return ("misma_condicion" if key==mine else "otro_dominio" if key[0]!=mine[0] else
                "bloqueo" if key[3]=="bloqueo" else "otra_posicion" if key[2]!=mine[2] else "otra_condicion")

    # What keeps the objects of the right action silent when A returns.

    def speech(self, joint, now):
        best, = self.task.correct()
        if joint["evidence"][best]["object"] is not None:
            return "habla"
        alive,kept,found = self.alive(),self.kept["m13_step"],set()
        rows = [(e,self.log[e]["local"],self.step(*self.log[e]["exact"])) for e in sorted(kept)
                if self.log[e]["action"]==best and self.log[e]["local"] is not None]
        for o in self.objects():
            if o["action"]!=best or not self.holds(o["conditions"],now)[1]:
                continue
            orphan = any(ref not in alive for _,ref in self.named(o["conditions"]))
            covered = [(e,ok,s) for e,ok,s in rows if self.holds(o["conditions"],s)[1]]
            recent = [(e,ok) for e,ok,_ in o["recent"]]
            if orphan and any(e in kept for e,_ in recent):
                found.add("huerfana_con_procedencia")
            if orphan:  # What it would remember if equal contents had kept their number.
                recent = [*recent,*((e,ok) for e,ok,_ in covered if e>recent[-1][0])][-KEEP:]
            inside = now.here.items()<=set().union(*(s.here.items() for _,ok,s in covered if ok and s.last==now.last))
            found.add(("referencia_y_" if orphan else "")+"procedencia" if not enough([ok for e,ok in recent if e in kept])
                      else ("referencia_y_" if orphan else "")+"frontera" if not inside else
                      "solo_referencia" if orphan else "sin_explicar")
        order = ("sin_explicar","huerfana_con_procedencia","solo_referencia","frontera","referencia_y_frontera",
                 "procedencia","referencia_y_procedencia")
        return next((x for x in order if x in found),"ninguno_aplicable")


def summary(watch):
    """Only counts, and one line per arrival whose right action was vetoed."""
    free = [r for r in watch.rows if not r["ensenanza"]]
    vetoed,arrivals = [r for r in free if "camino_veto" in r],{}
    for r in vetoed:
        arrivals.setdefault((r["fase"],r["tarea"],r["paso"]),[]).append(r)
    errors = [r for r in vetoed if not r["bien"]]
    once = [g[0] for g in arrivals.values()]
    label = [r for r in errors if r["etiqueta"]=="operacion"]
    first = {(r["fase"],r["tarea"],r["paso"]):r for r in reversed(label)}
    views = lambda rows: {name:d.tally(rows,*fields) for name,fields in dict(
        tipos=("rasgos","tipos"),camino=("rasgos","camino_veto"),paso=("paso","tipos"),via=("via","empates"),
        rechazos=("paso","rechazos"),vecindad=("vecindad",)).items()}
    objects = lambda phase,*fields: d.tally(watch.cohorts.get(phase,()),*fields)
    return dict(
        cuentas=dict(
            vetos=dict(errores=len(errors),operacion=len(label),llegadas=len(once),llegadas_operacion=len(first),
                       correcta_ejecutada=len(vetoed)-len(errors)),
            errores_operacion=views(label),llegadas_operacion=views(list(first.values())),
            errores_todos=views(errors),
            objetos_al_empezar={p:objects(p,"con_ref","huerfana","viva","suficiente") for p in watch.cohorts},
            objetos_en_la_vuelta={p:objects(p,"huerfana","renovada","perdida") for p in BACK if watch.joint},
            decisiones_en_la_vuelta=d.tally([r for r in free if "objeto" in r],"fase","objeto","bien")),
        llegadas=[dict(fase=p,tarea=t,paso=s,errores=sum(not r["bien"] for r in g),
                       operacion=sum(r.get("etiqueta")=="operacion" for r in g),
                       caminos=sorted({r["camino_veto"] for r in g}),vecindad=sorted({r["vecindad"] for r in g}),
                       rechazos=sorted({r["rechazos"] for r in g}),empates=sorted({r["empates"] for r in g})) for (p,t,s),g in arrivals.items()])


def main():
    parser = argparse.ArgumentParser(description="Detalle de vetos y referencias, solo de lectura")
    parser.add_argument("--ensayo",action="store_true",help="semilla de depuración, no guarda nada")
    parser.add_argument("--vida",action="store_true",help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.vida:
        d.Watch = Detail
        life = d.observe_life(json.loads(sys.stdin.read()))
        print(json.dumps(dict(life,detalle=summary(Detail.last_one)),ensure_ascii=False))
        return 0
    if not args.ensayo and OUTPUT.exists():
        parser.error("detail.json ya existe y no se sobrescribe")
    pilot,details = d.load_pilot(),{}

    def launch(config, seed, engine):
        """As `diagnose.launch`, with this file as the child."""
        with tempfile.TemporaryDirectory(prefix="vida_") as folder:
            env = {k:v for k,v in os.environ.items() if not k.startswith("PYTHON")}
            env.update(PYTHONHASHSEED="0",PYTHONDONTWRITEBYTECODE="1",PYTHONUTF8="1")
            order = json.dumps(dict(config=config,seed=seed,engine=engine,folder=folder))
            done = subprocess.run([sys.executable,"-s","-P",str(HERE/"detail.py"),"--vida"],input=order,cwd=folder,
                                  env=env,capture_output=True,text=True,encoding="utf-8",timeout=1800)
            if done.returncode:
                raise RuntimeError(f"{config}, semilla {seed}:\n{done.stderr[-3000:]}")
            life = json.loads(done.stdout)
            details[config,seed] = life.pop("detalle")
            return life
    d.launch = launch
    if args.ensayo:
        d.measure(pilot,(pilot.DEBUG,),pilot.launch)
        print(json.dumps(details["integrado",pilot.DEBUG],ensure_ascii=False,indent=1))
        return 0
    published = json.loads(pilot.RESULTS.read_text(encoding="utf-8"))
    known = {(l["configuracion"],l["semilla"]):l for l in published["vidas"]}
    result = d.measure(pilot,pilot.RESERVED,lambda config,seed,_: known[config,seed])
    result["verificacion"].update(datos=d.normal_hash(pilot.RESULTS),diagnose=d.normal_hash(HERE/"diagnose.py"))
    if published["instrumento"]!={n:d.normal_hash(d.SOURCE/n) for n in published["instrumento"]}:
        raise RuntimeError("El instrumento original no es el publicado")
    if result!=json.loads(d.RESULTS.read_text(encoding="utf-8")):
        raise RuntimeError("No se reproduce results.json")
    mine = {s:details["integrado",s] for s in pilot.RESERVED}
    counts = d.total([x["cuentas"] for x in mine.values()])
    totals = result["totales"]["integrado"]
    leaves = lambda x: sum(map(leaves,x.values())) if isinstance(x,dict) else x
    for a,b in ((counts["vetos"]["errores"],leaves(totals["errores"]["vetadas"])),
                (counts["vetos"]["operacion"],leaves(totals["errores"]["por_etiqueta"]["operacion"])),
                *((leaves(counts["objetos_al_empezar"][p]),x["objetos_A"]) for p,x in totals["perdida"]["al_empezar"].items())):
        if a!=b:
            raise RuntimeError(f"Recuento distinto del publicado: {a}, {b}")
    output = dict(verificacion=dict(results_json_reproducido=True,results=d.normal_hash(d.RESULTS),
                                    detail=d.normal_hash(HERE/"detail.py"),**result["verificacion"]),
                  totales=counts,semillas=[dict(semilla=s,**x) for s,x in mine.items()])
    with OUTPUT.open("x",encoding="utf-8",newline="\n") as file:
        json.dump(output,file,ensure_ascii=False,indent=1)
    print(json.dumps(dict(verificacion=output["verificacion"],totales=counts),ensure_ascii=False,indent=1))
    return 0


if __name__=="__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
