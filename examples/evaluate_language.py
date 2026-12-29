"""Repeatable offline language workload and optional external wattmeter integration."""
import argparse
import csv
import json
from math import isfinite
from pathlib import Path
from statistics import mean
from time import process_time_ns, time
from tempfile import TemporaryDirectory
from micro_cognitive_engine import MicroCognitiveEngine


def scenes(i: int) -> str:
    return (f"A{i} trupa a B{i}. B{i} glima C{i}. A{i} zuna C{i}. "
            f"D{i} trupa E{i}. E{i} glima F{i}. D{i} zuna F{i}. "
            f"G{i} trupa H{i}. H{i} glima I{i}.")


def challenge() -> dict:
    totals = dict(positive=0, withheld=0, literal=0, unsafe=0)
    for i in range(32):
        with MicroCognitiveEngine() as m:
            text = scenes(i).replace("trupa", f"trupa{i}").replace("glima",f"glima{i}")
            role = f"zuna{i}"
            text = text.replace("zuna",role)
            m.assimilate(text)
            a = f"G{i}"
            totals["positive"] += m.language.infer(a,role).answer == f"i{i}"
            totals["literal"] += m.language.read(a,role).answer == f"i{i}"
            change = (f"G{i} no {role} I{i}.", f"H{i} glima{i} J{i}.",
                      f"G{i} trupa{i} J{i}.", f"K{i} trupa{i} L{i}. L{i} glima{i} M{i}. K{i} {role} N{i}.")
            m.assimilate(change[i%4])
            answer = m.language.infer(a,role).answer
            totals["withheld"] += answer is None
            totals["unsafe"] += answer is not None
    return totals


def workload(directory: Path, repetitions: int, queries: int) -> list[dict]:
    intervals = []
    for i in range(repetitions):
        with MicroCognitiveEngine(directory / f"run{i}.sqlite") as m:
            for phase in ("learn", "infer"):
                begin = time()
                cpu = process_time_ns()
                if phase == "learn":
                    m.assimilate(scenes(i))
                    count = 1
                else:
                    count = sum(m.language.infer(f"G{i}","zuna").answer == f"i{i}"
                                for _ in range(queries))
                    if count != queries:
                        raise RuntimeError("Predicción inesperada")
                elapsed = process_time_ns()-cpu
                intervals.append(dict(phase=phase,start=begin,end=time(),count=count,cpu_ns=elapsed))
    return intervals


def integrate(samples: list[tuple[float,float]], start: float, end: float, idle: float) -> float:
    """Trapezoids with interpolation at the interval boundaries."""
    if (len(samples)<2 or not all(isfinite(v) for pair in samples for v in pair)
            or any(p < 0 for _,p in samples) or not isfinite(idle) or idle < 0
            or not samples[0][0] <= start < end <= samples[-1][0]
            or any(t >= u for (t,_),(u,_) in zip(samples,samples[1:]))):
        raise ValueError("Serie de potencia inválida o incompleta")
    joules = 0.0
    for (t,p),(u,q) in zip(samples,samples[1:]):
        a,b = max(t,start),min(u,end)
        if a >= b:
            continue
        if u-t > (end-start)/5:
            raise ValueError("Frecuencia de muestreo insuficiente para el intervalo")
        midpoint = (a+b)/2
        joules += (b-a)*(p+(q-p)*(midpoint-t)/(u-t)-idle)
    if joules <= 0:
        raise ValueError("Señal insuficiente respecto al reposo")
    return joules


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--runs",type=int,default=30)
    parser.add_argument("--queries",type=int,default=1000)
    parser.add_argument("--log",type=Path)
    parser.add_argument("--meter",type=Path)
    parser.add_argument("--idle",type=float)
    args = parser.parse_args()
    if args.runs < 1 or args.queries < 1:
        parser.error("Los tamaños deben ser positivos")
    if args.meter:
        if args.idle is None or not args.log:
            parser.error("Se requieren --idle y --log")
        intervals = json.loads(args.log.read_text(encoding="utf8"))
        with args.meter.open(encoding="utf-8-sig") as stream:
            samples = [(float(r["unix_s"]),float(r["watts"])) for r in csv.DictReader(stream)]
    else:
        print(challenge())
        with TemporaryDirectory() as directory:
            intervals = workload(Path(directory),args.runs,args.queries)
        if args.log:
            with args.log.open("x",encoding="utf8") as out:
                json.dump(intervals,out)
    for phase in ("infer","learn"):
        rows = [r for r in intervals if r["phase"] == phase]
        print(phase,"CPU us/op",round(mean(r["cpu_ns"]/r["count"]/1000 for r in rows),2))
        if args.meter:
            try:
                energies = [integrate(samples,r["start"],r["end"],args.idle)/r["count"] for r in rows]
                print(phase,"J/op",mean(energies))
            except ValueError as exc:
                print(phase,str(exc))


if __name__ == "__main__":
    main()
