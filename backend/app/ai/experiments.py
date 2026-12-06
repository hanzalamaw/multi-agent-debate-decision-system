import random, time
from . import ml, csp as C, adversarial as ADV, bayes as B, search as S
def e1(): 
    r = ml.evaluate(); return [{"model": k, **{x: v for x, v in d.items() if x != "confusion"}} for k, d in r.items()], {k: d["confusion"] for k, d in r.items()}
def e2():
    rows = []; rng = random.Random(3)
    for n in (8, 12, 16, 24):
        D = [[rng.random() * 3 for _ in range(n)] for _ in range(n)]; echo = [(i, i + 1) for i in range(0, n - 1, 4)]
        p = C.CSP(n, D, echo, da=n - 1, target=0)
        for m in C.METHODS: r = C.solve(p, m, 1); rows.append({"n": n, **{x: r[x] for x in r if x != "assignment"}})
    r = C.solve(C.CSP(2, [[0, 1], [1, 0]]), "mrv_fc_ac3"); rows.append({"n": "2 (over-constrained)", **{x: r[x] for x in r if x != "assignment"}})
    return rows
def e3():
    t = ADV.self_test(); rows = [t]; S_ = [[.7, .5, .6, .4, .8], [.5, .7, .5, .8, .5], [.4, .4, .9, .6, .4]]
    r = ADV.stress(S_, [.2] * 5); rows += [{"algo": k, **{x: v for x, v in r[k].items()}} for k in ("minimax", "alphabeta", "expectimax", "maximin")]
    return rows
def e4():
    bn = B.BN(); ev = {"SocialSupport": 2, "FinancialReadiness": 1, "RiskExposure": 0, "OpportunityQuality": 2}; ex = bn.enumerate("Success", ev)[0]; rows = []
    for n in (100, 1000, 10000):
        errs = []; t0 = time.perf_counter()
        for s in range(10): errs.append(abs(bn.lw("Success", ev, n, s)[0] - ex))
        rows.append({"samples": n, "exact": round(ex, 4), "mean_abs_error": round(sum(errs) / 10, 5), "ms_per_run": round((time.perf_counter() - t0) * 100, 2)})
    return rows
def e5():
    rows = []
    for cat in S.NAMES:
        ms = S.plan_for(cat, "Option A")
        for a, h in (("bfs", "-"), ("ucs", "-"), ("greedy", "h1"), ("astar", "h1"), ("astar", "h2"), ("astar", "max")):
            r = S.search(ms, a, h if h != "-" else "max"); rows.append({"category": cat, **{x: r[x] for x in r if x != "path"}})
    return rows
EXP = {"E1": e1, "E2": e2, "E3": e3, "E4": e4, "E5": e5}
