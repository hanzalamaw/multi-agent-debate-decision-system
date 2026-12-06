import os
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"; RESULTS = ROOT / "results"; FRONT = ROOT / "frontend"
OLLAMA_URL = os.getenv("OLLAMA_URL", "http://127.0.0.1:11434")
MODEL = os.getenv("OLLAMA_MODEL", "llama3.1:8b")
FALLBACK_MODEL = "qwen2.5:7b"
MONGO_URI = os.getenv("MONGO_URI", "mongodb://127.0.0.1:27017")
DB_NAME = "MultiAgentDecisionDB"
JWT_SECRET = os.getenv("JWT_SECRET", "change-me-in-production")
