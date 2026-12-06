import sys; sys.path.insert(0,'/home/claude/conclave/backend')
from fastapi.testclient import TestClient
from app.main import app
import json
with TestClient(app) as c:
    print(c.get('/api/health').json())
    d=c.post('/api/decisions',json={"title":"Should I accept a startup job offer abroad?","description":"Salary is lower but growth is high; family worried.","options":["Take the startup job","Stay at current job","Freelance"]}).json()
    r=c.post('/api/debates',json={"decisionId":d["_id"],"config":{"fast":True}}); print(r.status_code,r.text)
    did=r.json()["debateId"]
    with c.stream("GET",f"/api/debates/{did}/stream") as s:
        for line in s.iter_lines():
            if line.startswith("data:"):
                e=json.loads(line[5:]); t=e["type"]
                if t in("classified","assignment","error"): print(t,json.dumps(e["data"])[:400])
                elif t=="message": print(" msg",e["data"]["roundNumber"],e["data"]["agentName"],"|",e["data"]["text"][:90])
                elif t=="verdict": print("VERDICT",e["data"]["recommendation"],e["data"]["confidence"],e["data"]["txn"],e["data"]["summary"]); 
                elif t=="done": break
    for n in ("messages_per_agent","avg_rating_per_agent","confidence_per_category","top_supported_arguments"): print(n,c.get('/api/reports/'+n).json()[:2])
    print(len(c.get(f'/api/debates/{did}/replay').json()["messages"]))
    for e in ("E1","E2","E3","E4","E5"):
        r=c.post('/api/experiments/'+e); print(e,r.status_code,json.dumps(r.json())[:300])
