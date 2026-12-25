"""Compréhension locale de la question : domaine, forme, horizon et précautions."""

from __future__ import annotations

import re
import unicodedata
from dataclasses import asdict, dataclass, field

# Racines de mots, sans accents. Le poids 2 désigne un indice très net.
LEXIQUE = {
    "sentiments": {
        "amour": 2, "amoureu": 2, "sentiment": 2, "couple": 2, "mari": 1, "marier": 2, "mariage": 2, "epou": 1,
        "femme": 1, "copain": 2, "copine": 2, "compagn": 2, "conjoint": 2, "partenaire": 1, "rencontr": 1,
        "celibat": 2, "ex": 2, "rupture": 2, "seduire": 2, "coeur": 1, "aime": 2, "aimer": 2, "fiance": 2,
        "romance": 2, "ame soeur": 2, "infidel": 2, "separation": 1, "divorce": 1},
    "travail": {
        "travail": 2, "professionnel": 2, "emploi": 2, "job": 2, "poste": 2, "carriere": 2, "patron": 2,
        "chef": 1, "collegue": 2, "entretien": 1, "embauch": 2, "promotion": 2, "entreprise": 1, "metier": 2,
        "bureau": 1, "mission": 1, "client": 1, "concours": 1, "examen": 1, "diplome": 1, "etude": 1,
        "formation": 1, "demission": 2, "licenci": 2, "chomage": 2, "reconversion": 2, "stage": 1},
    "finances": {
        "argent": 2, "financ": 2, "budget": 2, "dette": 2, "salaire": 1, "credit": 2, "achat": 1, "acheter": 1,
        "vendre": 1, "vente": 1, "invest": 2, "epargne": 2, "heritage": 1, "revenu": 2, "banque": 2,
        "pret": 1, "economi": 1, "loyer": 1, "impot": 2, "gagner": 1},
    "famille": {
        "famille": 2, "familial": 2, "mere": 2, "pere": 2, "parent": 2, "enfant": 2, "fils": 2, "fille": 1,
        "frere": 2, "soeur": 2, "grand-mere": 2, "grand-pere": 2, "maison": 1, "foyer": 1, "demenag": 1,
        "maman": 2, "papa": 2, "beau-": 1, "belle-": 1},
    "relations": {
        "ami": 2, "amie": 2, "amis": 2, "amies": 2, "amiti": 2, "voisin": 2, "entourage": 2, "relation": 1,
        "dispute": 1, "conflit": 1, "reconcili": 1, "confiance": 1, "groupe": 1, "trahi": 1},
    "spirituel": {
        "spiritu": 2, "ame": 1, "chemin": 1, "sens de ma vie": 2, "meditation": 2, "interieur": 1, "evoluer": 1,
        "epanou": 1, "developpement personnel": 2, "moi-meme": 1, "eveil": 2, "bloqu": 1, "guerir": 1},
}
# Mots trop courts ou ambigus pour être cherchés comme simples débuts de mots.
MOTS_ENTIERS = {"ex", "ami", "amie", "amis", "amies", "ame", "mari", "job", "pret", "mere", "pere", "aime",
                "fils", "fille", "femme", "chef", "papa", "maman", "stage"}
FERMEE = re.compile(
    r"^(est[- ]ce qu|vais[- ]je|va[- ]t|dois[- ]je|puis[- ]je|suis[- ]je|ai[- ]je|sera[- ]t|serai[- ]je|"
    r"peut[- ](il|elle|on)|faut[- ]il|aurai[- ]je|(il|elle)s? (va|vont|m'aime|reviendra)|y a[- ]t)")
CHOIX = re.compile(r"\bou bien\b|\bsoit\b.+\bsoit\b|\bentre\b.+\bet\b|\b(choisir|choix|hesite|dilemme|preferer)\b|\w+ ou \w+")
HORIZONS = [
    (r"aujourd'?hui|ce jour|cette journee", "la journée"),
    (r"demain|cette semaine|semaine prochaine|prochains jours", "les prochains jours"),
    (r"ce mois|mois prochain|prochaines semaines", "les prochaines semaines"),
    (r"prochains mois|trimestre|saison|printemps|\bete\b|automne|hiver", "les prochains mois"),
    (r"cette annee|annee prochaine|d'ici un an|20\d\d|prochaine annee", "l'année"),
    (r"avenir|futur|long terme|un jour|prochaines annees", "le long terme"),
]
DETRESSE = re.compile(
    r"suicid|me tuer|mettre fin a (ma vie|mes jours)|en finir|envie de mourir|veux mourir|plus envie de vivre|"
    r"me faire du mal|disparaitre pour toujours")
SANTE = re.compile(
    r"\b(maladie|cancer|tumeur|symptome\w*|diagnostic|enceinte|grossesse|operation|chirurg\w+|traitement|"
    r"medicament\w*|sante|malad\w*|depression|guerir|guerison|medecin|hopital|mourir|deces|mort)\b")
JURIDIQUE = re.compile(r"\b(proces|tribunal|avocat|juge|plainte|garde des enfants|prud'?hom\w*|divorce)\b")
TIERS = re.compile(
    r"\b(que|qu'est-ce qu['e]?|est-ce qu['e]?)\s*(il|elle|mon ex|ma|mon)?\s*(pense|ressent|eprouve)|"
    r"\bpense[- ]t[- ]|m'aime|me trompe|ses (sentiments|intentions|pensees)")
