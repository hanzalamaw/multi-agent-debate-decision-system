"""MongoDB access. Real MongoDB if reachable, otherwise in-memory mongomock so the app always runs."""
import time, uuid
from .config import MONGO_URI, DB_NAME
SCHEMAS = {"ratings": {"bsonType": "object", "required": ["debateId", "score"], "properties": {"score": {"bsonType": "int", "minimum": 1, "maximum": 5}}},
           "messages": {"bsonType": "object", "required": ["debateId", "roundNumber"], "properties": {"roundNumber": {"bsonType": "int", "minimum": 1, "maximum": 3}}},
           "decisions": {"bsonType": "object", "required": ["title", "options", "status"], "properties": {"status": {"enum": ["submitted", "in_progress", "completed", "failed"]}}},
           "debates": {"bsonType": "object", "required": ["decisionId", "status"], "properties": {"status": {"enum": ["submitted", "in_progress", "completed", "failed"]}}}}
INDEXES = {"messages": [([("debateId", 1), ("roundNumber", 1), ("speakingOrder", 1)], {}), ([("agentId", 1), ("createdAt", -1)], {}),
                        ([("replyToMessageId", 1)], {"partialFilterExpression": {"replyToMessageId": {"$exists": True}}})],
           "ratings": [([("debateId", 1), ("evaluatorAgentId", 1), ("targetMessageId", 1)], {"unique": True})],
           "decisions": [([("userId", 1), ("status", 1), ("createdAt", -1)], {}), ([("category", 1), ("createdAt", -1)], {})],
           "verdicts": [([("debateId", 1)], {"unique": True}), ([("confidence", -1)], {})],
           "audit_logs": [([("ts", 1)], {"expireAfterSeconds": 7776000})], "users": [([("email", 1)], {"unique": True}), ([("username", 1)], {"unique": True})]}
def get_db():
    try:
        from pymongo import MongoClient
        c = MongoClient(MONGO_URI, serverSelectionTimeoutMS=1500); c.admin.command("ping"); mode = "mongodb"
        db = c[DB_NAME]; ensure_schema(db)
    except Exception:
        import mongomock
        c = mongomock.MongoClient(); db = c[DB_NAME]; mode = "mongomock (in-memory, data is lost on restart)"
        for col, ix in INDEXES.items():
            for keys, opt in ix:
                try: db[col].create_index(keys, **{k: v for k, v in opt.items() if k in ("unique",)})
                except Exception: pass
    return c, db, mode
def ensure_schema(db):
    names = db.list_collection_names()
    for col, sch in SCHEMAS.items():
        try:
            if col in names: db.command("collMod", col, validator={"$jsonSchema": sch}, validationAction="error")
            else: db.create_collection(col, validator={"$jsonSchema": sch}, validationAction="error")
        except Exception: pass
    for col, ix in INDEXES.items():
        for keys, opt in ix:
            try: db[col].create_index(keys, **opt)
            except Exception: pass
def new_id(): return uuid.uuid4().hex
def audit(db, actor, action, col, doc_id):
    db.audit_logs.insert_one({"_id": new_id(), "actorId": actor, "action": action, "collection": col, "docId": doc_id, "ts": time.time()})
def finalise(client, db, mode, debate_id, decision_id, verdict, stats, actor):
    """ACID: verdict + debate status + decision status + stats + audit in one transaction (real MongoDB), sequential fallback otherwise."""
    def body(s=None):
        kw = {"session": s} if s else {}
        db.verdicts.insert_one(verdict, **kw)    # unique index on debateId => exactly one verdict
        db.debates.update_one({"_id": debate_id}, {"$set": {"status": "completed", "stats": stats, "endedAt": time.time()}}, **kw)
        db.decisions.update_one({"_id": decision_id}, {"$set": {"status": "completed"}, "$inc": {"version": 1}}, **kw)
        db.audit_logs.insert_one({"_id": new_id(), "actorId": actor, "action": "finalise", "collection": "verdicts", "docId": verdict["_id"], "ts": time.time()}, **kw)
    if mode == "mongodb":
        try:
            from pymongo import ReadConcern, WriteConcern
            with client.start_session() as s:
                s.with_transaction(body, read_concern=ReadConcern("snapshot"), write_concern=WriteConcern("majority")); return "transaction"
        except Exception as e:
            if "duplicate" in str(e).lower() or "E11000" in str(e): raise
    body(); return "sequential (no replica set)"
def cascade_delete(client, db, mode, decision_id):
    deb = [d["_id"] for d in db.debates.find({"decisionId": decision_id}, {"_id": 1})]
    def body(s=None):
        kw = {"session": s} if s else {}
        db.ratings.delete_many({"debateId": {"$in": deb}}, **kw); db.messages.delete_many({"debateId": {"$in": deb}}, **kw)
        db.verdicts.delete_many({"debateId": {"$in": deb}}, **kw); db.debates.delete_many({"decisionId": decision_id}, **kw)
        db.decisions.delete_one({"_id": decision_id}, **kw)
    if mode == "mongodb":
        try:
            with client.start_session() as s: s.with_transaction(body); return
        except Exception: pass
    body()
