"""Suivi dans le temps : comparaison de deux tirages et cartes qui reviennent pour une même personne."""

from __future__ import annotations

from collections import Counter
from datetime import datetime


def _actives(analyse: dict) -> list[dict]:
    return [c for c in analyse["cartes"] if c["nature"] != "theme"]


def duree(debut: str, fin: str) -> str:
    jours = (datetime.fromisoformat(fin).date() - datetime.fromisoformat(debut).date()).days
    if jours <= 0:
        return "le même jour"
    if jours == 1:
        return "un jour plus tard"
    if jours < 14:
        return f"{jours} jours plus tard"
    if jours < 60:
        return f"{round(jours / 7)} semaines plus tard"
    if jours < 700:
        return f"{round(jours / 30.4)} mois plus tard"
    return f"{round(jours / 365.25)} ans plus tard"


def comparer(avant: dict, apres: dict, date_avant: str, date_apres: str) -> dict:
    """Ce qui revient, ce qui apparaît et la façon dont la tonalité évolue. Aucune valeur prédictive."""
    a, b = {c["numero"]: c for c in _actives(avant)}, {c["numero"]: c for c in _actives(apres)}
    ecart = apres["moyenne"] - avant["moyenne"]
    if ecart > 0.4:
        evolution, phrase = "plus légère", "La tonalité du nouveau tirage est plus légère que celle du précédent."
    elif ecart < -0.4:
        evolution, phrase = "plus exigeante", "La tonalité du nouveau tirage est plus exigeante que celle du précédent."
    else:
        evolution, phrase = "proche", "La tonalité reste proche de celle du tirage précédent."
    communes = [{"numero": n, "nom": b[n]["nom"], "avant": a[n]["titre"], "apres": b[n]["titre"],
                 "deplacee": a[n]["titre"] != b[n]["titre"]} for n in b if n in a]
    return {
        "date": date_avant, "delai": duree(date_avant, date_apres), "evolution": evolution, "phrase": phrase,
        "communes": communes, "nouvelles": [c["nom"] for n, c in b.items() if n not in a],
        "disparues": [c["nom"] for n, c in a.items() if n not in b],
        "moyenne_avant": avant["moyenne"], "moyenne_apres": apres["moyenne"], "question": avant["question"],
        "memes_themes": sorted(set(avant["dominants"]) & set(apres["dominants"])),
    }


def recurrences(analyses: list[dict], minimum: int = 2) -> list[dict]:
    """Cartes sorties plusieurs fois, avec la fréquence que le seul hasard donnerait en moyenne."""
    compte: Counter = Counter()
    noms, attendu = {}, 0.0
    for analyse in analyses:
        cartes = {c["numero"]: c["nom"] for c in _actives(analyse)}
        noms.update(cartes)
        compte.update(cartes.keys())
        attendu += len(cartes) / 61
    return [{"numero": n, "nom": noms[n], "fois": k, "tirages": len(analyses), "hasard": round(attendu, 1)}
            for n, k in compte.most_common() if k >= minimum and k > attendu]
