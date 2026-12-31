"""Could the instrument notice an advantage at all? Debug seed only, nothing is measured here.

Run with: py -3.12 experiments/plasticity/sensitivity.py
"""
from collections import defaultdict

import pilot as p

GRADES = (1,*p.GRADES)


def main():
    rows,looks = [],defaultdict(list)
    for relation in p.RELATIONS:
        for density in p.DENSITIES:
            for i in range(p.REPLICAS):
                world = p.World(p.DEBUG,relation,density,i)
                mind = p.rc.Mind("sin_sueno",p.rc.Log(p.ip.Form("explicita",p.DEBUG)))
                p.acquire(mind,world.episodes)
                motor,n = p.Motor(mind),world.n
                for x in world.problems:
                    if x.kind not in p.World.PRINCIPAL:
                        continue
                    for name,route in (("S",(n["S"],)),("h",(n["S"],n["p"],n["h"]))):
                        links = [v for v in motor.look(x.signals,route).links if v[0]!=n["d1"]]
                        looks[name].append(any(abs(w-v)>1e-9 for _,w,v in links))
                    walks = {g:motor.search(x.signals,n["S"],x.goal,grade=g) for g in GRADES}
                    need = {g:s[-1]["exp"] if s[-1]["acepta"] else None for g,s in walks.items()}
                    trace = {g:[(s["trabajo"],s["enlaces"],s["profundidad"]) for s in v if s["exp"]<=p.MAIN]
                             for g,v in walks.items()}
                    rows.append((relation,density,x.kind,need,{g:trace[g]!=trace[1] for g in GRADES}))
                for db in p.databases(mind):
                    db.close()
    for name,v in looks.items():
        print(f"contexto cambia algun enlace periferico en {name}: {sum(v)}/{len(v)}")
    for g in GRADES:
        print(f"lambda {g}: recorrido distinto de B con {p.MAIN} expansiones {sum(r[4][g] for r in rows)}/{len(rows)}")
    print("resueltos con 8 / con 16 y minimo de expansiones, por lambda",GRADES)
    for density in p.DENSITIES:
        for kind in p.World.PRINCIPAL:
            mine = [r[3] for r in rows if r[1]==density and r[2]==kind]
            cells = []
            for g in GRADES:
                found = [m[g] for m in mine if m[g]]
                cells.append(f"{sum(f<=8 for f in found)}/{len(found)} min {min(found,default='-')}")
            print(density,kind,len(mine),cells)


if __name__=="__main__":
    main()
