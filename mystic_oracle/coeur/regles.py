"""Moteur symbolique : relie cartes, emplacements, voisinage et question.

Il produit une analyse structurée, transmise à l'IA locale comme seule source de faits, et sait aussi
rédiger une lecture complète lorsque aucun modèle n'est disponible.
"""

from __future__ import annotations

import math
from collections import Counter
from itertools import combinations

from .cartes import DOMAINES, JeuDeCartes
from .contexte import Contexte
from .personne import reflexion, resonances
from .session import CarteTiree

TITRES = {
    "reponse": "Réponse à votre question", "cartes": "Analyse individuelle",
    "personnel": "Votre profil dans ce tirage",
    "deux": "Vos deux profils", "suivi": "Depuis votre dernier tirage",
    "associations": "Associations importantes", "situation": "Situation actuelle",
    "favorables": "Influences favorables", "vigilance": "Obstacles et points de vigilance",
    "evolution": "Évolution possible", "temporalite": "Temporalité",
    "conseils": "Conseils et réflexion", "synthese": "Synthèse finale",
}
NIVEAUX = {
    "rapide": {"nom": "Rapide", "sections": ("reponse", "suivi", "cartes", "synthese")},
    "standard": {"nom": "Standard", "sections": (
        "reponse", "suivi", "cartes", "personnel", "deux", "associations", "favorables", "vigilance", "temporalite", "conseils", "synthese")},
    "approfondie": {"nom": "Approfondie", "sections": tuple(TITRES)},
    "expert": {"nom": "Expert", "sections": tuple(TITRES)},
}
AVERTISSEMENT = ("Lecture symbolique destinée à la réflexion et au divertissement : "
                 "elle n'annonce rien de certain et ne remplace aucun avis professionnel.")
ROLES_FAVORABLES = {"favorable", "option_a", "option_b"}
ROLES_OBSTACLES = {"obstacle", "option_a_limite", "option_b_limite"}
ROLES_FUTURS = {"futur", "evolution"}
VOISINAGE = 1.5


def ton(polarite: float) -> str:
    return "favorable" if polarite > 0.4 else "defavorable" if polarite < -0.4 else "neutre"


def _minuscule(texte: str) -> str:
    return texte[:1].lower() + texte[1:] if texte else texte


def _voisins(a: dict, b: dict, lecture: str | None) -> bool:
    if a["position"] == b["position"]:
        return True
    if a["nature"] == "theme" or b["nature"] == "theme":
        return True
    distance = math.dist((a["x"], a["y"]), (b["x"], b["y"]))
    if lecture == "grille":
        return distance <= 1.01
    return distance <= VOISINAGE or abs(a["position"] - b["position"]) == 1


def _texte_carte(carte: dict, role: str, domaine: str, envers: bool, regle: str | None) -> str:
    """Choisit ce que la carte dit à CET emplacement, dans CE domaine."""
    sens, conseil = carte["significations"], carte["conseil"]
    lecture = carte["interpretations"].get(domaine) or carte["interpretations"]["general"] or sens["neutre"]
    if role in ROLES_OBSTACLES:
        texte = sens["defavorable"] or lecture
    elif role in ROLES_FAVORABLES:
        texte = f"{lecture} {sens['positif']}" if carte["polarite"] >= 0 else sens["positif"] or lecture
    elif role == "conseil":
        texte = conseil or lecture
    elif role == "trait":
        texte = sens["positif"]
        if sens["defavorable"]:
            texte += f" En excès : {_minuscule(sens['defavorable'])}"
    else:
        texte = lecture
    if envers:
        if regle:
            texte = f"{texte} {regle}"
        elif sens["defavorable"]:
            texte = f"{texte} Renversée (lecture personnalisée) : {_minuscule(sens['defavorable'])}"
    return texte.strip() or "Aucune signification n'est renseignée pour cette carte dans ce jeu."


# Pour une personne mineure, la lame 15 est lue comme l'équilibre des contraires.
_ADAPTATION_MINEUR = {
    "nom": "Les Symboles Sexuels", "mots_cles": ["contraires", "équilibre", "complémentarité"], "temporel": None,
    "symbolique": "Un signe solaire et un signe lunaire : deux forces différentes qui se complètent.",
    "conseil": "Cherchez l'équilibre entre deux envies opposées.",
    "significations": {"positif": "Des différences qui se complètent.", "defavorable": "Des envies contraires qui tiraillent.",
                       "neutre": "Deux forces cherchent leur équilibre."},
    "interpretations": {"general": "Deux forces différentes cherchent leur équilibre."},
}


