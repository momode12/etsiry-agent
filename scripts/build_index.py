import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.rag.index import build_index

data = build_index(force=True)
print(f"Index construit : {len(data['chunks'])} chunks, modèle {data['model']}")