TRANCHER_ARGENT = re.compile(r"\b(invest\w*|bourse|crypto\w*|bitcoin|actions?|placement\w*|parier|loto|casino)\b")


def normaliser(texte: str) -> str:
    texte = texte.lower().replace("œ", "oe").replace("’", "'")
    return "".join(c for c in unicodedata.normalize("NFD", texte) if unicodedata.category(c) != "Mn").strip()


@dataclass
class Contexte:
    question: str
    domaine: str = "general"
    scores: dict = field(default_factory=dict)
    forme: str = "ouverte"  # ouverte, fermee, choix
    horizon: str | None = None
    precautions: list[str] = field(default_factory=list)
    detresse: bool = False

    def en_dict(self) -> dict:
        return asdict(self)


def analyser_question(question: str) -> Contexte:
    texte = normaliser(question)
    contexte = Contexte(question.strip())
    if not texte:
        return contexte
    scores = {}
    for domaine, mots in LEXIQUE.items():
        total = 0
        for mot, poids in mots.items():
            fin = r"\b" if mot in MOTS_ENTIERS else ""
            if re.search(rf"\b{re.escape(mot)}{fin}", texte):
                total += poids
        if total:
            scores[domaine] = total
    contexte.scores = scores
    if scores:
        contexte.domaine = max(scores, key=scores.get)
    if FERMEE.search(texte):
        contexte.forme = "fermee"
    if CHOIX.search(texte):
        contexte.forme = "choix"
    contexte.horizon = next((nom for motif, nom in HORIZONS if re.search(motif, texte)), None)
    contexte.detresse = bool(DETRESSE.search(texte))
    if SANTE.search(texte):
        contexte.precautions.append(
            "Les cartes ne donnent aucun avis médical : pour une question de santé, adressez-vous à un professionnel.")
    if JURIDIQUE.search(texte):
        contexte.precautions.append(
            "Cette lecture ne remplace pas l'avis d'un professionnel du droit.")
    if TRANCHER_ARGENT.search(texte):
        contexte.precautions.append(
            "Ne fondez aucune décision financière sur un tirage de cartes.")
    if TIERS.search(texte):
        contexte.precautions.append(
            "Un tirage ne révèle pas les pensées d'une autre personne : il éclaire votre propre regard sur elle.")
    return contexte


def recommander(contexte: Contexte) -> list[dict]:
    """Méthodes adaptées, de la plus pertinente à la moins pertinente, avec leur raison."""
    d, texte = contexte.domaine, normaliser(contexte.question)
    choix: list[tuple[str, str]] = []
    if not texte:
        return [{"id": "carte_du_jour", "raison": "Sans question précise, une carte donne un thème à méditer."}]
    if re.search(r"aujourd'?hui|journee", texte):
        choix.append(("carte_du_jour", "Votre question porte sur la journée."))
    if contexte.forme == "choix":
        choix.append(("choix", "Vous comparez deux possibilités."))
    if contexte.forme == "fermee":
        choix.append(("oui_non", "Votre question appelle une réponse par oui ou non."))
    if d == "sentiments":
        if re.search(r"rencontr|celibat|ame soeur", texte):
            choix.append(("rencontre", "Votre question évoque une rencontre."))
        if re.search(r"couple|mari\b|femme|compagn|conjoint|copain|copine|relation", texte):
            choix.append(("couple", "Votre question concerne une relation à deux."))
    if re.search(r"personnalite|qui suis[- ]je|mon caractere", texte):
        choix.append(("personnalite", "Vous cherchez un portrait symbolique."))
    if re.search(r"projet", texte):
        choix.append(("projet", "Votre question concerne un projet."))
    if contexte.horizon in ("les prochains mois", "l'année", "les prochaines semaines", "le long terme"):
        choix.append(("croix", f"La croix montre une évolution, ici sur {contexte.horizon}."))
    if re.search(r"evolu|devenir|suite", texte):
        choix.append(("croix", "La croix distingue la situation, son évolution et un conseil."))
    theme = {"sentiments": "amour", "travail": "travail", "finances": "finances", "famille": "famille",
             "spirituel": "evolution"}.get(d)
    if theme:
        choix.append((theme, "Ce tirage est construit pour ce domaine."))
        choix.append(("methode_six", "Une carte thème fixe le domaine au centre du tirage."))
    choix.append(("croix", "Une vue équilibrée pour une question ouverte."))
    choix.append(("trois_cartes", "Une lecture courte pour commencer."))
    vus, resultat = set(), []
    for identifiant, raison in choix:
        if identifiant not in vus:
            vus.add(identifiant)
            resultat.append({"id": identifiant, "raison": raison})
    return resultat[:3]


def carte_theme(jeu, contexte: Contexte) -> int | None:
    """Carte thème de la méthode des six, selon le sujet de la question."""
    texte, themes = normaliser(contexte.question), jeu.cartes_theme
    if re.search(r"examen|concours|diplome|dossier", texte):
        cle = "examens"
    elif JURIDIQUE.search(texte):
        cle = "justice"
    elif SANTE.search(texte):
        cle = "sante"
    else:
        cle = {"relations": "sentiments"}.get(contexte.domaine, contexte.domaine)
    return themes.get(cle)