def _carte_adaptee(jeu: JeuDeCartes, numero: int, mineur: bool) -> dict:
    carte = jeu.carte(numero)
    if mineur and carte["nom"] == _ADAPTATION_MINEUR["nom"]:
        return {**carte, **_ADAPTATION_MINEUR}
    return carte


def analyser(jeu: JeuDeCartes, methode: dict, tirees: list[CarteTiree], contexte: Contexte, personne: dict | None = None,
             partenaire: dict | None = None, suivi: dict | None = None, retours: list[dict] | None = None) -> dict:
    """Analyse complète d'un tirage, sans aucun texte inventé. `personne` est un profil calculé par personne.profil."""
    personne = personne or {}
    partenaire = partenaire or {}
    mineur = personne.get("mineur", False) or partenaire.get("mineur", False)
    domaine = contexte.domaine
    if domaine == "general" and methode.get("domaine"):
        domaine = methode["domaine"]
    emplacements = {p["n"]: p for p in methode["positions"]}
    par_position = methode.get("domaines_positions") or {}
    lignes = []
    for tiree in tirees:
        carte = _carte_adaptee(jeu, tiree.numero, mineur)
        place = emplacements.get(tiree.position, {"titre": "Carte thème", "role": "theme", "x": 0, "y": 0})
        dom = par_position.get(str(tiree.position), domaine)
        if mineur and dom == "sentiments":
            dom = "relations"  # affection et amitié plutôt que vie amoureuse
        documentee = carte["orientation"]["regle_documentee"]
        polarite = carte["polarite"]
        regle = None
        if tiree.envers:
            if documentee:
                polarite, regle = carte["orientation"]["polarite_envers"], carte["orientation"]["envers"]
            else:
                polarite = min(polarite, 0) - 1 if polarite <= 0 else 0
        titre = place["titre"]
        if tiree.nature == "complementaire":
            titre = f"Complément de « {titre} »" if tiree.position else "Complément du tirage"
        elif tiree.nature == "recouvrement":
            titre = f"Recouvre « {titre} »"
        lignes.append({
            "numero": tiree.numero, "nom": carte["nom"], "categorie": carte["categorie"],
            "position": tiree.position, "ordre": tiree.ordre, "nature": tiree.nature, "titre": titre,
            "role": place["role"], "x": place["x"], "y": place["y"], "envers": tiree.envers,
            "domaine": dom, "base": polarite, "polarite": float(polarite), "influences": [],
            "mots_cles": carte["mots_cles"], "symbolique": carte["symbolique"], "conseil": carte["conseil"],
            "positif": carte["significations"]["positif"], "ombre": carte["significations"]["defavorable"],
            "temporel": carte["temporel"], "personnalisee": bool(carte.get("personnalisee")),
            "texte": _texte_carte(carte, place["role"], dom, tiree.envers, regle),
        })
    lecture = methode.get("lecture")
    associations, tensions = [], []
    for a, b in combinations(lignes, 2):
        proches = _voisins(a, b, lecture)
        paire = jeu.paires.get(frozenset((a["numero"], b["numero"])))
        if paire and not (mineur and any(x["nom"] == _ADAPTATION_MINEUR["nom"] for x in (a, b))):
            associations.append({"cartes": [a["numero"], b["numero"]], "noms": [a["nom"], b["nom"]],
                                 "titres": [a["titre"], b["titre"]], "tonalite": paire["tonalite"],
                                 "texte": paire["texte"], "statut": paire.get("statut", "personnalisee"),
                                 "sources": paire.get("sources", []), "voisines": proches})
        if proches:
            for source, cible in ((a, b), (b, a)):
                _influencer(jeu, source, cible)
            if a["base"] * b["base"] <= -2 and a["nature"] != "theme" and b["nature"] != "theme":
                tensions.append({"cartes": [a["numero"], b["numero"]], "noms": [a["nom"], b["nom"]],
                                 "titres": [a["titre"], b["titre"]]})
    associations.sort(key=lambda x: (not x["voisines"], x["statut"] != "documentee"))
    comptees = [c for c in lignes if c["nature"] != "theme"]
    tons = Counter(ton(c["polarite"]) for c in comptees)
    moyenne = sum(c["polarite"] for c in comptees) / max(1, len(comptees))
    themes = Counter(c["categorie"] for c in comptees)
    dominants = [jeu.categories.get(k, k) for k, v in themes.most_common(2) if v >= 2]
    # Les résonances reposent sur la numérotation des 61 lames : elles n'ont pas de sens pour un autre jeu.
    liens = resonances(personne, comptees) if personne and jeu.id.startswith("oracle61") else []
    return {
        "personne": personne, "partenaire": partenaire, "suivi": suivi or {},
        "resonances_partenaire": resonances(partenaire, comptees, True) if partenaire and jeu.id.startswith("oracle61") else [],
        "retours": [r for r in retours or [] if any(c["numero"] == r["numero"] for c in comptees)],
        "resonances": liens, "reflexion": reflexion(personne, domaine) if personne else "",
        "question": contexte.question, "domaine": domaine, "domaine_nom": DOMAINES[domaine],
        "forme": contexte.forme, "horizon": contexte.horizon, "precautions": contexte.precautions,
        "detresse": contexte.detresse, "methode": methode["nom"], "methode_id": methode["id"],
        "statut_methode": methode["statut"], "regle": methode["regle"], "lecture": lecture,
        "mode": methode.get("mode"), "cartes": lignes, "associations": associations, "tensions": tensions,
        "tons": {k: tons.get(k, 0) for k in ("favorable", "neutre", "defavorable")},
        "moyenne": round(moyenne, 2), "dominants": dominants, "tendance": _tendance(comptees),
        "temporalite": _temporalite(jeu, comptees), "oui_non": _oui_non(methode, comptees),
    }


