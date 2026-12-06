# CONCLAVE — Multi-Agent Decision Debate System (AI Lab + ADBMS)

Eight persona agents debate your dilemma inside a 3D chamber (Three.js + GSAP, no React, no build step).
A classifier, CSP solver, minimax family, Bayesian network and A* planner decide the structure; Ollama (optional) only writes the words.

## Run on Google Colab (recommended)
1. Runtime → Change runtime type → **T4 GPU**.
2. Upload `conclave.zip` to the Colab file panel, upload `Colab_Launcher.ipynb` (or open it) and run the cells in order.
3. The last cell prints a public `trycloudflare.com` URL. Open it. Choose **Ollama LLM** in the left panel (or **Template** for fully offline).

## Run locally (one command)
```bash
pip install -r requirements.txt && ./run.sh        # then open http://localhost:8000
# optional: ollama serve & ollama pull llama3.1:8b
# optional: MONGO_URI=mongodb://localhost:27017 ./run.sh   (real MongoDB; otherwise in-memory mongomock is used)
```

## What is implemented
| SRD area | Status |
|---|---|
| Classifier: TF-IDF + Naive Bayes + softmax LR (from scratch), metrics, 5-fold CV | done (`ai/ml.py`, Lab → E1) |
| CSP reply assignment: backtracking, MRV+FC, +AC-3, min-conflicts, over-constrained case | done (`ai/csp.py`, E2) |
| Minimax, alpha-beta w/ ordering, expectimax, maximin + equivalence self-test | done (`ai/adversarial.py`, E3) |
| Bayesian network: enumeration + likelihood weighting, entropy confidence | done (`ai/bayes.py`, E4) |
| Planner: BFS, UCS, Greedy, A*, heuristics h1/h2 | done (`ai/search.py`, E5) |
| 8 agents + Judge, rounds 1-3, SSE streaming, Ollama + template fallback, JSON repair | done |
| REST: auth (bcrypt+JWT), decision CRUD (optimistic locking, cascade delete), debates, replay, export JSON, 4 aggregation reports | done |
| MongoDB: validators, indexes, TTL, unique verdict per debate, ACID finalise transaction, audit log | done on a real replica set (Atlas works); mongomock fallback |
| `scripts/adbms_demo.py`: bulk load, explain before/after index, rollback test | starter |
| **Not built here:** 4.5M-doc dataset generator, sharding, failover, backup drills, change streams, field encryption, PDF export, local-search tuning (5.6), React UI | see prompt file for full spec |

## Notes
- `data/dilemmas.csv` is templated synthetic data (so scores are ~1.0). Replace with real labelled dilemmas for honest metrics.
- Option criterion scores come from the LLM (Ollama mode) or a seeded lexicon heuristic (template mode).
- Decision support only, not professional advice.
- Layout: `backend/app/ai/*` algorithms, `orchestrator.py` pipeline, `main.py` API, `frontend/` UI (`scene.js` 3D, `app.js` logic).
# multi-agent-debate-decision-system
