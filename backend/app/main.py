import asyncio, json, time
from typing import List, Optional
import bcrypt, jwt
from fastapi import FastAPI, Header, HTTPException, Query, Request
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field
from .config import FRONT, JWT_SECRET, MODEL, RESULTS
from .db import get_db, new_id, audit, cascade_delete
from .agents import AGENTS
from . import llm, orchestrator
from .ai import ml, experiments
app = FastAPI(title="Conclave - Multi-Agent Decision Chamber")
CLIENT, DB, MODE = get_db(); BUS = {}
for a in AGENTS: DB.agents.replace_one({"agentId": a["agentId"]}, a, upsert=True)
@app.on_event("startup")
async def warm(): await asyncio.to_thread(ml.get_classifier)
class Strict(BaseModel): model_config = ConfigDict(extra="forbid")
class Reg(Strict): username: str = Field(min_length=3, max_length=30); email: str = Field(max_length=80); password: str = Field(min_length=6, max_length=100)
class Login(Strict): email: str; password: str
class DecIn(Strict): title: str = Field(min_length=1, max_length=120); description: str = Field("", max_length=2000); options: List[str] = Field(min_length=2, max_length=4)
class DecUp(DecIn): version: int
class Cfg(Strict):
    ratings: bool = True; model: str = MODEL; seed: int = 7; mode: str = Field("template", pattern="^(llm|template)$"); classifier: str = Field("nb", pattern="^(nb|lr)$")
    csp: str = "mrv_fc_ac3"; adversarial: str = "alphabeta"; search: str = "astar"; heuristic: str = "max"; fast: bool = False
class DebIn(Strict): decisionId: str; config: Cfg = Cfg()
def user(authorization: Optional[str]):
    if authorization and authorization.startswith("Bearer "):
        try: p = jwt.decode(authorization[7:], JWT_SECRET, algorithms=["HS256"]); return {"id": p["sub"], "role": p["role"]}
        except Exception: raise HTTPException(401, "Invalid or expired token")
    return {"id": "guest", "role": "user"}
def own(u): return {} if u["role"] == "admin" else {"userId": u["id"]}
@app.post("/api/auth/register")
def register(b: Reg):
    h = bcrypt.hashpw(b.password.encode(), bcrypt.gensalt()).decode()
    try: DB.users.insert_one({"_id": new_id(), "username": b.username, "email": b.email.lower(), "passwordHash": h, "role": "user", "accountStatus": "active", "createdAt": time.time()})
    except Exception: raise HTTPException(409, "User already exists")
    return {"ok": True}
@app.post("/api/auth/login")
def login(b: Login):
    u = DB.users.find_one({"email": b.email.lower()})
    if not u or not bcrypt.checkpw(b.password.encode(), u["passwordHash"].encode()): raise HTTPException(401, "Bad credentials")
    audit(DB, u["_id"], "login", "users", u["_id"])
    return {"token": jwt.encode({"sub": u["_id"], "role": u["role"], "exp": time.time() + 12 * 3600}, JWT_SECRET, algorithm="HS256"), "username": u["username"]}
@app.get("/api/health")
async def health(): return {"db": MODE, "ollama_models": await llm.ollama_status(), "default_model": MODEL}
@app.get("/api/agents")
def agents(): return [{k: v for k, v in a.items() if k != "systemPrompt"} for a in AGENTS]
@app.post("/api/decisions")
def create_decision(b: DecIn, authorization: Optional[str] = Header(None)):
    u = user(authorization); d = {"_id": new_id(), "userId": u["id"], **b.model_dump(), "category": None, "status": "submitted", "version": 1, "schemaVersion": 1, "createdAt": time.time(), "updatedAt": time.time()}
    DB.decisions.insert_one(d); audit(DB, u["id"], "create", "decisions", d["_id"]); return d
@app.get("/api/decisions")
def list_decisions(status: Optional[str] = Query(None, pattern="^(submitted|in_progress|completed|failed)$"), category: Optional[str] = Query(None, pattern="^[A-Za-z]{1,20}$"),
                   page: int = Query(1, ge=1), size: int = Query(20, ge=1, le=100), authorization: Optional[str] = Header(None)):
    q = own(user(authorization)); q.update({k: v for k, v in (("status", status), ("category", category)) if v})
    return list(DB.decisions.find(q).sort("createdAt", -1).skip((page - 1) * size).limit(size))
def get_dec(did, u):
    d = DB.decisions.find_one({"_id": did, **own(u)})
    if not d: raise HTTPException(404, "Not found")
    return d
@app.get("/api/decisions/{did}")
def read_decision(did: str, authorization: Optional[str] = Header(None)): return get_dec(did, user(authorization))
@app.put("/api/decisions/{did}")
def update_decision(did: str, b: DecUp, authorization: Optional[str] = Header(None)):
    u = user(authorization); get_dec(did, u)
    r = DB.decisions.update_one({"_id": did, "version": b.version, "status": "submitted", **own(u)}, {"$set": {**b.model_dump(exclude={"version"}), "updatedAt": time.time()}, "$inc": {"version": 1}})
    if not r.matched_count: raise HTTPException(409, "Conflict: stale version or decision no longer editable")
    return get_dec(did, u)
@app.delete("/api/decisions/{did}")
def delete_decision(did: str, authorization: Optional[str] = Header(None)):
    u = user(authorization); get_dec(did, u); cascade_delete(CLIENT, DB, MODE, did); audit(DB, u["id"], "delete", "decisions", did); return {"deleted": did}