def _influencer(jeu: JeuDeCartes, source: dict, cible: dict) -> None:
    regle = jeu.modificateurs.get(source["numero"])
    if not regle or cible["nature"] == "theme":
        return
    effet = regle["effet"]
    if effet == "adoucit" and cible["polarite"] < 0:
        cible["polarite"] = min(0.0, cible["polarite"] + 0.75)
    elif effet == "assombrit" and cible["polarite"] > 0:
        cible["polarite"] = max(0.0, cible["polarite"] - 0.5)
    elif effet == "amplifie":
        cible["polarite"] = max(-3.0, min(3.0, cible["polarite"] * 1.5))
    elif effet in ("ralentit", "date"):
        pass
    else:
        return
    cible["influences"].append({"nom": source["nom"], "effet": effet, "texte": regle["texte"]})


def _tendance(cartes: list[dict]) -> str:
    """Compare le début et la fin du tirage, uniquement si la méthode est chronologique."""
    debut = [c["polarite"] for c in cartes if c["role"] in ("passe", "situation", "soi")]
    fin = [c["polarite"] for c in cartes if c["role"] in ROLES_FUTURS | {"synthese"}]
    if not debut or not fin:
        return "non_applicable"
    ecart = sum(fin) / len(fin) - sum(debut) / len(debut)
    return "ascendante" if ecart > 0.6 else "descendante" if ecart < -0.6 else "stable"


def _temporalite(jeu: JeuDeCartes, cartes: list[dict]) -> list[str]:
    reperes = [f"{c['nom']} ({c['titre']}) : {c['temporel']}" for c in cartes if c["temporel"]]
    saisons = [c for c in sorted(cartes, key=lambda c: c["ordre"]) if c["numero"] in jeu.saisons["cartes"]]
    serie = meilleure = 1 if saisons else 0
    for a, b in zip(saisons, saisons[1:]):
        serie = serie + 1 if b["ordre"] - a["ordre"] == 1 else 1
        meilleure = max(meilleure, serie)
    if meilleure >= 2:
        duree = {2: "six mois", 3: "neuf mois"}.get(meilleure, "un an au moins")
        reperes.append(f"{meilleure} saisons se suivent : la durée symbolique s'étend à {duree} (règle issue de S1).")
    # Cartes placées entre deux saisons différentes (règle issue de S1).
    ordre = sorted(cartes, key=lambda c: c["ordre"])
    rangs = [i for i, c in enumerate(ordre) if c["numero"] in jeu.saisons["cartes"]]
    for i, j in zip(rangs, rangs[1:]):
        if j - i > 1 and jeu.saisons.get("entre"):
            milieu = ", ".join(c["nom"] for c in ordre[i + 1:j])
            reperes.append(f"{milieu} : entre {ordre[i]['nom']} et {ordre[j]['nom']}, donc symboliquement entre ces deux périodes (règle issue de S1).")
    return reperes


