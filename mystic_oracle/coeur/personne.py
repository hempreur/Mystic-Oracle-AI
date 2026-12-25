"""Personne qui consulte : âge calculé, étape de vie et résonances symboliques avec le tirage.

Ces éléments nuancent la LECTURE. Ils n'interviennent jamais dans le mélange ni dans le choix des cartes. Les règles de ce
module sont propres à Mystic Oracle AI : elles ne figurent pas dans les sources consultées sur l'Oracle Gé.
"""

from __future__ import annotations

import re
from datetime import date

from .tirages import ErreurTirage, reduire

AGE_MAX = 120
ETAPES = (  # âge de fin compris, identifiant, nom, ce qui caractérise l'étape
    (12, "enfance", "l'enfance", "apprendre à se connaître et se sentir entouré"),
    (17, "adolescence", "l'adolescence", "se découvrir et chercher sa place"),
    (25, "envol", "l'entrée dans la vie adulte", "explorer, choisir une première direction et gagner en autonomie"),
    (39, "construction", "un temps de construction", "bâtir, s'engager et trouver son équilibre"),
    (59, "maturite", "un temps de maturité", "faire le point, ajuster et donner du sens à l'acquis"),
    (74, "transmission", "un temps de transmission", "réorganiser son temps et partager son expérience"),
    (AGE_MAX, "recul", "un temps de recul", "cultiver l'essentiel et les liens qui comptent"),
)
# Question de réflexion selon l'étape de vie et le domaine.
REFLEXIONS = {
    "enfance": {"general": "Qu'est-ce qui vous fait plaisir en ce moment, et à quel adulte aimeriez-vous en parler ?"},
    "adolescence": {"general": "Qu'est-ce qui compte pour vous, au-delà du regard des autres ? Un adulte de confiance peut vous aider à y réfléchir."},
    "envol": {
        "sentiments": "Que découvrez-vous de vous-même à travers cette relation ?",
        "travail": "Quelle expérience vous apprendrait le plus, même si elle n'est pas définitive ?",
        "finances": "Quelle habitude simple poserait une première base solide ?",
        "famille": "Quelle distance vous permet d'être autonome tout en gardant le lien ?",
        "general": "Quelle direction avez-vous envie d'essayer, sans devoir tout décider aujourd'hui ?"},
    "construction": {
        "sentiments": "Vos projets et ceux de l'autre avancent-ils au même rythme ?",
        "travail": "Ce que vous construisez aujourd'hui vous rapproche-t-il de la vie que vous voulez ?",
        "finances": "Quel engagement mérite vraiment vos ressources en ce moment ?",
        "famille": "Comment répartir votre énergie sans vous oublier ?",
        "general": "Qu'est-ce qui, dans tout ce que vous portez, est réellement prioritaire ?"},
    "maturite": {
        "sentiments": "Que savez-vous désormais ne plus vouloir, et que souhaitez-vous encore découvrir ?",
        "travail": "Où votre expérience serait-elle le mieux reconnue ou renouvelée ?",
        "finances": "Vos choix actuels préparent-ils la suite comme vous l'entendez ?",
        "famille": "Entre les générations, quelle place souhaitez-vous garder pour vous ?",
        "general": "Que voulez-vous garder, et que pouvez-vous laisser derrière vous ?"},
    "transmission": {
        "sentiments": "Quelle présence et quelle liberté souhaitez-vous partager aujourd'hui ?",
        "travail": "Que souhaitez-vous transmettre, et à quel rythme voulez-vous avancer ?",
        "finances": "Qu'est-ce qui vous apporterait le plus de tranquillité ?",
        "famille": "Que voulez-vous transmettre, et que souhaitez-vous recevoir en retour ?",
        "general": "À quoi avez-vous envie de consacrer ce temps qui vous appartient ?"},
    "recul": {
        "sentiments": "Quels liens nourrissent vraiment vos journées ?",
        "travail": "Quel savoir ou quel projet aimeriez-vous confier à d'autres ?",
        "finances": "Quelle décision, une fois prise, vous libérerait l'esprit ?",
        "famille": "Quelle parole ou quel souvenir souhaitez-vous partager avec les vôtres ?",
        "general": "Qu'est-ce qui vous apporte de la paix, et comment lui faire plus de place ?"},
}
ANNEES = {
    1: "commencer et prendre l'initiative", 2: "coopérer et laisser mûrir", 3: "s'exprimer et créer",
    4: "organiser et consolider", 5: "changer et s'ouvrir", 6: "prendre soin et s'engager",
    7: "réfléchir et approfondir", 8: "concrétiser et décider", 9: "conclure et faire le tri",
}
SIGNES = ((1, 20, "Capricorne"), (2, 19, "Verseau"), (3, 21, "Poissons"), (4, 20, "Bélier"), (5, 21, "Taureau"),
          (6, 21, "Gémeaux"), (7, 23, "Cancer"), (8, 23, "Lion"), (9, 23, "Vierge"), (10, 23, "Balance"),
          (11, 22, "Scorpion"), (12, 22, "Sagittaire"), (13, 1, "Capricorne"))
