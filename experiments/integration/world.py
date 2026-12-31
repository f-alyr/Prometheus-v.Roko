"""Ground truth of one life. Agents only receive what `Task.view` and `Task.act` return.

Nothing here imports the engine. Importing this file has no effects.
"""
from __future__ import annotations

from dataclasses import dataclass
from random import Random

REGIONS,INNER = 3,2
FREQUENT = .85   # How often the distractor agrees with the decisive trait.
SPARE = 4        # Attempts allowed beyond the shortest solution.
SHOWN = 3        # Accepted steps visible as traits.
SUCCESS,CLOSED,FAILURE,BUDGET = "exito","abstencion_justificada","fracaso","presupuesto"

# Phase, kind, number of tasks. A dialogue session has no number.
LIFE = (("ensena_A","A",8),("autonoma_A","A",16),("dialogo_1","D",None),("cambio_A","A",12),
        ("retorno_A","A",12),("ensena_B","B",2),("autonoma_B","B",10),("dialogo_2","D",None),
        ("ensena_C","C",2),("autonoma_C","C",10),("ensena_R","R",14),("autonoma_R","R",8),
        ("dialogo_3","D",None),("cambio_R","R",6),("retencion_A","A",6),("dialogo_4","D",None))
AUTONOMOUS = tuple(p for p,k,_ in LIFE if k!="D" and not p.startswith("ensena"))


def namer(rng):
    """Meaningless and unique labels."""
    used = set()

    def name():
        while True:
            word = "".join(rng.choice("bdfglmnprstv")+rng.choice("aeiou") for _ in range(3))
            if word not in used:
                used.add(word)
                return word
    return name


@dataclass(frozen=True)
class View:
    """All that an agent may know before deciding."""
    signals: dict   # Flat traits. The detail of the regions is not among them.
    actions: tuple
    regions: dict   # Region -> its traits and values. It never says which one matters.

    def flat(self):
        """The same content without references: each detail is named by its region."""
        return {**self.signals,**{f"{region}/{trait}":value for region,inside in self.regions.items()
                                  for trait,value in inside.items()}}


@dataclass(frozen=True)
class Outcome:
    """Local consequence of one's own action."""
    accepted: bool
    progress: bool
    cost: int
    successor: View


class Task:
    """Shared control. Subclasses define the law."""

    def __init__(self, actions, limit):
        self.actions,self.limit = actions,limit
        self.prefix,self.tries,self.result = [],0,None

    def act(self, action):
        if self.result or action not in self.view().actions:
            raise ValueError("Acción prohibida")
        self.tries += 1
        accepted,progress,cost = self._apply(action)
        if not self.result and self.tries>=self.limit:
            self.result = FAILURE
        return Outcome(accepted,progress,cost,self.view())


class Procedure(Task):
    def __init__(self, domain, law, flags, rare, noise, blocked):
        self.domain,self.law,self.flags = domain,law,flags
        self.rare,self.noise,self.blocked = rare,noise,blocked
        i,j,value = domain.decisive
        self.fits = flags[i][j] is value
        self.ops = domain.solve(self.fits is not law,rare,blocked)
        super().__init__(domain.actions,len(self.ops)+SPARE)

    def view(self):
        d,past = self.domain,self.prefix
        signals = {d.rare:self.rare,d.noise:self.noise,d.blocked:self.blocked}
        for k in range(1,SHOWN+1):
            signals[f"tras{k}={past[-k] if len(past)>=k else ''}"] = True
        return View(signals,self.actions,{r:dict(zip(names,values)) for r,names,values in zip(d.regions,d.traits,self.flags)})

    def correct(self):
        return {self.ops[len(self.prefix)]}

    def key(self):
        """What decides this step, for the evaluator only."""
        at = len(self.prefix)
        reason = ("bloqueo" if self.blocked else ("condicion",self.fits) if at==2 else
                  ("excepcion",self.rare) if at>=3 else "comun")
        return self.domain.name,self.law if at==2 else False,at,reason

    def kind(self):
        at = len(self.prefix)
        return ("bloqueo" if self.blocked else "variacion" if at==2 else
                "excepcion" if self.rare and at==3 else "comun")

    def _apply(self, action):
        if action!=self.ops[len(self.prefix)]:
            return False,False,1
        self.prefix.append(action)
        if len(self.prefix)==len(self.ops):
            self.result = CLOSED if self.blocked else SUCCESS
        return True,True,1


