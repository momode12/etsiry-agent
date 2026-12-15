"""Serveur MCP Vahatra : calcul, web, base de données. Transport stdio.

Lancement indépendant : python -m src.mcp_server.server
"""
from typing import Optional

from mcp.server.fastmcp import FastMCP

from src.mcp_server.tools_calc import safe_calculate
from src.mcp_server.tools_db import get_schema, run_select
from src.mcp_server.tools_web import fetch_page, get_weather as _weather

mcp = FastMCP("vahatra-tools")


@mcp.tool()
def calculate(expression: str) -> str:
    """Calcule une expression mathématique (+ - * / // % ** ^, parenthèses,
    fonctions sqrt, abs, round, min, max). Exemple : '49 * 12'."""
    return safe_calculate(expression)


@mcp.tool()
def get_weather(city: str) -> str:
    """Donne la météo actuelle (température, conditions, vent) d'une ville."""
    return _weather(city)


@mcp.tool()
def fetch_url(url: str) -> str:
    """Récupère le texte d'une page web publique (http/https). Résultat tronqué."""
    return fetch_page(url)


@mcp.tool()
def db_schema() -> str:
    """Décrit les tables de la base d'entreprise (employés, commandes clients).
    À appeler avant query_db si la structure est inconnue."""
    return get_schema()


@mcp.tool()
def query_db(sql: str, params: Optional[list] = None) -> str:
    """Exécute une requête SELECT en lecture seule sur la base d'entreprise
    (tables : employes(id, nom, departement, poste, date_embauche) ; commandes(id, client, plan, nb_utilisateurs, date_commande), une ligne = une commande, nb_utilisateurs = nombre de licences). Utiliser des '?' et la liste params pour
    les valeurs. Exemple : SELECT COUNT(*) FROM employes WHERE departement = ?
    avec params ['IT']. Les tarifs des plans ne sont PAS dans la base."""
    return run_select(sql, params)


if __name__ == "__main__":
    mcp.run()