@app.post("/api/classify")
def classify(b: dict):
    t = str(b.get("text", ""))[:2000]; l, c, p = ml.get_classifier().predict(t, "lr" if b.get("model") == "lr" else "nb"); return {"category": l, "confidence": c, "probs": p}
@app.post("/api/debates")
async def start_debate(b: DebIn, authorization: Optional[str] = Header(None)):
    u = user(authorization); dec = get_dec(b.decisionId, u)
    deb = {"_id": new_id(), "decisionId": dec["_id"], "userId": u["id"], "config": b.config.model_dump(), "status": "submitted", "startedAt": time.time()}
    DB.debates.insert_one(deb); bus = BUS[deb["_id"]] = orchestrator.Bus(); audit(DB, u["id"], "create", "debates", deb["_id"])
    asyncio.create_task(orchestrator.run(CLIENT, DB, MODE, deb, dec, bus, u["id"])); return {"debateId": deb["_id"]}
def get_deb(did, u):
    d = DB.debates.find_one({"_id": did, **own(u)})
    if not d: raise HTTPException(404, "Not found")
    return d
@app.get("/api/debates")
def list_debates(authorization: Optional[str] = Header(None)):
    out = []
    for d in DB.debates.find(own(user(authorization))).sort("startedAt", -1).limit(40):
        dec = DB.decisions.find_one({"_id": d["decisionId"]}) or {}; v = DB.verdicts.find_one({"debateId": d["_id"]}) or {}
        out.append({"id": d["_id"], "title": dec.get("title"), "category": dec.get("category"), "status": d["status"], "recommendation": v.get("recommendation"), "confidence": v.get("confidence"), "at": d.get("startedAt")})
    return out
@app.get("/api/debates/{did}/stream")
async def stream(did: str, request: Request):
    async def gen():
        i = int(request.headers.get("last-event-id", 0) or 0)
        while True:
            ev = BUS.get(did)
            if ev is None: yield f"data: {json.dumps({'type': 'error', 'data': {'message': 'unknown debate'}})}\n\n"; return
            while i < len(ev.events):
                e = ev.events[i]; i += 1; yield f"id: {i}\ndata: {json.dumps(e, default=str)}\n\n"
                if e["type"] in ("done", "error"): return
            await asyncio.sleep(.12)
    return StreamingResponse(gen(), media_type="text/event-stream", headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})
@app.get("/api/debates/{did}/replay")
def replay(did: str, authorization: Optional[str] = Header(None)):
    d = get_deb(did, user(authorization)); m = list(DB.messages.find({"debateId": did}).sort([("roundNumber", 1), ("speakingOrder", 1)]))
    return {"debate": d, "decision": DB.decisions.find_one({"_id": d["decisionId"]}), "messages": m, "verdict": DB.verdicts.find_one({"debateId": did})}
@app.get("/api/debates/{did}/export")
def export(did: str, authorization: Optional[str] = Header(None)):
    r = replay(did, authorization); return StreamingResponse(iter([json.dumps(r, default=str, indent=2)]), media_type="application/json", headers={"Content-Disposition": f"attachment; filename=debate-{did[:8]}.json"})
PIPES = {
 "messages_per_agent": ("messages", [{"$group": {"_id": "$agentName", "messages": {"$sum": 1}}}, {"$sort": {"messages": -1}}]),
 "avg_rating_per_agent": ("ratings", [{"$lookup": {"from": "messages", "localField": "targetMessageId", "foreignField": "_id", "as": "m"}}, {"$unwind": "$m"},
                                      {"$group": {"_id": "$m.agentName", "avgRating": {"$avg": "$score"}, "n": {"$sum": 1}}}, {"$sort": {"avgRating": -1}}]),
 "confidence_per_category": ("verdicts", [{"$lookup": {"from": "debates", "localField": "debateId", "foreignField": "_id", "as": "d"}}, {"$unwind": "$d"},
                                          {"$lookup": {"from": "decisions", "localField": "d.decisionId", "foreignField": "_id", "as": "c"}}, {"$unwind": "$c"},
                                          {"$group": {"_id": "$c.category", "avgConfidence": {"$avg": "$confidence"}, "verdicts": {"$sum": 1}}}, {"$sort": {"avgConfidence": -1}}]),
 "top_supported_arguments": ("verdicts", [{"$unwind": "$supported"}, {"$group": {"_id": "$supported.agent", "timesSupported": {"$sum": 1}}}, {"$sort": {"timesSupported": -1}}, {"$limit": 5}])}
@app.get("/api/reports/{name}")
def report(name: str, authorization: Optional[str] = Header(None)):
    user(authorization)
    if name not in PIPES: raise HTTPException(404, "Unknown report")
    col, p = PIPES[name]; return [{**r, "_id": str(r["_id"])} for r in DB[col].aggregate(p)]
@app.post("/api/experiments/{name}")
async def experiment(name: str):
    if name not in experiments.EXP: raise HTTPException(404, "E1..E5")
    r = await asyncio.to_thread(experiments.EXP[name]); RESULTS.mkdir(exist_ok=True); (RESULTS / f"{name}.json").write_text(json.dumps(r, default=str, indent=1)); return r
app.mount("/", StaticFiles(directory=FRONT, html=True), name="ui")
