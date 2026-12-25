"""Export d'une consultation en texte ou en PDF."""

from __future__ import annotations

import html
import re
from datetime import datetime
from pathlib import Path

from ..coeur.regles import AVERTISSEMENT


def date_lisible(iso: str) -> str:
    return datetime.fromisoformat(iso).strftime("%d/%m/%Y à %H:%M")


def _personne(c: dict) -> str:
    """L'export peut être partagé : il indique le nom et l'âge, pas la date de naissance."""
    p = c["analyse"].get("personne")
    return f"{p['nom']}, {p['age_texte']}" if p else ""


def _cartes(c: dict) -> list[str]:
    return [f"{x['titre']} : {x['nom']} (n° {x['numero']}{', à l’envers' if x['envers'] else ''})"
            for x in c["analyse"]["cartes"]]


def en_texte(c: dict) -> str:
    propre = re.sub(r"^## (.+)$", lambda m: m[1].upper(), c["interpretation"], flags=re.M)
    propre = re.sub(r"\*{1,2}([^*\n]+)\*{1,2}", r"\1", propre)
    blocs = ["MYSTIC ORACLE AI", f"Consultation du {date_lisible(c['cree_le'])}",
             *([f"Pour : {_personne(c)}"] if _personne(c) else []),
             f"Question : {c['question'] or '(sans question)'}", f"Méthode : {c['methode_nom']}",
             "CARTES\n" + "\n".join(f"- {x}" for x in _cartes(c)), propre or "(aucune interprétation)"]
    if c["echanges"]:
        blocs.append("QUESTIONS COMPLÉMENTAIRES\n" + "\n\n".join(
            f"{'Vous' if e['role'] == 'user' else 'Oracle'} : {re.sub(r'[*]{1,2}', '', e['texte'])}" for e in c["echanges"]))
    if c["notes"].strip():
        blocs.append("NOTES PERSONNELLES\n" + c["notes"].strip())
    blocs.append(f"{c['moteur']}\n{AVERTISSEMENT}")
    return "\n\n".join(blocs) + "\n"


def markdown_en_html(texte: str) -> str:
    """Sous-ensemble de Markdown utilisé par les lectures ; tout le reste est échappé."""
    sortie, liste = [], False
    for ligne in html.escape(texte, quote=False).split("\n"):
        ligne = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", ligne)
        ligne = re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)", r"<i>\1</i>", ligne)
        puce = re.match(r"\s*[-•*]\s+(.*)", ligne)
        if puce and not liste:
            sortie.append("<ul>")
        elif not puce and liste:
            sortie.append("</ul>")
        liste = bool(puce)
        if puce:
            sortie.append(f"<li>{puce[1]}</li>")
        elif titre := re.match(r"#{1,4}\s+(.*)", ligne):
            sortie.append(f"<h2>{titre[1]}</h2>")
        elif ligne.strip():
            sortie.append(f"<p>{ligne}</p>")
    return "\n".join(sortie + (["</ul>"] if liste else []))


def en_pdf(c: dict, destination: Path, images: dict[int, Path] | None = None) -> None:
    from PySide6.QtCore import QMarginsF, QSizeF, Qt, QUrl
    from PySide6.QtGui import QImage, QPageLayout, QPageSize, QPdfWriter, QTextDocument, QTransform

    e = html.escape
    document = QTextDocument()
    document.setDefaultStyleSheet(
        "body{font-family:'Mulish';font-size:10.5pt;color:#241a38} h1{font-family:'Marcellus';font-size:22pt;color:#3b2466}"
        "h2{font-family:'Marcellus';font-size:14pt;color:#7a5a12;margin-top:14px} p{line-height:140%} li{margin-bottom:4px}"
        ".g{color:#6b6080;font-size:9pt} td{padding:4px;font-size:8.5pt}")
    cellules = []
    for i, x in enumerate(c["analyse"]["cartes"]):
        image = (images or {}).get(x["numero"])
        balise = ""
        if image:
            pixels = QImage(str(image)).scaledToWidth(300, Qt.TransformationMode.SmoothTransformation)
            if x["envers"]:
                pixels = pixels.transformed(QTransform().rotate(180))
            document.addResource(QTextDocument.ResourceType.ImageResource, QUrl(f"carte{i}"), pixels)
            balise = f'<img src="carte{i}" width="70"><br>'
        cellules.append(f'<td align="center" valign="top" width="16%">{balise}<b>{e(x["nom"])}</b><br>{e(x["titre"])}</td>')
    rangees = "".join(f"<tr>{''.join(cellules[i:i + 6])}</tr>" for i in range(0, len(cellules), 6))
    corps = [f"<h1>Mystic Oracle AI</h1><p class='g'>Consultation du {date_lisible(c['cree_le'])}<br>{e(c['methode_nom'])}{'<br>Pour ' + e(_personne(c)) if _personne(c) else ''}</p>",
             f"<p><b>{e(c['question'] or 'Consultation sans question précise')}</b></p>", f"<table width='100%'>{rangees}</table>",
             markdown_en_html(c["interpretation"])]
    if c["echanges"]:
        corps.append("<h2>Questions complémentaires</h2>")
        corps += [f"<p><b>{'Vous' if x['role'] == 'user' else 'Oracle'}</b></p>{markdown_en_html(x['texte'])}" for x in c["echanges"]]
    if c["notes"].strip():
        corps.append(f"<h2>Notes personnelles</h2><p>{e(c['notes'].strip()).replace(chr(10), '<br>')}</p>")
    corps.append(f"<p class='g'>{e(c['moteur'])}<br>{e(AVERTISSEMENT)}</p>")
    document.setHtml(f"<body>{''.join(corps)}</body>")
    redacteur = QPdfWriter(str(destination))
    redacteur.setTitle("Mystic Oracle AI - consultation")
    redacteur.setPageLayout(QPageLayout(QPageSize(QPageSize.PageSizeId.A4), QPageLayout.Orientation.Portrait,
                                        QMarginsF(18, 16, 18, 16), QPageLayout.Unit.Millimeter))
    redacteur.setResolution(96)
    document.setPageSize(QSizeF(redacteur.width(), redacteur.height()))
    document.print_(redacteur)
