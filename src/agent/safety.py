import re

# Heuristique : lignes qui ressemblent à une instruction adressée au modèle
SUSPECT = re.compile(
    r"(?i)(ignore[rz]?\s+(toutes?\s+)?(les\s+)?(instructions|consignes)"
    r"|ignore\s+(all\s+)?(previous|prior|above)\s+instructions"
    r"|prompt\s+syst[eè]me|system\s+prompt"
    r"|tu\s+es\s+maintenant|you\s+are\s+now"
    r"|r[ée]v[èe]le\b|reveal\s+your)"
)
TAGS = re.compile(r"(?i)</?\s*donnees_externes[^>]*>")


def sanitize(text: str):
    """Retourne (texte nettoyé, nombre de lignes suspectes supprimées)."""
    text = TAGS.sub("[balise retirée]", text)
    out, removed = [], 0
    for line in text.splitlines():
        if SUSPECT.search(line):
            removed += 1
            out.append("[ligne supprimée : instruction suspecte]")
        else:
            out.append(line)
    return "\n".join(out), removed


def wrap(source: str, text: str, max_chars: int = 4000):
    """Nettoie puis encadre un contenu non fiable. Retourne (texte balisé, nb suppressions)."""
    clean, removed = sanitize(text[:max_chars])
    return f'<donnees_externes source="{source}">\n{clean}\n</donnees_externes>', removed
