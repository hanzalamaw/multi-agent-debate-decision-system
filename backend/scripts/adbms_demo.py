"""ADBMS demo (needs REAL MongoDB; set MONGO_URI). Usage: python adbms_demo.py [N_MESSAGES]
Bulk-loads synthetic messages, compares COLLSCAN vs IXSCAN with explain(), runs a transaction rollback test and prints results."""
import os, sys, time, uuid, random
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from app.db import get_db, ensure_schema
client, db, mode = get_db()
if mode != "mongodb": sys.exit("Real MongoDB not reachable. Set MONGO_URI (Atlas free tier works; transactions need a replica set).")
N = int(sys.argv[1]) if len(sys.argv) > 1 else 200000; B = 10000; deb = [uuid.uuid4().hex for _ in range(N // 20)]
db.messages.drop(); ensure_schema(db); db.messages.drop_indexes()
t = time.time()
for s in range(0, N, B):
    db.messages.insert_many([{"_id": uuid.uuid4().hex, "debateId": deb[(s + i) // 20], "agentId": f"A0{i % 8 + 1}", "roundNumber": (i // 8) % 2 + 1, "speakingOrder": i % 8, "text": "x" * 80, "createdAt": time.time()} for i in range(B)], ordered=False)
print(f"bulk insert {N} docs: {time.time() - t:.1f}s")
q = {"debateId": deb[N // 40]}
def ex(): e = db.command("explain", {"find": "messages", "filter": q, "sort": {"roundNumber": 1, "speakingOrder": 1}}, verbosity="executionStats")["executionStats"]; return e["totalDocsExamined"], e["executionTimeMillis"]
print("BEFORE index (docsExamined, ms):", ex())
db.messages.create_index([("debateId", 1), ("roundNumber", 1), ("speakingOrder", 1)]); print("AFTER  index (docsExamined, ms):", ex())
try:
    with client.start_session() as s:
        def body(sess):
            db.verdicts.insert_one({"_id": "t1", "debateId": "x"}, session=sess); raise RuntimeError("forced failure")
        s.with_transaction(body)
except RuntimeError: print("rollback test: verdict exists after failure ->", db.verdicts.count_documents({"_id": "t1"}) == 1, "(expected False)")
print("Done. Extend with replica-set failover, sharding, backup drills as in SRD section 7.")
