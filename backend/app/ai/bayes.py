"""Bayesian network (exact enumeration + likelihood weighting) with CPTs from data/bn_priors.json."""
import itertools, json, math, random
from ..config import DATA
ORDER = ["SocialSupport", "EmotionalReadiness", "FinancialReadiness", "RiskExposure", "OpportunityQuality", "Success"]
PARENTS = {"SocialSupport": [], "EmotionalReadiness": ["SocialSupport"], "FinancialReadiness": [], "RiskExposure": [],
           "OpportunityQuality": [], "Success": ["FinancialReadiness", "EmotionalReadiness", "RiskExposure", "OpportunityQuality"]}
NS = {n: 3 for n in ORDER}; NS["Success"] = 2
def make_priors():
    cpt = {"SocialSupport": {"": [.25, .45, .30]}, "FinancialReadiness": {"": [.30, .40, .30]}, "RiskExposure": {"": [.30, .40, .30]},
           "OpportunityQuality": {"": [.30, .40, .30]},
           "EmotionalReadiness": {"0": [.55, .35, .10], "1": [.25, .50, .25], "2": [.10, .35, .55]}, "Success": {}}
    for f, e, r, o in itertools.product(range(3), repeat=4):
        z = (.30 * f / 2 + .20 * e / 2 + .25 * o / 2 + .25 * (1 - r / 2)); p = .08 + .84 * z
        cpt["Success"][f"{f},{e},{r},{o}"] = [round(p, 4), round(1 - p, 4)]
    return {"note": "Expert-assumption CPTs (documented, not learned). States: 0=Low,1=Medium,2=High; Success: 0=Yes,1=No.", "cpt": cpt}
def disc(x): return 0 if x < .4 else (1 if x < .65 else 2)
class BN:
    def __init__(s):
        p = DATA / "bn_priors.json"
        if not p.exists(): p.write_text(json.dumps(make_priors(), indent=1))
        s.cpt = json.loads(p.read_text())["cpt"]
    def p(s, n, st):
        key = ",".join(str(st[q]) for q in PARENTS[n]); return s.cpt[n][key][st[n]]
    def enumerate(s, query, ev):
        hidden = [n for n in ORDER if n not in ev and n != query]; post = [0.0] * NS[query]
        for qs in range(NS[query]):
            for combo in itertools.product(*[range(NS[h]) for h in hidden]):
                st = dict(ev); st[query] = qs; st.update(dict(zip(hidden, combo)))
                pr = 1.0
                for n in ORDER: pr *= s.p(n, st)
                post[qs] += pr
        z = sum(post); return [x / z for x in post]
    def lw(s, query, ev, n=5000, seed=0):
        rng = random.Random(seed); tot = [0.0] * NS[query]
        for _ in range(n):
            st = {}; w = 1.0
            for node in ORDER:
                if node in ev: st[node] = ev[node]; w *= s.p(node, st)
                else:
                    key = ",".join(str(st[q]) for q in PARENTS[node]); r = rng.random(); acc = 0
                    for i, pr in enumerate(s.cpt[node][key]):
                        acc += pr
                        if r <= acc: st[node] = i; break
                    else: st[node] = NS[node] - 1
            tot[st[query]] += w
        z = sum(tot); return [x / z for x in tot]
def evidence(sc, rating=None):
    """sc = [cost, emotion, social, risk(safety), opportunity] in 0..1. EmotionalReadiness observed only if ratings exist."""
    ev = {"SocialSupport": disc(sc[2]), "FinancialReadiness": disc(sc[0]), "RiskExposure": 2 - disc(sc[3]), "OpportunityQuality": disc(sc[4])}
    if rating is not None: ev["EmotionalReadiness"] = disc((sc[1] + (rating - 1) / 4) / 2)
    return ev
def entropy_confidence(p):
    h = -sum(x * math.log(x) for x in p if x > 0); return 1 - h / math.log(len(p)) if len(p) > 1 else 1.0