def _oui_non(methode: dict, cartes: list[dict]) -> dict | None:
    if methode.get("mode") != "oui_non":
        return None
    voix = Counter(ton(c["base"]) for c in cartes if c["nature"] == "principale")
    total = sum(voix.values())
    oui, non, neutre = voix["favorable"], voix["defavorable"], voix["neutre"]
    if oui * 2 > total:
        reponse, detail = "Plutôt oui", "la majorité des cartes est favorable"
    elif non * 2 > total:
        reponse, detail = "Plutôt non", "la majorité des cartes est défavorable"
    elif neutre * 2 > total:
        reponse, detail = "Incertain", "la majorité des cartes est neutre : la question gagne à être reformulée"
    elif oui == non:
        reponse, detail = "Incertain", "les tonalités s'équilibrent, ce qui suggère une stagnation"
    else:
        reponse, detail = "Incertain", "aucune tonalité n'obtient la majorité"
    return {"reponse": reponse, "detail": detail, "oui": oui, "non": non, "neutre": neutre}


def sections_utiles(analyse: dict, niveau: str) -> list[str]:
    """Écarte les rubriques que la méthode ou les cartes ne justifient pas."""
    roles = {c["role"] for c in analyse["cartes"]}
    presentes = {
        "personnel": bool(analyse.get("personne")), "deux": bool(analyse.get("partenaire")),
        "suivi": bool(analyse.get("suivi") or analyse.get("retours")),
        "associations": bool(analyse["associations"] or analyse["tensions"]),
        "situation": bool(roles & {"situation", "soi", "passe", "ligne", "libre"}),
        "favorables": any(ton(c["polarite"]) == "favorable" for c in analyse["cartes"]) or bool(roles & ROLES_FAVORABLES),
        "vigilance": any(ton(c["polarite"]) == "defavorable" for c in analyse["cartes"])
        or bool(roles & ROLES_OBSTACLES) or bool(analyse["tensions"]),
        "evolution": bool(roles & ROLES_FUTURS),
        "temporalite": bool(analyse["temporalite"]),
    }
    return [s for s in NIVEAUX[niveau]["sections"] if presentes.get(s, True)]


def carte_obstacle(analyse: dict) -> dict | None:
    cartes = [c for c in analyse["cartes"] if c["nature"] != "theme"]
    dediees = [c for c in cartes if c["role"] in ROLES_OBSTACLES]
    if dediees:
        return min(dediees, key=lambda c: c["polarite"])
    pire = min(cartes, key=lambda c: c["polarite"], default=None)
    return pire if pire and pire["polarite"] < 0 else None


def cartes_favorables(analyse: dict) -> list[dict]:
    cartes = [c for c in analyse["cartes"] if c["nature"] != "theme"]
    bonnes = [c for c in cartes if ton(c["polarite"]) == "favorable" and c["role"] not in ROLES_OBSTACLES]
    return sorted(bonnes, key=lambda c: (c["role"] not in ROLES_FAVORABLES, -c["polarite"]))


# --- Rédaction sans IA -------------------------------------------------------------------------------------

_INTRO = {
    "passe": "À l'origine de la situation : ", "futur": "Dans la tendance qui se dessine : ",
    "evolution": "Dans l'évolution possible : ", "obstacle": "Comme point de vigilance : ",
    "favorable": "Comme appui : ", "conseil": "En conseil : ", "soi": "À propos de vous : ",
    "autre": "Dans la manière dont vous percevez l'autre : ", "synthese": "En conclusion : ",
    "dominante": "Ce qui domine : ", "option_a": "Atout de l'option A : ", "option_b": "Atout de l'option B : ",
    "option_a_limite": "Limite de l'option A : ", "option_b_limite": "Limite de l'option B : ",
    "theme": "Le thème du tirage : ",
}


def _ligne_carte(c: dict, detail: bool) -> str:
    sens = " (à l'envers)" if c["envers"] else ""
    texte = f"**{c['nom']}**{sens}, {c['titre']}. {_INTRO.get(c['role'], '')}{_minuscule(c['texte']) if c['role'] in _INTRO else c['texte']}"
    if detail and c["symbolique"]:
        texte += f" *{c['symbolique']}*"
    for i in c["influences"] if detail else []:
        texte += f" {i['nom']}, à proximité, {i['texte']}."
    return f"- {texte}"