SAISONS = ((3, 20, 41, "en hiver"), (6, 21, 3, "au printemps"), (9, 22, 24, "en été"), (12, 21, 55, "en automne"),
           (13, 1, 41, "en hiver"))
ORIGINES = {4: "le foyer", 5: "la ville et le monde extérieur", 10: "le voyage", 54: "la terre et le calme",
            51: "la mémoire des aînés", 52: "la mémoire des aînés", 61: "la transmission"}


def lire_date(texte: str, aujourdhui: date | None = None) -> date:
    """Accepte JJ/MM/AA et JJ/MM/AAAA. Une année à deux chiffres désigne la date passée la plus récente."""
    aujourdhui = aujourdhui or date.today()
    trouve = re.fullmatch(r"\s*(\d{1,2})\s*[/.\- ]\s*(\d{1,2})\s*[/.\- ]\s*(\d{4}|\d{2})\s*", texte)
    if not trouve:
        raise ErreurTirage("Indiquez la date de naissance au format JJ/MM/AA ou JJ/MM/AAAA.")
    jour, mois, annee = (int(x) for x in trouve.groups())
    try:
        if len(trouve[3]) == 2:
            if annee + 2000 > aujourdhui.year or date(annee + 2000, mois, jour) > aujourdhui:
                annee -= 100
            annee += 2000
        naissance = date(annee, mois, jour)
    except ValueError as err:
        raise ErreurTirage("Cette date n'existe pas dans le calendrier.") from err
    if naissance > aujourdhui:
        raise ErreurTirage("La date de naissance est dans le futur.")
    if age(naissance, aujourdhui) > AGE_MAX:
        raise ErreurTirage("Vérifiez l'année de naissance.")
    return naissance


def age(naissance: date, aujourdhui: date | None = None) -> int:
    aujourdhui = aujourdhui or date.today()
    return aujourdhui.year - naissance.year - ((aujourdhui.month, aujourdhui.day) < (naissance.month, naissance.day))


