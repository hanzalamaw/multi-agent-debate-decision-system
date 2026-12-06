"""Ollama adapter + template fallback. Algorithms decide structure; the LLM only writes words."""
import json, random, re
import httpx
from .config import OLLAMA_URL, MODEL, FALLBACK_MODEL
LEX = {0: "salary stable income savings affordable cheap budget funded scholarship paid profit secure steady fees cost money".split(),
       1: "passion love dream happy joy excited enjoy fulfilling peace calm healing meaningful interest".split(),
       2: "family parents friends community respect reputation support team society approve proud together".split(),
       3: "safe stable secure guaranteed certain familiar insured established".split(),
       4: "growth opportunity promotion learn career future scale global advance new upside potential".split()}
NEG = {0: "debt loan expensive costly risky broke".split(), 3: "startup risky uncertain volatile unknown gamble crypto abroad quit".split(),
       2: "alone ignore reject conflict leave".split(), 1: "stress toxic burnout boring tired".split(), 4: "stagnant stuck dead-end".split()}
def heuristic_scores(options, seed):
    out = []
    for o in options:
        r = random.Random(f"{seed}|{o}"); words = re.findall(r"[a-z]+", o.lower()); row = []
        for c in range(5):
            s = .5 + r.uniform(-.17, .17) + .12 * sum(w in LEX[c] for w in words) - .12 * sum(w in NEG.get(c, []) for w in words)
            row.append(round(max(.05, min(.95, s)), 3))
        out.append(row)
    return out
async def chat(prompt, system, temp, model=MODEL, retry=1):
    for _ in range(retry + 1):
        try:
            async with httpx.AsyncClient(timeout=60) as c:
                r = await c.post(f"{OLLAMA_URL}/api/chat", json={"model": model, "stream": False, "format": "json",
                    "options": {"temperature": temp, "num_predict": 180},
                    "messages": [{"role": "system", "content": system}, {"role": "user", "content": prompt}]})
                txt = r.json()["message"]["content"]
            try: return json.loads(txt)
            except Exception:
                m = re.search(r"\{.*\}", txt, re.S)
                if m: return json.loads(m.group(0))   # repair attempt
        except Exception: continue
    return None
async def ollama_status():
    try:
        async with httpx.AsyncClient(timeout=2) as c: return [m["name"] for m in (await c.get(f"{OLLAMA_URL}/api/tags")).json().get("models", [])]
    except Exception: return None
async def score_options(dec, mode, seed, model):
    if mode == "llm":
        j = await chat(f"Decision: {dec['title']}. {dec['description']}\nOptions: {dec['options']}\nRate each option 0..1 on [cost(affordability), emotion(emotional fit), social(social approval), risk(SAFETY, 1=very safe), opportunity]. "
                       'Return JSON {"scores":[[5 numbers] per option in order]}', "You are a careful analyst. Output JSON only.", .2, model)
        try:
            s = j["scores"]
            if len(s) == len(dec["options"]) and all(len(r) == 5 for r in s): return [[round(max(0, min(1, float(x))), 3) for x in r] for r in s]
        except Exception: pass
    return heuristic_scores(dec["options"], seed)
R1 = {"A01": "Running the numbers, {fav} edges ahead with utility {u:.2f}; its cost score {cost:.2f} and safety {risk:.2f} hold up better than {worst}.",
 "A02": "My gut and the data agree: {fav} feels most alive ({emotion:.2f} on emotion). A path that drains me, like {worst}, isn't worth the paperwork.",
 "A03": "Log kya kahenge? Honestly, {fav} reads best at family gatherings (social {social:.2f}). {worst} would raise every eyebrow in the room.",
 "A04": "The comment section is already voting: {fav} trends well (social {social:.2f}, upside {opportunity:.2f}). {worst} gets the 'bro, why?' replies.",
 "A05": "FOMO says {fav}; an opportunity score of {opportunity:.2f} is hard to ignore. JOMO whispers that skipping {worst} might be perfectly fine too.",
 "A06": "Okay bestie, hear me out: {fav}. It scores {emotion:.2f} on feelings and {opportunity:.2f} on upside. You deserve the one that excites you!",
 "A07": "Pre-mortem: it's a year later and things went wrong. {fav} fails most gracefully (safety {risk:.2f}); {worst} is where the post-mortem gets ugly.",
 "A08": "Everyone is drifting towards {cons}, which is exactly why I back {fav}. Consensus hides blind spots, and utility {u:.2f} says I'm not just being difficult."}
R2 = "{tname} backs {tfav}, but through my lens ({role}) {fav} scores {u:.2f} against {tu:.2f}. {tblind}, and that is the crack in their argument."
async def write(agent, facts, mode, model, rnd):
    if mode == "llm":
        tgt = f" Rebut {facts['tname']} who said: \"{facts['ttext']}\"." if rnd == 2 else ""
        j = await chat(f"Decision: {facts['title']}\nOptions: {facts['options']}\nYour algorithmic facts: favoured option={facts['fav']}, utility={facts['u']:.2f}, scores(cost,emotion,social,safety,opportunity)={facts['vec']}.{tgt}\n"
                       'Reply JSON {"argument": str, "favoured_option": str, "key_points": [str]} - argument max 60 words.', agent["systemPrompt"], .7, model)
        if j and isinstance(j.get("argument"), str) and j["argument"].strip():
            return j["argument"].strip(), [str(k) for k in j.get("key_points", [])][:3]
    f = dict(facts); txt = (R2 if rnd == 2 else R1[agent["agentId"]]).format(role=agent["role"].lower(), **f)
    return txt, [f"utility {f['u']:.2f}", f"safety {f['risk']:.2f}", f"opportunity {f['opportunity']:.2f}"]
async def judge_words(rec, plan, mode, model, base):
    if mode == "llm":
        j = await chat(f"Recommendation: {rec}. First step: {plan}. Write JSON {{\"summary\": str (max 45 words, plain, decision support not advice)}}", "You are a calm, fair Judge.", .2, model)
        if j and isinstance(j.get("summary"), str): return j["summary"]
    return base