def _lignes_personnelles(analyse: dict) -> list[str]:
    p = analyse["personne"]
    lignes = [f"À {p['age_texte']}, vous traversez {p['etape_nom']}, où il s'agit souvent de {p['enjeu']}. "
              "C'est sous cet angle que les cartes sont lues ici."]
    lignes += [f"- **{r['nom']}** {r['texte']}." for r in analyse["resonances"][:5]]
    lignes.append(f"- Votre année personnelle {p['annee_civile']} porte le nombre {p['annee']} : {p['annee_theme']}. "
                  "Ce repère numérologique complète les cartes, il ne vient pas d'elles.")
    lignes.append(f"- Question à vous poser : {analyse['reflexion']}")
    return lignes


def _lignes_deux(analyse: dict) -> list[str]:
    a, b = analyse["personne"], analyse["partenaire"]
    lignes = [f"{a['nom']} ({a['age_texte']}) traverse {a['etape_nom']} ; {b['nom']} ({b['age_texte']}) traverse {b['etape_nom']}."]
    if a["etape"] == b["etape"]:
        lignes[0] += f" Vous partagez donc le même enjeu : {a['enjeu']}."
    else:
        lignes[0] += f" Vos enjeux diffèrent : d'un côté {a['enjeu']}, de l'autre {b['enjeu']}."
    lignes += [f"- Pour {b['nom']}, **{r['nom']}** {r['texte']}." for r in analyse["resonances_partenaire"]]
    lignes.append(f"- Ce tirage éclaire votre lien. Il ne dit pas ce que {b['nom']} pense ou ressent : le plus sûr reste d'en parler ensemble.")
    return lignes


def _lignes_suivi(analyse: dict) -> list[str]:
    s, lignes = analyse.get("suivi") or {}, []
    if s:
        lignes.append(f"Vous revenez sur cette question, {s['delai']}. {s['phrase']}")
        lignes += [f"- **{c['nom']}** revient : elle passe de « {c['avant']} » à « {c['apres']} »." if c["deplacee"]
                   else f"- **{c['nom']}** revient au même emplacement, « {c['apres']} » : son message insiste." for c in s["communes"]]
        if not s["communes"]:
            lignes.append("- Aucune carte ne revient : le tirage propose un regard entièrement nouveau.")
        if s["memes_themes"]:
            lignes.append(f"- Thème présent dans les deux tirages : {', '.join(s['memes_themes']).lower()}.")
    lignes += [f"- **{r['nom']}** est sortie {r['fois']} fois dans vos {r['tirages']} derniers tirages ; le hasard seul en donnerait "
               f"environ {str(r['hasard']).replace('.', ',')}." for r in analyse.get("retours", [])[:3]]
    return lignes


def _phrase_climat(analyse: dict) -> str:
    t, total = analyse["tons"], sum(analyse["tons"].values())
    moyenne = analyse["moyenne"]
    if moyenne >= 1:
        climat = "Le climat symbolique est nettement porteur"
    elif moyenne > 0.3:
        climat = "Le climat symbolique est plutôt encourageant, avec des réserves"
    elif moyenne >= -0.3:
        climat = "Le climat symbolique est partagé : rien n'est joué dans un sens ou dans l'autre"
    elif moyenne > -1:
        climat = "Le climat symbolique invite à la prudence"
    else:
        climat = "Le climat symbolique est exigeant et demande de se ménager"
    if total == 1:
        return climat + "."
    compte = [f"{n} {mot}{'s' if n > 1 else ''}" for n, mot in (
        (t["favorable"], "favorable"), (t["neutre"], "neutre"), (t["defavorable"], "difficile")) if n]
    return f"{climat} (sur {total} cartes : {', '.join(compte)})."


