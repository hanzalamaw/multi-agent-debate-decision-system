"""Next-step planner: BFS, UCS, Greedy, A* over milestone sets with standard/express modes."""
import heapq, time
from collections import deque
NAMES = {"Career": ["Define target role", "Interview 3 people in the role", "Build a 3-month runway", "Update CV and portfolio", "Commit: {o}", "30-day review"],
         "Study": ["Clarify learning goal", "Talk to 3 alumni", "Secure funding / fees plan", "Prepare application", "Commit: {o}", "First-term review"],
         "Relocation": ["List non-negotiables", "Visit / video-tour the place", "Save relocation fund", "Sort housing and paperwork", "Commit: {o}", "90-day settle-in review"],
         "Financial": ["Audit income and debts", "Consult one trusted advisor", "Set aside safety buffer", "Draft the allocation plan", "Commit: {o}", "Quarterly review"],
         "Personal": ["Write down what matters", "Talk it through with someone close", "Plan emotional / practical support", "Set a trial period", "Commit: {o}", "Check-in after 30 days"]}
RAW = [(4, 0, 3, [], 1), (7, 0, 2, [0], 1), (30, 5, 4, [0], 0), (10, 1, 5, [1], 1), (14, 3, 7, [3, 2], 1), (30, 0, 2, [4], 1)]
MODES = [("standard", 1.0, 1.0), ("express", .5, 1.8)]
def plan_for(cat, option, wt=.4, wm=.3, we=.3):
    ms = []
    for i, (name, (d, m, e, pre, man)) in enumerate(zip(NAMES.get(cat, NAMES["Personal"]), RAW)):
        ms.append({"id": i, "name": name.format(o=option), "pre": pre, "mandatory": bool(man),
                   "modes": [(mn, wt * d * td / 7 + wm * m * tm + we * e / 2, round(d * td, 1), round(m * tm, 2)) for mn, td, tm in MODES]})
    return ms
def h1(ms, done): return sum(min(c for _, c, *_ in m["modes"]) for m in ms if m["mandatory"] and m["id"] not in done)
def h2(ms, done):
    need = set()
    def add(i):
        if i in done or i in need: return
        need.add(i); [add(p) for p in ms[i]["pre"]]
    for m in ms:
        if m["mandatory"]: add(m["id"])
    memo = {}
    def lp(i):
        if i not in memo: memo[i] = min(c for _, c, *_ in ms[i]["modes"]) + max([lp(p) for p in ms[i]["pre"] if p in need] or [0])
        return memo[i]
    return max([lp(i) for i in need] or [0])
HEUR = {"h1": h1, "h2": h2, "max": lambda ms, d: max(h1(ms, d), h2(ms, d))}
def search(ms, algo="astar", heur="max", cap=200000):
    H = HEUR[heur]; goal = {m["id"] for m in ms if m["mandatory"]}; t0 = time.perf_counter()
    def succ(done):
        for m in ms:
            if m["id"] not in done and all(p in done for p in m["pre"]):
                for mn, c, d, mo in m["modes"]: yield m["id"], mn, c, d, mo
    start = frozenset(); exp = 0; best = {start: 0.0}; tie = 0
    if algo == "bfs":
        q = deque([(start, [], 0.0)])
        while q and exp < cap:
            s, path, g = q.popleft(); exp += 1
            if goal <= s: break
            for i, mn, c, d, mo in succ(s): q.append((s | {i}, path + [(i, mn, c, d, mo)], g + c))
        else: s = None
    else:
        pr = lambda g, s: g + H(ms, s) if algo == "astar" else (H(ms, s) if algo == "greedy" else g)
        pq = [(pr(0, start), 0, start, [], 0.0)]; s = None
        while pq and exp < cap:
            _, _, s, path, g = heapq.heappop(pq)
            if g > best.get(s, 1e18) + 1e-12: continue
            exp += 1
            if goal <= s: break
            for i, mn, c, d, mo in succ(s):
                ns = s | {i}; ng = g + c
                if ng < best.get(ns, 1e18) - 1e-12 or algo == "greedy" and ns not in best:
                    best[ns] = ng; tie += 1; heapq.heappush(pq, (pr(ng, ns), tie, ns, path + [(i, mn, c, d, mo)], ng))
        else: s = None
    ok = s is not None and goal <= s
    return {"algo": algo, "heuristic": heur if algo in ("astar", "greedy") else "-", "expanded": exp, "solved": ok,
            "cost": round(g, 4) if ok else None, "ms": round((time.perf_counter() - t0) * 1000, 3),
            "path": [{"step": ms[i]["name"], "mode": mn, "cost": round(c, 3), "days": d, "money": mo} for i, mn, c, d, mo in path] if ok else []}
