"""Minimax, alpha-beta (with move ordering), expectimax and maximin on the risk stress-test tree."""
import random
SCEN = [("Financial shock", .30, [-.30, 0, 0, -.20, 0]), ("Social backlash", .20, [0, 0, -.35, 0, 0]),
        ("Burnout / regret", .25, [0, -.40, 0, 0, -.10]), ("Opportunity vanishes", .15, [0, 0, 0, 0, -.40]),
        ("Slow progress", .10, [-.10, -.10, 0, -.10, -.20])]
MITS = [("Do nothing", [0] * 5), ("Emergency fund", [.20, 0, 0, .10, 0]), ("Seek support network", [0, .15, .20, 0, 0]),
        ("Phase it gradually", [.05, .05, 0, .20, -.05])]
clip = lambda x: max(0.0, min(1.0, x))
def build(scores, w, kind="MIN"):
    kids, probs = [], []
    for _, p, pen in SCEN:
        leaves = [("L", sum(wi * clip(s + a + b) for wi, s, a, b in zip(w, scores, pen, m))) for _, m in MITS]
        kids.append(("MAX", leaves)); probs.append(p)
    return ("CH", kids, probs) if kind == "CH" else ("MIN", kids)
def static(n):
    if n[0] == "L": return n[1]
    v = [static(c) for c in n[1]]; return sum(v) / len(v)
def minimax(n, c):
    c[0] += 1
    if n[0] == "L": return n[1]
    v = [minimax(k, c) for k in n[1]]; return max(v) if n[0] == "MAX" else min(v)
def alphabeta(n, c, a=-1e9, b=1e9):
    c[0] += 1
    if n[0] == "L": return n[1]
    mx = n[0] == "MAX"; kids = sorted(n[1], key=static, reverse=mx)       # move ordering
    v = -1e9 if mx else 1e9
    for k in kids:
        r = alphabeta(k, c, a, b)
        if mx: v = max(v, r); a = max(a, v)
        else: v = min(v, r); b = min(b, v)
        if a >= b: break
    return v
def expectimax(n, c):
    c[0] += 1
    if n[0] == "L": return n[1]
    if n[0] == "MAX": return max(expectimax(k, c) for k in n[1])
    return sum(p * expectimax(k, c) for k, p in zip(n[1], n[2]))
def maximin(scores, w):
    rows = []
    for _, _, pen in SCEN:
        rows.append(max(sum(wi * clip(s + a + b) for wi, s, a, b in zip(w, scores, pen, m)) for _, m in MITS))
    return min(rows)
def stress(S, w, alg="alphabeta"):
    import time
    out = {}
    for name in ("minimax", "alphabeta", "expectimax"):
        c = [0]; t0 = time.perf_counter()
        vals = [(expectimax(build(s, w, "CH"), c) if name == "expectimax" else (minimax if name == "minimax" else alphabeta)(build(s, w), c)) for s in S]
        out[name] = {"values": [round(v, 4) for v in vals], "nodes": c[0], "ms": round((time.perf_counter() - t0) * 1000, 3),
                     "best": max(range(len(S)), key=lambda i: vals[i])}
    mm = [round(maximin(s, w), 4) for s in S]
    base = out["minimax"]["nodes"]; out["alphabeta"]["pruned_pct"] = round(100 * (1 - out["alphabeta"]["nodes"] / base), 1)
    out["maximin"] = {"values": mm, "best": max(range(len(S)), key=lambda i: mm[i])}
    out["agree"] = len({out[k]["best"] for k in ("minimax", "alphabeta", "expectimax")}) == 1
    out["selected"] = alg; out["scenarios"] = [s[0] for s in SCEN]
    return out
def random_tree(rng, depth, br, mx=True):
    if depth == 0: return ("L", rng.random())
    return ("MAX" if mx else "MIN", [random_tree(rng, depth - 1, br, not mx) for _ in range(br)])
def self_test(trials=40, seed=1):
    rng = random.Random(seed); ok = 0; rows = []
    for _ in range(trials):
        t = random_tree(rng, 4, 4); a, b = [0], [0]
        m, ab = minimax(t, a), alphabeta(t, b); ok += (abs(m - ab) < 1e-12 and b[0] <= a[0]); rows.append((a[0], b[0]))
    return {"trials": trials, "alphabeta_equals_minimax_and_fewer_nodes": ok, "avg_minimax_nodes": sum(r[0] for r in rows) / trials,
            "avg_alphabeta_nodes": sum(r[1] for r in rows) / trials}