def rediger(analyse: dict, niveau: str = "standard") -> str:
    """Lecture complète issue de la base de connaissances et des règles, sans IA générative."""
    detail = niveau in ("approfondie", "expert")
    cartes = analyse["cartes"]
    actives = [c for c in cartes if c["nature"] != "theme"]
    blocs = []
    for section in sections_utiles(analyse, niveau):
        lignes: list[str] = []
        if section == "reponse":
            if analyse["oui_non"]:
                lignes.append(f"**{analyse['oui_non']['reponse']}** : {analyse['oui_non']['detail']}.")
            pivot = _pivot(actives)
            p = analyse.get("personne")
            adresse = f"{p['nom']}, à {p['age_texte']} : " if p else ""
            climat = _phrase_climat(analyse)
            lignes.append(adresse + (_minuscule(climat) if p else climat) + f" La carte qui répond le plus directement est **{pivot['nom']}** "
                          f"({pivot['titre']}) : {_minuscule(pivot['texte'])}")
            if analyse["horizon"]:
                lignes.append(f"Votre question porte sur {analyse['horizon']} : lisez ces indications comme des tendances.")
            if p and niveau == "rapide":
                lignes.append(analyse["reflexion"])
            lignes.extend(analyse["precautions"])
        elif section == "personnel":
            lignes = _lignes_personnelles(analyse)
        elif section == "deux":
            lignes = _lignes_deux(analyse)
        elif section == "suivi":
            lignes = _lignes_suivi(analyse)
        elif section == "cartes":
            lignes = [_ligne_carte(c, detail) for c in cartes]
        elif section == "associations":
            limite = 3 if niveau == "standard" else 12
            for a in analyse["associations"][:limite]:
                origine = "" if a["statut"] == "documentee" else " (association personnalisée)"
                distance = "" if a["voisines"] else " Les deux cartes sont éloignées : le lien est plus discret."
                lignes.append(f"- **{a['noms'][0]} + {a['noms'][1]}**{origine} : {a['texte']}{distance}")
            for t in analyse["tensions"][:3 if detail else 1]:
                lignes.append(f"- **{t['noms'][0]} / {t['noms'][1]}** : ces deux cartes se contredisent. L'une ouvre, "
                              f"l'autre retient ; l'équilibre se joue entre « {t['titres'][0]} » et « {t['titres'][1]} ».")
        elif section == "situation":
            choisies = [c for c in actives if c["role"] in ("passe", "situation", "soi", "ligne", "libre")][:4]
            lignes.append(" ".join(f"{c['nom']} évoque ceci : {_minuscule(c['texte'])}" for c in choisies))
            if analyse["dominants"]:
                lignes.append(f"Thème récurrent dans les cartes : {', '.join(analyse['dominants']).lower()}.")
        elif section == "favorables":
            lignes = [f"- **{c['nom']}** : {c['positif']}" for c in cartes_favorables(analyse)[:5]]
            if not lignes:
                lignes = [f"- **{c['nom']}** ({c['titre']}) : {c['positif']}" for c in actives if c["role"] in ROLES_FAVORABLES]
        elif section == "vigilance":
            cible = carte_obstacle(analyse)
            autres = [c for c in actives if ton(c["polarite"]) == "defavorable" and c is not cible]
            lignes = [f"- **{c['nom']}** : {c['ombre']}" for c in ([cible] if cible else []) + autres[:4]]
            if not lignes:
                lignes = ["Les cartes se contredisent plus qu'elles n'alertent : prenez le temps de peser les deux messages."]
        elif section == "evolution":
            sens = {"ascendante": "La fin du tirage est plus légère que son début : la situation peut s'alléger.",
                    "descendante": "La fin du tirage est plus exigeante que son début : mieux vaut consolider avant d'avancer.",
                    "stable": "Le tirage garde une tonalité constante du début à la fin."}.get(analyse["tendance"], "")
            lignes = [sens, *(f"- **{c['nom']}** : {c['texte']}" for c in actives if c["role"] in ROLES_FUTURS)]
        elif section == "temporalite":
            lignes = [f"- {t}" for t in analyse["temporalite"]]
            if any(i["effet"] == "ralentit" for c in actives for i in c["influences"]):
                lignes.append("- Une carte de lenteur invite à repousser ces repères.")
        elif section == "conseils":
            prioritaires = sorted(actives, key=lambda c: (c["role"] != "conseil", -abs(c["polarite"])))
            vus = []
            for c in prioritaires:
                if c["conseil"] and c["conseil"] not in vus:
                    vus.append(c["conseil"])
            lignes = [f"- {t}" for t in vus[:5 if detail else 3]]
        elif section == "synthese":
            lignes.append(_synthese(analyse, actives))
        blocs.append(f"## {TITRES[section]}\n" + "\n".join(x for x in lignes if x))
    return "\n\n".join(blocs)


def _pivot(actives: list[dict]) -> dict:
    priorite = ("synthese", "evolution", "futur", "dominante", "situation", "soi")
    for role in priorite:
        for c in reversed(actives):
            if c["role"] == role and c["nature"] == "principale":
                return c
    return max(actives, key=lambda c: abs(c["polarite"]))