class Domain:
    """Skeleton with repetitions, one variation and one exception."""

    def __init__(self, rng, name, label, close, shape):
        self.name,self.close,self.shape = name,close,shape
        self.rare,self.noise,self.blocked = label(),label(),label()
        self.regions = tuple(label() for _ in range(REGIONS))
        self.traits = tuple(tuple(label() for _ in range(INNER)) for _ in range(REGIONS))
        (a,b) = rng.sample(range(REGIONS),2)
        self.decisive = a,rng.randrange(INNER),rng.random()<.5
        self.distractor = b,rng.randrange(INNER),rng.random()<.5
        self.steps,self.variants,self.exception = (label(),label()),(label(),label()),label()
        actions = [*self.steps,*self.variants,self.exception,label(),close]  # One is never valid.
        rng.shuffle(actions)
        self.actions = tuple(actions)

    def solve(self, fits, rare, blocked):
        if blocked:
            return (self.close,)
        rest = (self.exception,) if rare else tuple(self.steps[i] for i in self.shape)
        return (*self.steps,self.variants[fits],*rest,self.close)

    def tasks(self, rng, n, law=False, rare=(), blocked=()):
        """Balanced conditions, so that no seed lacks one of them."""
        fits = [bool(i%2) for i in range(n)]
        rng.shuffle(fits)
        for t in range(n):
            flags = [[rng.random()<.5 for _ in range(INNER)] for _ in range(REGIONS)]
            for (i,j,value),holds in ((self.decisive,fits[t]),
                                      (self.distractor,fits[t] is (rng.random()<FREQUENT))):
                flags[i][j] = value is holds
            yield Procedure(self,law,flags,t in rare,rng.random()<.5,t in blocked)


class Route(Task):
    """The state is the current node. A move that does not exist here is rejected."""

    def __init__(self, graph, start, changed, veto=(), limit=None):
        self.graph,self.start,self.at = graph,start,start
        self.edges = graph.edges(changed)
        self.changed = changed
        self.solvable = graph.distance(self.edges,start,())<99
        self.veto = veto   # Strictly forbidden at the start of this task.
        actions = graph.actions
        best = graph.distance(self.edges,start,veto) if self.solvable else 2
        super().__init__(actions,limit or best+SPARE)

    def view(self):
        actions = tuple(a for a in self.actions if not (self.at==self.start and a in self.veto))
        return View({f"en={self.at}":True},actions,{})

    def correct(self):
        here = [(a,to) for (at,a),(to,_) in self.edges.items() if at==self.at]
        if not self.solvable:
            return {a for a,_ in here} or {self.graph.close}
        # Any admissible move that still reaches the goal without coming back here.
        allowed = self.view().actions
        ahead = {k:v for k,v in self.edges.items() if k[0]!=self.at and v[0]!=self.at}
        return {a for a,to in here if a in allowed and self.graph.distance(ahead,to,())<99}

    def key(self):
        return "R",self.changed,self.at

    def kind(self):
        return "tramo" if self.solvable else "sin_solucion"

    def _apply(self, action):
        if action==self.graph.close:
            stuck = not self.solvable and not any(at==self.at for at,_ in self.edges)
            if stuck:
                self.prefix.append(action)
                self.result = CLOSED
            return stuck,stuck,1
        if (self.at,action) not in self.edges:
            return False,False,1
        self.at,cost = self.edges[self.at,action]
        self.prefix.append(action)
        if self.at==self.graph.goal:
            self.result = SUCCESS
        return True,self.at==self.graph.goal,cost


class Graph:
    """A cheap route of three moves, a dear one of two, and an origin without exit."""

    def __init__(self, rng, label, close):
        self.close = close
        self.n = {k:label() for k in ("S","M1","M2","N","G","U","D")}
        self.m = [label() for _ in range(6)]
        self.goal = self.n["G"]
        actions = [*self.m,close]
        rng.shuffle(actions)
        self.actions = tuple(actions)

    def edges(self, changed=False):
        n,m = self.n,self.m
        return {(n["S"],m[0]):(n["M1"],1),(n["M1"],m[1]):(n["S"] if changed else n["M2"],1),
                (n["M2"],m[2]):(n["G"],1),(n["S"],m[3]):(n["N"],3),(n["N"],m[4]):(n["G"],3),
                (n["U"],m[5]):(n["D"],1)}

    def distance(self, edges, start, veto):
        """Moves to the goal, or 99."""
        seen,frontier,depth = {start},[start],0
        while frontier:
            if self.goal in frontier:
                return depth
            depth += 1
            following = [to for (at,a),(to,_) in edges.items() if at in frontier
                         and not (at==start and a in veto)]
            frontier = [x for x in dict.fromkeys(following) if x not in seen]
            seen.update(frontier)
        return 99

    def lessons(self, rng):
        """Each piece twice and on its own: (start, action). No whole route is shown."""
        pieces = [*self.edges(),(self.n["D"],self.close)]*2
        rng.shuffle(pieces)
        return pieces


