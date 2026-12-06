"""Reply-assignment CSP: variable i = whom agent i replies to. Four solvers, all from scratch."""
import random, time
class Cut(Exception): pass
class Stats:
    def __init__(s): s.bt = 0; s.checks = 0
class CSP:
    def __init__(s, n, dist, echo=(), da=None, target=None, maxin=2):
        s.n, s.dist, s.maxin = n, dist, maxin; s.echo = {frozenset(p) for p in echo}
        s.dom = {i: [j for j in range(n) if j != i and frozenset((i, j)) not in s.echo] for i in range(n)}
        if da is not None and target is not None: s.dom[da] = [target] if target in s.dom[da] else []
    def ok(s, i, v, a, st):
        st.checks += 1
        if sum(1 for x in a.values() if x == v) >= s.maxin: return False
        if a.get(v) == i or frozenset((i, v)) in s.echo: return False
        got = set(a.values()) | {v}
        return len([j for j in range(s.n) if j not in got]) <= s.n - len(a) - 1   # everyone must receive >=1
    def score(s, a): return sum(s.dist[i][v] for i, v in a.items())
    def conflicts(s, a):
        c = 0; cnt = [0] * s.n
        for i, v in a.items():
            cnt[v] += 1
            if a[v] == i: c += 1
            if frozenset((i, v)) in s.echo: c += 1
        return c + sum(max(0, x - s.maxin) for x in cnt) + sum(1 for x in cnt if x == 0)
def plain(csp, st, cap):
    a = {}
    def rec(i):
        if i == csp.n: return True
        for v in csp.dom[i]:
            if csp.ok(i, v, a, st):
                a[i] = v
                if rec(i + 1): return True
                del a[i]
        st.bt += 1
        if st.bt > cap: raise Cut
        return False
    return dict(a) if rec(0) else None
def mrv_fc(csp, st, cap, dom0=None):
    a = {}; deg = lambda x: sum(1 for p in csp.echo if x in p)
    def rec(dom):
        if len(a) == csp.n: return True
        un = [x for x in range(csp.n) if x not in a]
        i = min(un, key=lambda x: (len(dom[x]), -deg(x)))
        def lcv(v):
            c = 1 if i in dom[v] else 0
            if sum(1 for x in a.values() if x == v) + 1 >= csp.maxin: c += sum(1 for w in un if w != i and v in dom[w])
            return (c, -csp.dist[i][v])
        for v in sorted(dom[i], key=lcv):
            if not csp.ok(i, v, a, st): continue
            nd = {w: list(d) for w, d in dom.items()}; a[i] = v; dead = False
            for w in un:
                if w == i: continue
                if sum(1 for x in a.values() if x == v) >= csp.maxin and v in nd[w]: nd[w].remove(v)
                if w == v and i in nd[w]: nd[w].remove(i)
                if not nd[w]: dead = True
            recv = set(a.values())
            if not dead and any(j not in recv and not any(j in nd[w] for w in un if w != i) for j in range(csp.n)): dead = True
            if not dead and rec(nd): return True
            del a[i]
        st.bt += 1
        if st.bt > cap: raise Cut
        return False
    return dict(a) if rec({i: list(d) for i, d in (dom0 or csp.dom).items()}) else None
def ac3(csp, st):
    dom = {i: list(d) for i, d in csp.dom.items()}
    allowed = lambda i, a, j, b: a != b and not (a == j and b == i)
    q = [(i, j) for i in range(csp.n) for j in range(csp.n) if i != j]
    while q:
        i, j = q.pop(0); rem = []
        for a in dom[i]:
            st.checks += len(dom[j])
            if not any(allowed(i, a, j, b) for b in dom[j]): rem.append(a)
        if rem:
            for a in rem: dom[i].remove(a)
            if not dom[i]: return None
            q += [(k, i) for k in range(csp.n) if k not in (i, j)]
    return dom
def min_conflicts(csp, st, rng, steps=4000):
    a = {i: rng.choice(csp.dom[i]) if csp.dom[i] else (i + 1) % csp.n for i in range(csp.n)}
    if any(not csp.dom[i] for i in range(csp.n)): return None
    for _ in range(steps):
        if csp.conflicts(a) == 0: return a
        bad = [i for i in a if a[a[i]] == i or frozenset((i, a[i])) in csp.echo or list(a.values()).count(a[i]) > csp.maxin
               or list(a.values()).count(i) == 0] or list(a)
        i = rng.choice(bad); best = []; bc = 10**9
        for v in csp.dom[i]:
            st.checks += 1; old = a[i]; a[i] = v; c = csp.conflicts(a); a[i] = old
            if c < bc: bc, best = c, [v]
            elif c == bc: best.append(v)
        a[i] = rng.choice(best); st.bt += 1
    return a if csp.conflicts(a) == 0 else None
METHODS = ["backtracking", "mrv_fc", "mrv_fc_ac3", "min_conflicts"]
def solve(csp, method="mrv_fc_ac3", seed=0, cap=60000):
    st = Stats(); t0 = time.perf_counter(); sol = None; note = "ok"
    try:
        if method == "backtracking": sol = plain(csp, st, cap)
        elif method == "mrv_fc": sol = mrv_fc(csp, st, cap)
        elif method == "mrv_fc_ac3":
            d = ac3(csp, st); sol = mrv_fc(csp, st, cap, d) if d else None
        else: sol = min_conflicts(csp, st, random.Random(seed))
    except Cut: note = "cutoff"
    if sol is None and note == "ok": note = "no solution"
    return {"method": method, "assignment": sol, "backtracks": st.bt, "checks": st.checks,
            "ms": round((time.perf_counter() - t0) * 1000, 3), "soft_score": round(csp.score(sol), 3) if sol else None,
            "status": note, "solved": sol is not None}