def _synthese(analyse: dict, actives: list[dict]) -> str:
    haut = max(actives, key=lambda c: c["polarite"])
    bas = min(actives, key=lambda c: c["polarite"])
    conseil = next((c for c in actives if c["role"] == "conseil"), haut)
    if haut is bas:
        return f"{haut['nom']} résume ce tirage : {', '.join(haut['mots_cles'][:3])}. {conseil['conseil']}"
    if bas["polarite"] < 0:
        corps = (f"Le tirage tient entre {haut['nom']} ({', '.join(haut['mots_cles'][:2])}) et {bas['nom']} "
                 f"({', '.join(bas['mots_cles'][:2])}). ")
        corps += ("L'appui paraît plus fort que l'obstacle. " if analyse["moyenne"] > 0.3 else
                  "L'obstacle mérite d'être traité en premier. " if analyse["moyenne"] < -0.3 else
                  "Les deux forces s'équilibrent, et vos choix feront la différence. ")
    else:
        corps = f"Aucune carte ne s'oppose franchement ; {haut['nom']} donne le ton ({', '.join(haut['mots_cles'][:3])}). "
    return corps + conseil["conseil"]


def repondre(analyse: dict, demande: str, niveau: str = "standard") -> str:
    """Réponses aux questions complémentaires sans IA, à partir du tirage en cours."""
    from .contexte import normaliser
    texte = normaliser(demande)
    actives = [c for c in analyse["cartes"] if c["nature"] != "theme"]
    citees = [c for c in analyse["cartes"] if normaliser(c["nom"]) in texte
              or normaliser(c["nom"]).split("'")[-1].removeprefix("le ").removeprefix("la ").removeprefix("les ") in texte]
    if "tirer" in texte or "complementaire" in texte:
        return ("Oui. Utilisez le bouton « Carte complémentaire » : la carte est tirée au hasard parmi celles qui "
                "restent, et je ne peux ni la choisir ni l'influencer.")
    if "association" in texte or "ensemble" in texte or len(citees) == 2:
        liste = analyse["associations"]
        if citees:
            liste = [a for a in liste if any(c["nom"] in a["noms"] for c in citees)] or liste
        if liste:
            return "\n".join(f"- **{a['noms'][0]} + {a['noms'][1]}** : {a['texte']}" for a in liste[:4])
        if not citees:
            return "Aucune association répertoriée ne relie les cartes de ce tirage."
    if re_obstacle(texte):
        c = carte_obstacle(analyse)
        if c is None:
            return "Aucune carte de ce tirage ne signale un obstacle marqué."
        return f"**{c['nom']}** ({c['titre']}) représente le principal point de vigilance. {c['ombre']} {c['conseil']}"
    if "favorable" in texte or "positif" in texte or "atout" in texte:
        bonnes = cartes_favorables(analyse)
        if not bonnes:
            return "Aucune carte n'est franchement favorable, mais chacune garde une ressource : " + " ".join(
                c["positif"] for c in actives[:2])
        return "\n".join(f"- **{c['nom']}** ({c['titre']}) : {c['positif']}" for c in bonnes[:4])
    if "reformul" in texte or "synthese" in texte or "resum" in texte:
        return f"{_phrase_climat(analyse)} {_synthese(analyse, actives)}"
    if analyse.get("personne") and any(m in texte for m in ("profil", "mon age", "naissance", "me concerne", "pour moi")):
        return "\n".join(_lignes_personnelles(analyse))
    if (analyse.get("suivi") or analyse.get("retours")) and any(m in texte for m in ("dernier tirage", "derniere fois", "change", "revient", "evolue")):
        return "\n".join(_lignes_suivi(analyse))
    if citees:
        return "\n".join(f"**{c['nom']}** ({c['titre']}) : {c['texte']} *{c['symbolique']}*" for c in citees[:3])
    if "approfond" in texte or "detail" in texte or "plus" in texte:
        return rediger(analyse, "approfondie")
    return ("Sans modèle d'IA, je réponds à partir des règles locales : demandez-moi l'obstacle principal, les éléments "
            "favorables, une association, une carte précise du tirage, une reformulation ou un approfondissement.")


def re_obstacle(texte: str) -> bool:
    return any(m in texte for m in ("obstacle", "difficult", "vigilance", "negatif", "frein", "bloqu"))
