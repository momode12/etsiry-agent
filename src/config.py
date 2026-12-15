import os
from pathlib import Path
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

ROOT = Path(__file__).resolve().parent.parent
CORPUS_DIR = ROOT / "corpus"
DATA_DIR = ROOT / "data"
INDEX_PATH = DATA_DIR / "index.json"

LLM_MODEL = os.environ.get("LLM_MODEL", "@cf/meta/llama-3.3-70b-instruct-fp8-fast")
EMBED_MODEL = os.environ.get("EMBED_MODEL", "@cf/baai/bge-m3")

TOP_K = 4
# Calibré avec scripts/test_rag.py : in-corpus >= 0.605, hors corpus <= 0.435
SIMILARITY_THRESHOLD = float(os.environ.get("SIMILARITY_THRESHOLD", "0.50"))


def get_client() -> OpenAI:
    return OpenAI(
        api_key=os.environ["CF_API_TOKEN"],
        base_url=f"https://api.cloudflare.com/client/v4/accounts/{os.environ['CF_ACCOUNT_ID']}/ai/v1",
    )
DB_PATH = DATA_DIR / "company.db"

LOG_PATH = ROOT / "logs" / "routing.jsonl"
MAX_ITERATIONS = 6      # garde-fou contre les boucles d'appels d'outils
TOOL_TIMEOUT = 20.0     # secondes par appel d'outil
