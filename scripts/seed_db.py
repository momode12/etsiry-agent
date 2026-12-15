import sqlite3
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.config import DATA_DIR, DB_PATH

EMPLOYES = [
    (1, "Rakoto Andry", "IT", "Ingénieur backend", "2021-03-01"),
    (2, "Rasoa Hanta", "IT", "Data engineer", "2022-06-15"),
    (3, "Randria Tiana", "IT", "DevOps", "2020-09-01"),
    (4, "Rabe Mamy", "IT", "Ingénieur QA", "2023-01-10"),
    (5, "Andrian Faly", "IT", "Développeur frontend", "2023-09-04"),
    (6, "Razafy Lalaina", "RH", "Responsable RH", "2019-02-01"),
    (7, "Rakotondrabe Voahangy", "RH", "Chargée de recrutement", "2022-11-07"),
    (8, "Ravelo Nirina", "Ventes", "Directeur commercial", "2018-05-14"),
    (9, "Rasolofo Hery", "Ventes", "Commercial", "2021-10-04"),
    (10, "Ramanana Sitraka", "Ventes", "Commercial", "2024-02-05"),
    (11, "Rajaona Fanja", "Support", "Responsable support", "2020-01-20"),
    (12, "Andriamanana Toky", "Support", "Agent support", "2022-03-14"),
    (13, "Rakotomalala Ony", "Support", "Agent support", "2024-06-03"),
    (14, "Razanamalala Bema", "Direction", "Directeur général", "2017-01-02"),
]

COMMANDES = [
    (1, "Tsiky SARL", "Pro", 12, "2026-01-15"),
    (2, "Mahefa Logistics", "Basic", 30, "2026-02-03"),
    (3, "Fanilo Agro", "Pro", 8, "2026-02-20"),
    (4, "Soa Digital", "Basic", 5, "2026-03-11"),
    (5, "Hazo Boutique", "Pro", 20, "2026-04-02"),
    (6, "Lova Education", "Enterprise", 150, "2026-05-19"),
    (7, "Mirana Hotels", "Basic", 15, "2026-06-08"),
]

DATA_DIR.mkdir(exist_ok=True)
DB_PATH.unlink(missing_ok=True)
conn = sqlite3.connect(DB_PATH)
conn.executescript("""
CREATE TABLE employes (
    id INTEGER PRIMARY KEY, nom TEXT, departement TEXT, poste TEXT, date_embauche TEXT);
CREATE TABLE commandes (
    id INTEGER PRIMARY KEY, client TEXT, plan TEXT, nb_utilisateurs INTEGER, date_commande TEXT);
""")
conn.executemany("INSERT INTO employes VALUES (?,?,?,?,?)", EMPLOYES)
conn.executemany("INSERT INTO commandes VALUES (?,?,?,?,?)", COMMANDES)
conn.commit()
conn.close()
print(f"Base créée : {DB_PATH} ({len(EMPLOYES)} employés, {len(COMMANDES)} commandes)")
