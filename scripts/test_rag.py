import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.rag.index import search

QUESTIONS = [
    "Combien de jours de congés annuels ont les employés ?",
    "Quelle est la politique de télétravail ?",
    "Quel est le tarif du plan Pro ?",
    "Quand a lieu la maintenance planifiée ?",
    "Quel est le délai de prise en charge d'un incident P1 ?",
    "Quel est le salaire du directeur général ?",
    "Quelle est la capitale du Brésil ?",
    "Quel temps fait-il à Paris ?",
]

for q in QUESTIONS:
    print(f"\n### {q}")
    for h in search(q, k=3):
        print(f"  {h['score']:.3f}  {h['source']} [{h['section']}]")