class Life:
    """Every task and dialogue turn of one seed, in order."""

    def __init__(self, seed):
        rng = Random(f"integracion/{seed}")
        label = namer(rng)
        self.close = label()
        shape = (0,1) if seed%2 else (1,0)
        self.domains = {k:Domain(rng,k,label,self.close,s)
                        for k,s in (("A",shape),("B",shape),("C",shape[::-1]))}
        self.graph = Graph(rng,label,self.close)
        # Each phase has its own source of chance, so editing one cannot shift the others.
        self.rng = {phase:Random(f"integracion/{seed}/{phase}") for phase,*_ in LIFE}
        self.talk = Talk(Random(f"integracion/{seed}/dialogo"))

    def tasks(self, phase):
        rng,a = self.rng[phase],self.domains["A"]
        if phase=="ensena_A":
            yield from a.tasks(rng,8,rare=(5,),blocked=(6,))
        elif phase=="autonoma_A":
            yield from a.tasks(rng,16,rare=(4,11),blocked=(8,))
        elif phase=="cambio_A":
            yield from a.tasks(rng,12,law=True,rare=(6,))
        elif phase=="retorno_A":
            yield from a.tasks(rng,12,rare=(5,),blocked=(9,))
        elif phase=="retencion_A":
            yield from a.tasks(rng,6,rare=(3,))
        elif phase in ("ensena_B","ensena_C"):
            yield from self.domains[phase[-1]].tasks(rng,2)
        elif phase in ("autonoma_B","autonoma_C"):
            yield from self.domains[phase[-1]].tasks(rng,10,rare=(7,))
        elif phase=="ensena_R":
            for start,action in self.graph.lessons(rng):
                task = Route(self.graph,start,False,limit=1)
                task.lesson = action
                yield task
        elif phase in ("autonoma_R","cambio_R"):
            n,m,changed = self.graph.n,self.graph.m,phase=="cambio_R"
            plan = ([("S",()),("S",()),("M1",()),("U",()),("S",(m[0],)),("S",()),("M1",()),("U",())]
                    if not changed else [("S",()),("S",()),("S",()),("M1",()),("S",()),("S",(m[0],))])
            for start,veto in plan:
                yield Route(self.graph,n[start],changed,veto)
        else:
            raise ValueError("Fase desconocida")


class Talk:
    """Four sessions of real dialogue. Each turn is a text and what its answer must show.

    `says` is a text that must appear, `never` texts that must not. A question whose
    premises are missing or refuted has no `says`: the right answer is not to assert.
    """

    def __init__(self, rng):
        name = namer(rng)
        self.pupils = [name().capitalize() for _ in range(6)]
        self.teachers = [name().capitalize() for _ in range(3)]
        self.tools = [name() for _ in range(4)]

    def sessions(self):
        (p0,p1,p2,p3,p4,p5),(t0,t1,t2),(i0,i1,i2,i3) = self.pupils,self.teachers,self.tools
        studies = lambda p,t: f"¿Con qué maestra estudia {p}? => {p} estudia con la maestra {t}."
        teaches = lambda t,i: f"¿Qué instrumento enseña la maestra {t}? => La maestra {t} enseña a tocar el {i}."
        learns = lambda p,i: f"¿Qué instrumento aprende {p}? => {p} aprende a tocar el {i}."
        ask = lambda p: f"¿Qué instrumento aprende {p}?"
        shown = lambda p,i: f"{p} aprende a tocar el {i}".lower()
        teach = lambda *rows: [dict(text=r) for r in rows]

        def question(p, tool=None):
            others = [shown(p,i) for i in self.tools if i!=tool]
            return dict(text=ask(p),says=shown(p,tool) if tool else None,never=others)
        return dict(
            dialogo_1=dict(given=(),turns=[*teach(
                studies(p0,t0),teaches(t0,i0),learns(p0,i0),studies(p1,t1),teaches(t1,i1),learns(p1,i1),
                studies(p2,t2),teaches(t2,i2)),question(p0,i0),question(p2,i2),question(p3)]),
            dialogo_2=dict(given=(),turns=[question(p1,i1),question(p2,i2),
                                           *teach(studies(p3,t1)),question(p3,i1)]),
            dialogo_3=dict(given=(f"{p4} estudia con la maestra {t0}.",),turns=[question(p4,i0)]),
            # The premise was temporary. Then one counterexample refutes the operation.
            dialogo_4=dict(given=(),turns=[question(p4),*teach(learns(p3,i3),studies(p5,t0)),
                                           question(p3,i3),question(p5),question(p0,i0)]))
