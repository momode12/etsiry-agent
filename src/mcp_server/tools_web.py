import ipaddress
import re
import socket
from urllib.parse import urlparse

import httpx

TIMEOUT = 10.0
MAX_CHARS = 3000
HEADERS = {"User-Agent": "vahatra-mcp/1.0"}

WEATHER_CODES = {
    0: "ciel dégagé", 1: "plutôt dégagé", 2: "partiellement nuageux", 3: "couvert",
    45: "brouillard", 48: "brouillard givrant", 51: "bruine légère", 53: "bruine",
    55: "bruine forte", 61: "pluie faible", 63: "pluie", 65: "pluie forte",
    80: "averses faibles", 81: "averses", 82: "averses violentes",
    95: "orage", 96: "orage avec grêle", 99: "orage avec forte grêle",
}


def get_weather(city: str) -> str:
    try:
        with httpx.Client(timeout=TIMEOUT, headers=HEADERS) as c:
            g = c.get("https://geocoding-api.open-meteo.com/v1/search",
                      params={"name": city, "count": 1, "language": "fr"})
            g.raise_for_status()
            results = g.json().get("results")
            if not results:
                return f"Ville introuvable : {city}"
            p = results[0]
            w = c.get("https://api.open-meteo.com/v1/forecast", params={
                "latitude": p["latitude"], "longitude": p["longitude"],
                "current": "temperature_2m,wind_speed_10m,weather_code"})
            w.raise_for_status()
            cur = w.json()["current"]
    except Exception as e:
        return f"Erreur météo ({type(e).__name__}) : service indisponible."
    desc = WEATHER_CODES.get(cur.get("weather_code"), "conditions variables")
    return (f"Météo à {p['name']} ({p.get('country', '?')}) : {cur['temperature_2m']} °C, "
            f"{desc}, vent {cur['wind_speed_10m']} km/h.")


def _is_public_host(host: str) -> bool:
    try:
        infos = socket.getaddrinfo(host, None)
    except socket.gaierror:
        return False
    for info in infos:
        ip = ipaddress.ip_address(info[4][0])
        if (ip.is_private or ip.is_loopback or ip.is_link_local
                or ip.is_reserved or ip.is_multicast):
            return False
    return True


def fetch_page(url: str) -> str:
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        return "Erreur : seules les URL http(s) sont autorisées."
    if not _is_public_host(parsed.hostname):
        return "Erreur : adresse non autorisée (réseau interne ou introuvable)."
    try:
        with httpx.Client(timeout=TIMEOUT, headers=HEADERS, follow_redirects=False) as c:
            r = c.get(url)
            r.raise_for_status()
            text = r.text
    except Exception as e:
        return f"Erreur de récupération ({type(e).__name__})."
    text = re.sub(r"(?is)<(script|style).*?</\1>", " ", text)
    text = re.sub(r"(?s)<[^>]+>", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text[:MAX_CHARS] + (" [...tronqué]" if len(text) > MAX_CHARS else "")
