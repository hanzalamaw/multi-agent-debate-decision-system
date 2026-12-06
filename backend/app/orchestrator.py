"""Debate pipeline: classify -> round1 -> CSP -> round2 -> ratings -> stress-test -> BN -> A* -> judge -> ACID finalise."""
import asyncio, json, math, random, time
import numpy as np
from .agents import AGENTS, CRIT, ECHO
from .config import DATA, MODEL
from .db import new_id, finalise, audit
from . import llm
from .ai import ml, csp as C, adversarial as ADV, bayes as B, search as S
PROFILES = json.loads((DATA / "profiles.json").read_text()); BN = None
class Bus:
    def __init__(s): s.events = []
    async def emit(s, type_, data, delay=0.0):
        s.events.append({"type": type_, "data": data})
        if delay: await asyncio.sleep(delay)
async def run(client, db, dbmode, deb, dec, bus, user="guest"):
    global BN
    BN = BN or B.BN(); cfg = deb["config"]; mode, seed, model = cfg["mode"], cfg["seed"], cfg.get("model") or MODEL; rng = random.Random(seed)
    opts = dec["options"]; k = len(opts); t0 = time.time(); did = deb["_id"]; pace = 0.0 if cfg.get("fast") else 0.55
    try:
        db.debates.update_one({"_id": did}, {"$set": {"status": "in_progress"}}); db.decisions.update_one({"_id": dec["_id"]}, {"$set": {"status": "in_progress"}})
        await bus.emit("stage", {"name": "classify"}, .4); clf = ml.get_classifier(); text = dec["title"] + " " + dec["description"] + " " + " ".join(opts)
        cat, cconf, probs = clf.predict(text, cfg.get("classifier", "nb")); cov = clf.coverage(text)
        db.decisions.update_one({"_id": dec["_id"]}, {"$set": {"category": cat, "categoryConfidence": cconf}})
        infl = np.array([PROFILES.get(cat, {}).get(a["agentId"], 1.0) for a in AGENTS[:8]]); infl = infl / infl.sum()
        await bus.emit("classified", {"category": cat, "confidence": round(cconf, 3), "probs": probs, "profile": PROFILES.get(cat, {}), "on_topic": cov >= .12}, .5)
        Sx = await llm.score_options(dec, mode, seed, model); Sm = np.array(Sx)
        await bus.emit("scores", {"options": opts, "criteria": CRIT, "scores": Sx}, .4)
        # utilities
        U = np.zeros((8, k))
        for i in range(7): U[i] = Sm @ np.array(AGENTS[i]["weights"])
        cons = (infl[:7, None] * U[:7]).sum(0) / infl[:7].sum(); U[7] = cons.max() + cons.min() - cons       # Devil's Advocate = inverse consensus
        stance = U - U.mean(1, keepdims=True); fav = U.argmax(1); consn = int(cons.argmax())
        agree = [sum(fav[j] == fav[i] for j in range(7) if j != i) / 6 + .1 * stance[i, fav[i]] for i in range(7)]
        da_target = int(np.argmax(agree)); msgs = {}; order = 0
        async def speak(i, rnd, tgt=None):
            nonlocal order
            a = AGENTS[i]; f = int(fav[i]); worst = int(U[i].argmin()); sc = Sx[f]; order += 1
            facts = dict(title=dec["title"], options=opts, fav=opts[f], worst=opts[worst], cons=opts[consn], u=float(U[i, f]), vec=sc,
                         **{c: sc[j] for j, c in enumerate(CRIT)})
            if tgt is not None:
                t = msgs[(1, tgt)]; facts.update(tname=AGENTS[tgt]["name"], tfav=t["favouredOption"], tu=float(U[i, opts.index(t["favouredOption"])]),
                                                  tblind=AGENTS[tgt]["blindSpot"], ttext=t["text"])
            txt, kp = await llm.write(a, facts, mode, model, rnd)
            m = {"_id": new_id(), "debateId": did, "agentId": a["agentId"], "agentName": a["name"], "roundNumber": rnd, "speakingOrder": order,
                 "text": txt, "favouredOption": opts[f], "scores": sc, "keyPoints": kp, "replyToMessageId": msgs[(1, tgt)]["_id"] if tgt is not None else None,
                 "createdAt": time.time()}
            if m["replyToMessageId"] is None: del m["replyToMessageId"]
            db.messages.insert_one(m); msgs[(rnd, i)] = m
            await bus.emit("message", {**{x: m[x] for x in m if x != "debateId"}, "idx": i, "targetIdx": tgt, "utility": round(float(U[i, f]), 3)}, pace)
        await bus.emit("stage", {"name": "round1"}, .3)
        for i in range(8): await speak(i, 1)
        await bus.emit("stage", {"name": "csp"}, .5)
        D = [[float(np.abs(stance[i] - stance[j]).sum()) for j in range(8)] for i in range(8)]
        problem = C.CSP(8, D, ECHO, da=7, target=da_target)
        comp = [C.solve(problem, m, seed) for m in C.METHODS]; chosen = next(r for r in comp if r["method"] == cfg.get("csp", "mrv_fc_ac3"))
        if not chosen["solved"]: chosen = next(r for r in comp if r["solved"])
        assign = chosen["assignment"]; db.debates.update_one({"_id": did}, {"$set": {"replyAssignment": [[i, v] for i, v in assign.items()]}})
        await bus.emit("assignment", {"pairs": [[AGENTS[i]["name"], AGENTS[v]["name"]] for i, v in assign.items()], "chosen": chosen["method"],
                                      "compare": [{x: r[x] for x in r if x != "assignment"} for r in comp], "da_target": AGENTS[da_target]["name"]}, .5)
        await bus.emit("stage", {"name": "round2"}, .3)
        for i in range(8): await speak(i, 2, assign[i])
        rating_avg = {i: None for i in range(8)}
        if cfg.get("ratings", True):
            await bus.emit("stage", {"name": "ratings"}, .4); mx = max(max(r) for r in D) or 1; docs = []; got = {i: [] for i in range(8)}
            for e in range(8):
                for t in range(8):
                    if e == t: continue
                    sc = int(min(5, max(1, round(5 - 4 * D[e][t] / mx + rng.uniform(-.4, .4))))); got[t].append(sc)
                    docs.append({"_id": new_id(), "debateId": did, "evaluatorAgentId": AGENTS[e]["agentId"], "targetMessageId": msgs[(1, t)]["_id"], "score": sc})
            db.ratings.insert_many(docs, ordered=False); rating_avg = {i: round(sum(v) / len(v), 2) for i, v in got.items()}
            await bus.emit("ratings", {"avg": {AGENTS[i]["name"]: v for i, v in rating_avg.items()}}, .6)
        await bus.emit("stage", {"name": "risk"}, .4); w = [.2] * 5; risk = ADV.stress(Sx, w, cfg.get("adversarial", "alphabeta"))
        rv = np.array(risk[risk["selected"]]["values"] if risk["selected"] in risk else risk["alphabeta"]["values"])
        await bus.emit("risk", {"options": opts, **risk}, .6)
        await bus.emit("stage", {"name": "bayes"}, .4); avg_all = np.mean([v for v in rating_avg.values() if v]) if cfg.get("ratings", True) else None
        posts = []; t1 = time.perf_counter()
        for o in range(k):
            ev = B.evidence(Sx[o], None if avg_all is None else avg_all)
            ex = B.BN.enumerate(BN, "Success", ev)[0]; lw = B.BN.lw(BN, "Success", ev, 5000, seed)[0]; posts.append((ex, lw))
        comb = .5 * (rv - rv.min()) / ((rv.max() - rv.min()) or 1) + .5 * np.array([p[0] for p in posts]) ; comb = np.array([.5 * rv[o] + .5 * posts[o][0] for o in range(k)])
        pr = np.exp((comb - comb.max()) / .03); pr /= pr.sum(); rec = int(comb.argmax())
        agreement = sum(fav[i] == rec for i in range(8)) / 8
        confidence = int(round(100 * (.6 * B.entropy_confidence(list(pr)) + .4 * agreement)))
        await bus.emit("bayes", {"options": opts, "exact": [round(p[0], 4) for p in posts], "sampled": [round(p[1], 4) for p in posts],
                                 "ms": round((time.perf_counter() - t1) * 1000, 1), "option_distribution": [round(float(x), 3) for x in pr]}, .6)
        await bus.emit("stage", {"name": "plan"}, .4); plan_ms = S.plan_for(cat, opts[rec]); a = cfg.get("search", "astar"); h = cfg.get("heuristic", "max")
        results = [S.search(plan_ms, x, h) for x in ("bfs", "ucs", "greedy", "astar")]; plan = next(r for r in results if r["algo"] == a)
        await bus.emit("plan", {"chosen": a, "heuristic": h, "plan": plan, "compare": [{x: r[x] for x in r if x != "path"} for r in results]}, .6)
        await bus.emit("stage", {"name": "verdict"}, .4)
        votes = {m["_id"]: (rating_avg[i] if rating_avg[i] is not None else 3) for (r, i), m in msgs.items() if r == 1}
        r1 = [(i, msgs[(1, i)]) for i in range(8)]
        sup = sorted([x for x in r1 if x[1]["favouredOption"] == opts[rec]], key=lambda x: -(rating_avg[x[0]] or 3))[:3]
        dis = sorted([x for x in r1 if x[1]["favouredOption"] != opts[rec]], key=lambda x: (rating_avg[x[0]] or 3))[:2]
        supported = [{"messageId": m["_id"], "agent": m["agentName"], "reason": f"Backs the recommended option and aligns with the risk and probability analysis" + (f" (peer rating {rating_avg[i]}/5)." if rating_avg[i] else ".")} for i, m in sup]
        discounted = [{"messageId": m["_id"], "agent": m["agentName"], "reason": f"Favours {m['favouredOption']}, but its known blind spot applies: {AGENTS[i]['blindSpot'].lower()}."} for i, m in dis]
        nxt = plan["path"][0]["step"] if plan["path"] else "Review the plan"
        base = f"{opts[rec]} comes out ahead on risk-adjusted value and success probability. First step: {nxt}. This is decision support, not professional advice."
        summary = await llm.judge_words(opts[rec], nxt, mode, model, base)
        verdict = {"_id": new_id(), "debateId": did, "recommendation": opts[rec], "confidence": confidence, "supported": supported, "discounted": discounted,
                   "nextStep": nxt, "summary": summary, "on_topic": cov >= .12, "off_topic_note": "" if cov >= .12 else "This text looks unlike typical life decisions; treat results with caution.",
                   "riskValues": [round(float(x), 4) for x in rv], "posterior": [round(p[0], 4) for p in posts], "plan": plan, "createdAt": time.time()}
        stats = {"messageCount": len(msgs), "avgRating": round(float(avg_all), 2) if avg_all else None, "durationMs": int((time.time() - t0) * 1000)}
        how = finalise(client, db, dbmode, did, dec["_id"], verdict, stats, user)
        await bus.emit("verdict", {**verdict, "options": opts, "txn": how, "category": cat, "stats": stats}, .1)
        await bus.emit("done", {"debateId": did})
    except Exception as e:
        import traceback; traceback.print_exc()
        db.debates.update_one({"_id": did}, {"$set": {"status": "failed"}}); db.decisions.update_one({"_id": dec["_id"]}, {"$set": {"status": "failed"}})
        await bus.emit("error", {"message": str(e)})