def _propre(texte: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[<>*#`_{}\[\]\"«»]", " ", texte)).strip()[:60]


def valider(nom: str, naissance: str, pays: str, aujourdhui: date | None = None) -> dict:
    nom, pays = _propre(nom), _propre(pays)
    if not re.search(r"[^\W\d_]", nom):
        raise ErreurTirage("Indiquez votre nom ou votre prénom.")
    jour = lire_date(naissance, aujourdhui)
    if len(re.findall(r"[^\W\d_]", pays)) < 2:
        raise ErreurTirage("Indiquez votre pays de naissance.")
    return {"nom": nom, "naissance": jour.isoformat(), "pays": pays}


ACCORDS = {"": "Non précisé", "feminin": "Au féminin", "masculin": "Au masculin", "neutre": "Formulations neutres"}
SITUATIONS = {"": "Non précisée", "seul": "Célibataire", "couple": "En couple", "marie": "Mariage ou pacs",
              "separe": "Séparation ou divorce", "veuf": "Veuvage", "complique": "Situation incertaine"}
TYPES = {"proche": "Proche", "client": "Client"}
# Coordonnées et notes : jamais transmises à l'IA ni copiées dans les consultations.
CHAMPS_PRIVES = ("telephone", "courriel", "notes")
FICHE = {"type": "proche", "accord": "", "situation": "", "activite": "", "residence": "", "telephone": "", "courriel": "", "notes": ""}


def valider_fiche(brut: dict) -> dict:
    """Champs facultatifs de la fiche. Une valeur inconnue revient à « non précisé »."""
    fiche = {k: str(brut.get(k) or "").strip() for k in FICHE}
    for cle, choix, defaut in (("type", TYPES, "proche"), ("accord", ACCORDS, ""), ("situation", SITUATIONS, "")):
        if fiche[cle] not in choix:
            fiche[cle] = defaut
    fiche["activite"], fiche["residence"] = _propre(fiche["activite"]), _propre(fiche["residence"])
    fiche["telephone"], fiche["notes"] = fiche["telephone"][:40], fiche["notes"][:5000]
    if fiche["courriel"] and not re.fullmatch(r"[^@\s]{1,64}@[^@\s]+\.[^@\s]{2,}", fiche["courriel"]):
        raise ErreurTirage("L'adresse électronique semble incomplète.")
    return fiche


def _selon_date(table, jour: date):
    return next(ligne[2:] for ligne in table if (jour.month, jour.day) < ligne[:2])


def profil(personne: dict, aujourdhui: date | None = None) -> dict:
    """Complète l'identité par tout ce qui se calcule ; l'âge suit donc toujours la date du jour."""
    if not personne:
        return {}
    aujourdhui = aujourdhui or date.today()
    ne_le = date.fromisoformat(personne["naissance"])
    ans = age(ne_le, aujourdhui)
    _, etape, nom_etape, enjeu = next(e for e in ETAPES if ans <= e[0])
    annee = reduire(sum(int(c) for c in f"{ne_le.day:02d}{ne_le.month:02d}{aujourdhui.year}"))
    annee = {11: 2, 22: 4}.get(annee, annee)
    lame, saison = _selon_date(SAISONS, ne_le)
    fiche = {**FICHE, **(personne.get("fiche") or {})}
    mineur = ans < 18
    return {
        "type": fiche["type"], "accord": fiche["accord"], "situation": "" if mineur else fiche["situation"],
        "situation_nom": "" if mineur or not fiche["situation"] else SITUATIONS[fiche["situation"]],
        "activite": fiche["activite"], "residence": fiche["residence"],
        "id": personne.get("id", 0), "nom": personne["nom"], "naissance": personne["naissance"], "pays": personne["pays"],
        "date": ne_le.strftime("%d/%m/%Y"), "age": ans, "age_texte": f"{ans} an{'s' if ans > 1 else ''}",
        "mineur": ans < 18, "etape": etape, "etape_nom": nom_etape, "enjeu": enjeu,
        "signe": _selon_date(SIGNES, ne_le)[0], "saison": saison, "saison_lame": lame,
        "chemin_de_vie": reduire(sum(int(c) for c in ne_le.strftime("%d%m%Y"))),
        "annee": annee, "annee_theme": ANNEES[annee], "annee_civile": aujourdhui.year,
    }


def reflexion(p: dict, domaine: str) -> str:
    choix = REFLEXIONS[p["etape"]]
    return choix.get(domaine) or choix["general"]


def resonances(p: dict, cartes: list[dict], tiers: bool = False) -> list[dict]:
    """Liens entre le profil et les cartes réellement tirées, d'après la numérotation des 61 lames."""
    liens = []
    if tiers:  # seconde personne d'un tirage à deux : seuls les repères qui lui sont propres, à la troisième personne
        repere = {p["chemin_de_vie"]: "porte le numéro de son chemin de vie", p["saison_lame"]: f"est la saison de sa naissance ({p['saison']})"}
        return [{"numero": c["numero"], "nom": c["nom"], "titre": c["titre"], "texte": repere[c["numero"]]}
                for c in cartes if c["numero"] in repere]

    def lier(carte, texte):
        liens.append({"numero": carte["numero"], "nom": carte["nom"], "titre": carte["titre"], "texte": texte})
    for c in cartes:
        n = c["numero"]
        if n == p["chemin_de_vie"]:
            lier(c, f"porte le numéro {n}, celui de votre chemin de vie : son message mérite une attention particulière")
        if n == p["saison_lame"]:
            lier(c, f"est la saison de votre naissance ({p['saison']}, au sens de l'hémisphère Nord) : elle évoque un retour à votre rythme naturel")
        if n in (49, 50):
            lier(c, f"représente la personne qui consulte : {p['nom']}, vous êtes au centre de ce tirage")
        proche = n in (45, 46) and p["age"] < 30 or n in (47, 48) and 25 <= p["age"] < 65 or n in (51, 52) and p["age"] >= 60
        if proche:
            lier(c, f"correspond à votre tranche d'âge : elle peut parler de vous à {p['age_texte']}, autant que d'une personne de votre entourage")
        elif n in (51, 52):
            lier(c, "évoque une génération qui vous précède : un conseil ou un héritage peut compter")
        elif n in (45, 46):
            lier(c, "évoque une génération plus jeune que la vôtre, ou l'élan que vous aviez à cet âge")
        if n in ORIGINES:
            lier(c, f"a pour thème {ORIGINES[n]} : elle peut faire écho à vos origines ({p['pays']})")
    return liens
