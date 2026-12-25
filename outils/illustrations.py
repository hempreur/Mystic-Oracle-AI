"""Illustrations originales du jeu : chaque lame est décrite en SVG, puis rendue en PNG.

Usage : python outils/illustrations.py [numéros…]   (demande Playwright et Chromium)
"""

from __future__ import annotations

import base64
import io
import json
import math
import random
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1] / "mystic_oracle"
JEU = RACINE / "data/decks/oracle61"
W, H = 400, 590
C, S = math.cos, math.sin
PI = math.pi

DEFS = """
<linearGradient id="or" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#fff3c4"/><stop offset=".35" stop-color="#f0c765"/><stop offset=".7" stop-color="#b87f2a"/><stop offset="1" stop-color="#f7dc92"/></linearGradient>
<linearGradient id="orv" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffe9a8"/><stop offset=".5" stop-color="#d9a441"/><stop offset="1" stop-color="#7d5117"/></linearGradient>
<radialGradient id="orr" cx=".38" cy=".32" r=".8"><stop offset="0" stop-color="#fffbe0"/><stop offset=".45" stop-color="#f6c953"/><stop offset="1" stop-color="#a8651a"/></radialGradient>
<radialGradient id="rouge" cx=".35" cy=".28" r=".85"><stop offset="0" stop-color="#ff9a92"/><stop offset=".4" stop-color="#d9263f"/><stop offset="1" stop-color="#64081f"/></radialGradient>
<linearGradient id="acier" x1="0" x2="1"><stop offset="0" stop-color="#7d8aa8"/><stop offset=".48" stop-color="#f3f7ff"/><stop offset=".52" stop-color="#9aa7c4"/><stop offset="1" stop-color="#4b5674"/></linearGradient>
<linearGradient id="ivoire" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fffdf4"/><stop offset="1" stop-color="#d8c7a4"/></linearGradient>
<linearGradient id="bois" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#9a6238"/><stop offset="1" stop-color="#3b1f12"/></linearGradient>
<linearGradient id="vert" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#8ec06a"/><stop offset="1" stop-color="#1d4a2e"/></linearGradient>
<linearGradient id="verre" x1="0" x2="1"><stop offset="0" stop-color="#ffffff" stop-opacity=".75"/><stop offset=".25" stop-color="#cfe0ff" stop-opacity=".18"/><stop offset=".8" stop-color="#dfe9ff" stop-opacity=".22"/><stop offset="1" stop-color="#ffffff" stop-opacity=".65"/></linearGradient>
<linearGradient id="vin" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffe9a0"/><stop offset="1" stop-color="#d98d1f"/></linearGradient>
<linearGradient id="violet" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#8d63d6"/><stop offset="1" stop-color="#2b1258"/></linearGradient>
<radialGradient id="lune" cx=".4" cy=".35" r=".75"><stop offset="0" stop-color="#ffffff"/><stop offset=".6" stop-color="#e6e2f5"/><stop offset="1" stop-color="#9c94c4"/></radialGradient>
<filter id="flou" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="14"/></filter>
<filter id="flou5" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="5"/></filter>
<filter id="ombre" x="-40%" y="-40%" width="180%" height="180%"><feDropShadow dx="0" dy="7" stdDeviation="7" flood-color="#08031a" flood-opacity=".55"/></filter>
<filter id="peint" x="-3%" y="-3%" width="106%" height="106%"><feTurbulence type="fractalNoise" baseFrequency=".035" numOctaves="3" seed="4" result="b"/><feDisplacementMap in="SourceGraphic" in2="b" scale="4"/></filter>
<filter id="grain"><feTurbulence type="fractalNoise" baseFrequency=".012 .05" numOctaves="4" seed="9"/><feColorMatrix values="0 0 0 0 .5  0 0 0 0 .45  0 0 0 0 .4  .9 0 0 0 -.25"/></filter>
<filter id="nuage" x="-20%" y="-20%" width="140%" height="140%"><feTurbulence type="fractalNoise" baseFrequency=".014 .024" numOctaves="4" seed="3" result="b"/><feDisplacementMap in="SourceGraphic" in2="b" scale="46"/><feGaussianBlur stdDeviation="3"/></filter>
"""
CIELS = {
    "jour": ("#3b78c9", "#8fc1ea", "#f6e6bd"), "aube": ("#5a4a9c", "#e08aa0", "#ffdf9e"),
    "soir": ("#241a5a", "#a2487a", "#f7a45a"), "nuit": ("#070b2e", "#1c2a68", "#46539b"),
    "or": ("#7a3d14", "#dd9335", "#ffe7a2"), "rose": ("#6d1d4a", "#d9698b", "#ffd9d0"),
    "orage": ("#0c0b1d", "#322a4d", "#6d5870"), "desert": ("#d98f4a", "#f3c983", "#fff0cf"),
    "hiver": ("#31497e", "#8fa9d3", "#eef3fb"), "foret": ("#0f2b2b", "#2f6a4d", "#cbe09a"),
    "violet": ("#150833", "#3e1d78", "#8d5fcb"), "braise": ("#160808", "#4a1815", "#a6491f"),
    "sarcelle": ("#06232f", "#12606b", "#8fd0bb"),
}


def ciel(nom: str) -> str:
    a, b, c = CIELS[nom]
    return (f'<linearGradient id="ciel" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{a}"/><stop offset=".55" '
            f'stop-color="{b}"/><stop offset="1" stop-color="{c}"/></linearGradient><rect width="{W}" height="{H}" fill="url(#ciel)"/>')


def halo(x, y, r, couleur="#ffe9a8", o=.8):
    cle = "h" + couleur.strip("#")
    return (f'<radialGradient id="{cle}"><stop offset="0" stop-color="{couleur}"/><stop offset=".45" stop-color="{couleur}" '
            f'stop-opacity=".6"/><stop offset="1" stop-color="{couleur}" stop-opacity="0"/></radialGradient>'
            f'<circle cx="{x}" cy="{y}" r="{r * 1.6:.0f}" fill="url(#{cle})" opacity="{o}"/>')


def etoiles(n, graine=1, ymax=400):
    h = random.Random(graine)
    s = ""
    for _ in range(n):
        x, y, r = h.uniform(5, W - 5), h.uniform(5, ymax), h.choice((.8, 1, 1.3, 2))
        s += f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{r}" fill="#fff8dc" opacity="{h.uniform(.4, 1):.2f}"/>'
    return s


def etoile(x, y, r, branches=4, creux=.18, fond="url(#orr)", tour=0.0):
    pts = " ".join(f"{x + (r if i % 2 == 0 else r * creux) * S(PI * i / branches + tour):.1f},"
                   f"{y - (r if i % 2 == 0 else r * creux) * C(PI * i / branches + tour):.1f}" for i in range(branches * 2))
    return f'<polygon points="{pts}" fill="{fond}"/>'


def nuages(y, couleur="#fff", o=.7, graine=1, n=5):
    h = random.Random(graine)
    return f'<g filter="url(#nuage)" opacity="{o}">' + "".join(
        f'<ellipse cx="{h.uniform(0, W):.0f}" cy="{y + h.uniform(-25, 25):.0f}" rx="{h.uniform(50, 110):.0f}" '
        f'ry="{h.uniform(10, 24):.0f}" fill="{couleur}"/>' for _ in range(n)) + "</g>"


def collines(y, couleur, graine=1, amp=28):
    h = random.Random(graine)
    p1, p2 = h.uniform(0, 6), h.uniform(0, 6)
    pts = " ".join(f"{x},{y + amp * S(x / 75 + p1) + amp * .4 * S(x / 31 + p2):.1f}" for x in range(0, W + 1, 8))
    return f'<polygon points="0,{H} {pts} {W},{H}" fill="{couleur}"/>'


def mer(y, a="#2c5f9e", b="#0c1f4d", reflet="#ffe5a0", rx=200):
    h = random.Random(7)
    s = f'<linearGradient id="mer" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{a}"/><stop offset="1" stop-color="{b}"/></linearGradient><rect y="{y}" width="{W}" height="{H - y}" fill="url(#mer)"/>'
    for i in range(70):
        yy = y + 4 + (H - y) * h.random() ** 1.4
        large = 6 + 50 * (yy - y) / (H - y)
        x = rx + h.gauss(0, 24 + 90 * (yy - y) / (H - y))
        s += f'<ellipse cx="{x:.0f}" cy="{yy:.0f}" rx="{large * h.uniform(.4, 1):.0f}" ry="1.7" fill="{reflet}" opacity="{h.uniform(.25, .8):.2f}"/>'
    return s


def g(contenu, x=0, y=0, e=1.0, r=0.0, filtre="ombre"):
    f = f' filter="url(#{filtre})"' if filtre else ""
    return f'<g transform="translate({x} {y}) rotate({r}) scale({e})"{f}>{contenu}</g>'


def t(d, trait="#3a2412", ep=4, fond="none", plus=""):
    return f'<path d="{d}" fill="{fond}" stroke="{trait}" stroke-width="{ep}" stroke-linecap="round" stroke-linejoin="round" {plus}/>'


def p(d, fond, plus=""):
    return f'<path d="{d}" fill="{fond}" {plus}/>'


def rayons(x, y, r1, r2, n, couleur="#ffe9a0", o=.6):
    s = f'<g fill="{couleur}" opacity="{o}">'
    for i in range(n):
        a, r = 2 * PI * i / n, r2 if i % 2 == 0 else r2 * .72
        d = PI / n * .55
        s += (f'<polygon points="{x + r1 * C(a - d):.1f},{y + r1 * S(a - d):.1f} {x + r * C(a):.1f},{y + r * S(a):.1f} '
              f'{x + r1 * C(a + d):.1f},{y + r1 * S(a + d):.1f}"/>')
    return s + "</g>"


def arbre(x, y, e, feuille, tronc="#3c2418", graine=1):
    h = random.Random(graine)
    s = p("M-14 0 C-6 -40 -10 -70 -34 -105 L-26 -108 C-10 -90 -4 -84 -2 -110 L6 -110 C6 -84 12 -90 30 -118 L37 -113 C14 -76 10 -40 18 0Z", tronc)
    for _ in range(75):
        a, r = h.uniform(0, 2 * PI), 72 * math.sqrt(h.random())
        s += f'<circle cx="{r * C(a) * 1.15:.0f}" cy="{-150 + r * S(a) * .85:.0f}" r="{h.uniform(9, 19):.0f}" fill="{h.choice(feuille)}" opacity=".93"/>'
    return g(s, x, y, e)


def sapin(x, y, e, c1="#1e4a40", neige=True):
    s = '<rect x="-4" y="-8" width="8" height="14" fill="#3c2418"/>'
    for i in range(4):
        l, yy = 34 - i * 7, -4 - i * 20
        s += p(f"M{-l} {yy} L0 {yy - 36} L{l} {yy} Q0 {yy + 9} {-l} {yy}Z", c1)
        if neige:
            s += p(f"M{-l * .55:.0f} {yy - 14} L0 {yy - 36} L{l * .55:.0f} {yy - 14} Q0 {yy - 20} {-l * .55:.0f} {yy - 14}Z", "#f4f8ff")
    return g(s, x, y, e, filtre="")


COEUR = "M0 38 C-62 -4 -56 -58 -24 -58 C-8 -58 0 -44 0 -36 C0 -44 8 -58 24 -58 C56 -58 62 -4 0 38Z"


def fleur(x, y, e, c="#ffd3e0", tour=0):
    s = "".join(f'<ellipse cx="0" cy="-11" rx="7.5" ry="11" fill="{c}" stroke="#d98aa6" stroke-width=".8" transform="rotate({72 * i})"/>' for i in range(5))
    return g(s + '<circle r="4.5" fill="#f3b63e"/>', x, y, e, tour, "")


def goutte(x, y, e=1.0, c="#bfe0ff"):
    return f'<path transform="translate({x} {y}) scale({e})" d="M0 -14 C8 -2 9 4 0 8 C-9 4 -8 -2 0 -14Z" fill="{c}" opacity=".85"/>'


def maison(x, y, e, mur="#e9d9b8", toit="#7a2f2a", lum="#ffd772"):
    s = f'<rect x="-46" y="-52" width="92" height="52" fill="{mur}"/>' + p("M-58 -50 L0 -98 L58 -50Z", toit)
    s += '<rect x="22" y="-94" width="13" height="28" fill="#6a4632"/><rect x="-10" y="-32" width="20" height="32" rx="9" fill="#5b3420"/>'
    s += "".join(f'<rect x="{a}" y="-38" width="16" height="16" fill="{lum}" stroke="#5b3420" stroke-width="2"/>' for a in (-34, 20))
    return g(s, x, y, e)


def personne(fond, robe, cheveux, peau="#edc6a4", genre="f", age=0, objet="", decor=""):
    """Figure stylisée, sans portrait : silhouette, coiffure et attribut."""
    s = ciel(fond) + decor + halo(200, 250, 120, "#fff1c9", .5)
    s += '<circle cx="200" cy="235" r="142" fill="none" stroke="url(#or)" stroke-width="3" opacity=".8"/>'
    b = ""
    if genre == "f":
        if age < 2:
            b += p("M-52 -112 C-66 -30 -74 30 -56 78 C-20 96 20 96 56 78 C74 30 66 -30 52 -112Z" if age == 0 else
                   "M-52 -112 C-62 -50 -58 -20 -44 6 L44 6 C58 -20 62 -50 52 -112Z", cheveux)
        b += p("M-22 -40 L-22 6 C-70 18 -98 52 -112 330 L112 330 C98 52 70 18 22 6 L22 -40Z", peau)
        b += p("M-32 16 C-78 28 -104 70 -122 330 L122 330 C104 70 78 28 32 16 C20 52 -20 52 -32 16Z", robe)
        b += t("M-32 16 C-20 52 20 52 32 16", "url(#or)", 5) + t("M0 60 C-6 150 -10 240 -14 330 M34 90 C48 170 54 250 56 330 M-34 90 C-48 170 -54 250 -56 330", "#000", 2, plus='opacity=".18"')
    else:
        b += p("M-24 -40 L-26 8 L26 8 L24 -40Z", peau)
        b += p("M-26 4 C-92 18 -124 58 -132 330 L132 330 C124 58 92 18 26 4 L0 50Z", robe)
        b += p("M-26 4 L0 50 L26 4 L42 12 L6 110 L-6 110 L-42 12Z", "url(#ivoire)") + t("M0 112 L0 330", "url(#or)", 4)
        b += "".join(f'<circle cx="0" cy="{q}" r="5" fill="url(#orr)"/>' for q in (140, 180, 220))
    b += f'<ellipse cx="0" cy="-84" rx="44" ry="55" fill="{peau}"/>'
    b += '<ellipse cx="-24" cy="-68" rx="10" ry="6" fill="#d9756b" opacity=".25"/><ellipse cx="24" cy="-68" rx="10" ry="6" fill="#d9756b" opacity=".25"/>'
    b += t("M-27 -86 Q-18 -80 -9 -86 M9 -86 Q18 -80 27 -86", "#4a2c1e", 3) + t("M-28 -99 Q-18 -105 -9 -100 M9 -100 Q18 -105 28 -99", cheveux, 3.5)
    b += t("M0 -84 Q5 -70 -2 -68", "#b98363", 2) + t("M-12 -52 Q0 -44 12 -52", "#a8433f", 4)
    if genre == "f":
        if age == 2:
            b += p("M-48 -78 C-60 -150 60 -150 48 -78 C38 -118 -38 -118 -48 -78Z", cheveux) + f'<circle cx="0" cy="-150" r="24" fill="{cheveux}"/>'
        else:
            b += p("M-50 -62 C-68 -164 68 -164 50 -62 C44 -104 18 -122 -10 -120 C-32 -114 -44 -96 -50 -62Z", cheveux)
    else:
        b += p("M-47 -80 C-60 -156 58 -160 48 -80 C42 -112 22 -114 -4 -118 C-30 -116 -40 -106 -47 -80Z" if age < 2 else
               "M-48 -70 C-58 -120 -50 -136 -38 -136 C-44 -110 -44 -96 -48 -70Z M48 -70 C58 -120 50 -136 38 -136 C44 -110 44 -96 48 -70Z", cheveux)
        if age == 1:
            b += p("M-44 -74 C-44 -12 44 -12 44 -74 C36 -46 24 -60 0 -60 C-24 -60 -36 -46 -44 -74Z", cheveux) + t("M-10 -50 Q0 -45 10 -50", "#a8433f", 4)
        if age == 2:
            b += p("M-46 -74 C-52 20 -10 40 0 48 C10 40 52 20 46 -74 C36 -46 24 -62 0 -62 C-24 -62 -36 -46 -46 -74Z", cheveux) + t("M-10 -50 Q0 -45 10 -50", "#a8433f", 4)
    if age == 2:
        b += t("M-38 -78 l-8 5 M38 -78 l8 5 M-18 -116 Q0 -120 18 -116", "#a9795a", 1.8)
    return s + g(b, 200, 285, 1.0) + objet


def lanterne(x, y):
    return halo(x, y, 48, "#ffd873", .95) + g(
        t("M0 -46 C-14 -46 -14 -30 0 -30 C14 -30 14 -46 0 -46", "url(#or)", 4) + p("M-24 -26 L24 -26 L16 -38 L-16 -38Z", "url(#orv)")
        + '<rect x="-20" y="-26" width="40" height="48" fill="#ffe6a0" stroke="#8a5a1c" stroke-width="4"/>'
        + p("M0 16 C-12 4 -4 -6 0 -20 C4 -6 12 4 0 16Z", "#ff9a2e") + '<rect x="-26" y="22" width="52" height="9" rx="3" fill="url(#orv)"/>', x, y)


def flute(casse=False):
    """Coupe allongée, axe vertical, pied en bas."""
    s = p("M-30 -150 C-34 -60 -22 -6 0 4 C22 -6 34 -60 30 -150Z", "url(#verre)", 'stroke="#fff" stroke-width="2.5"')
    s += p("M-31 -112 C-31 -50 -20 -8 0 0 C20 -8 31 -50 31 -112Z", "url(#vin)", 'opacity=".88"')
    s += t("M0 4 L0 108", "#f1f6ff", 6) + '<ellipse cx="0" cy="112" rx="36" ry="8" fill="url(#verre)" stroke="#fff" stroke-width="2.5"/>'
    s += t("M-20 -140 C-24 -80 -16 -40 -10 -24", "#fff", 4, plus='opacity=".7"')
    return s


def scenes() -> dict[int, str]:
    h = random.Random(61)
    s: dict[int, str] = {}
    s[1] = ciel("or") + nuages(330, "#ffe2a8", .8, 3) + rayons(200, 215, 88, 260, 28) + halo(200, 215, 125, "#fff3b8", .95) + \
        '<circle cx="200" cy="215" r="82" fill="url(#orr)"/>' + mer(430, "#d98b3c", "#5a2b52") + nuages(425, "#fff0c4", .55, 8)
    petales = "".join(f'<path d="M0 0 C{-w} {-l * .4:.0f} {-w} {-l} 0 {-l} C{w} {-l} {w} {-l * .4:.0f} 0 0Z" transform="rotate({a + k * 23})" fill="url(#rouge)" stroke="#5d0a22" stroke-width="1.6" opacity=".98"/>'
                      for k, (l, w, n) in enumerate(((118, 66, 7), (96, 56, 6), (74, 44, 6), (52, 34, 5), (32, 22, 4))) for a in range(0, 360, 360 // n))
    s[2] = ciel("rose") + halo(200, 240, 150, "#ffd7dc", .75) + g(
        t("M0 60 C-6 160 14 230 -8 330", "#2c5a35", 9) + p("M-2 170 C-60 130 -110 160 -124 210 C-70 222 -26 214 -2 170Z", "url(#vert)")
        + p("M2 220 C60 170 104 196 122 236 C72 256 30 254 2 220Z", "url(#vert)") + t("M-4 172 C-50 172 -90 190 -122 209 M4 220 C46 216 86 226 120 236", "#17402a", 2)
        + petales + t("M-12 2 C-14 -16 14 -18 13 0 C12 14 -6 12 -4 0 C-2 -7 7 -5 5 1", "#4a061b", 3), 200, 230) + goutte(258, 190, .8, "#fff") + goutte(150, 275, .7, "#fff")
    branche = t("M-10 470 C90 400 120 330 230 270 C300 230 350 170 410 150", "#4a2c22", 15) + t("M120 360 C110 280 150 210 130 150 M230 270 C240 200 290 140 280 90 M300 225 C330 260 370 270 400 300", "#4a2c22", 8)
    pts = [(130, 150), (138, 200), (120, 250), (118, 320), (160, 312), (205, 285), (245, 215), (268, 160), (280, 95), (300, 226), (345, 180), (390, 152), (345, 262), (392, 296), (70, 420), (30, 445), (180, 180), (90, 215), (310, 130), (240, 300)]
    s[3] = ciel("jour") + nuages(140, "#fff", .75, 5) + collines(500, "#7fb469", 2) + collines(540, "#4d8a50", 5) + g(branche + "".join(
        fleur(x, y, h.uniform(1.0, 1.6), h.choice(("#ffd9e6", "#fff0f5", "#ffc0d6")), h.uniform(0, 70)) for x, y in pts), 0, 0) + "".join(
        f'<ellipse cx="{h.uniform(10, 390):.0f}" cy="{h.uniform(330, 570):.0f}" rx="6" ry="3" fill="#ffd3e0" transform="rotate(0)" opacity=".9"/>' for _ in range(16))
    flamme = "M0 0 C-70 -30 -56 -100 -24 -128 C-26 -98 -6 -96 -8 -126 C-10 -170 14 -190 24 -214 C26 -160 66 -130 56 -78 C52 -40 40 -10 0 0Z"
    s[4] = ciel("braise") + "".join(f'<rect x="{x - (22 if r % 2 else 0)}" y="{r * 30}" width="42" height="27" rx="4" fill="#5a2c22" opacity="{h.uniform(.35, .75):.2f}"/>' for r in range(20) for x in range(0, 430, 45)) + \
        p("M50 500 L50 270 C50 130 350 130 350 270 L350 500Z", "#140707", 'stroke="url(#or)" stroke-width="9"') + halo(200, 400, 120, "#ff8a2a", .85) + \
        g(p(flamme, "#e2431c") + g(p(flamme, "#ff9a26"), 2, -2, .72, filtre="") + g(p(flamme, "#ffe27a"), 3, -4, .42, filtre=""), 200, 470, 1.2) + \
        g('<rect x="-105" y="-14" width="200" height="26" rx="13" fill="url(#bois)"/>', 205, 478, 1, 9) + g('<rect x="-105" y="-14" width="200" height="26" rx="13" fill="url(#bois)"/>', 198, 482, 1, -9) + \
        '<rect x="20" y="500" width="360" height="30" rx="5" fill="url(#bois)" stroke="#c79443" stroke-width="2"/>' + "".join(f'<circle cx="{h.uniform(130, 270):.0f}" cy="{h.uniform(210, 380):.0f}" r="{h.uniform(1, 3):.1f}" fill="#ffd36b"/>' for _ in range(26))

    def tour(x, larg, haut, toit):
        q = f'<linearGradient id="tr{x}" x1="0" x2="1"><stop offset="0" stop-color="#7d77a8"/><stop offset="1" stop-color="#262350"/></linearGradient><rect x="{x}" y="{540 - haut}" width="{larg}" height="{haut + 50}" fill="url(#tr{x})"/>' + toit
        for yy in range(540 - haut + 22, 530, 28):
            for xx in range(x + 12, x + larg - 14, 24):
                if h.random() < .75:
                    q += f'<rect x="{xx}" y="{yy}" width="11" height="15" rx="5" fill="{h.choice(("#ffd772", "#ffb347", "#fff0b8"))}"/>'
        return g(q)
    s[5] = ciel("soir") + etoiles(50, 5, 250) + '<circle cx="315" cy="95" r="30" fill="url(#lune)"/>' + "".join(
        f'<rect x="{x}" y="{h.uniform(400, 480):.0f}" width="34" height="200" fill="#2a1f55"/>' for x in range(0, 400, 32)) + \
        tour(78, 98, 350, p("M70 194 L127 92 L184 194Z", "url(#violet)") + etoile(127, 84, 13)) + tour(222, 98, 290, p("M214 254 L271 152 L328 254Z", "url(#violet)") + etoile(271, 144, 13)) + nuages(550, "#f3b27a", .45, 9)
    s[6] = ciel("rose") + "".join(f'<g opacity="{h.uniform(.2, .5):.2f}">{g(p(COEUR, "#fff"), h.uniform(20, 380), h.uniform(20, 570), h.uniform(.08, .22), filtre="")}</g>' for _ in range(26)) + halo(200, 290, 145, "#ffe3d6", .8) + \
        g(p(COEUR, "url(#rouge)", 'stroke="#ffd9a0" stroke-width="1.5"') + '<ellipse cx="-24" cy="-38" rx="12" ry="7" fill="#fff" opacity=".5" transform="rotate(-30 -24 -38)"/>', 148, 265, 2.0, -12) + \
        g(p(COEUR, "url(#rouge)", 'stroke="#ffd9a0" stroke-width="1.5"') + '<ellipse cx="-24" cy="-38" rx="12" ry="7" fill="#fff" opacity=".5" transform="rotate(-30 -24 -38)"/>', 252, 330, 1.9, 12) + \
        g(t("M48 330 C120 420 230 380 262 300 C290 235 350 240 372 290", "#8a5a1c", 17) + t("M48 330 C120 420 230 380 262 300 C290 235 350 240 372 290", "url(#or)", 13) + p("M48 330 l-26 20 l30 6 l4 26 l18 -34Z", "url(#or)"))
    nb = ""
    for i in range(46):
        a, r = i * .5, 30 + i * 4.4
        nb += f'<text x="{200 + r * C(a) * .9:.0f}" y="{265 + r * S(a):.0f}" font-family="Marcellus" font-size="{16 + i * .75:.0f}" fill="{h.choice(("#ffe9a8", "#f0c765", "#fff", "#c9b3ff"))}" opacity="{.5 + i / 92:.2f}" transform="rotate({h.uniform(-35, 35):.0f} {200 + r * C(a) * .9:.0f} {265 + r * S(a):.0f})">{h.randint(0, 9)}</text>'

    def de(x, y, r, points):
        return g('<rect x="-42" y="-42" width="84" height="84" rx="16" fill="url(#ivoire)" stroke="#b98a3a" stroke-width="3"/>' + "".join(f'<circle cx="{a * 24}" cy="{b * 24}" r="8" fill="#3a1a5c"/>' for a, b in points), x, y, 1, r)
    s[7] = ciel("violet") + halo(200, 265, 90, "#a77bff", .7) + nb + de(135, 455, -16, [(0, 0), (-1, -1), (1, 1), (-1, 1), (1, -1)]) + de(262, 440, 20, [(-1, -1), (0, 0), (1, 1)])
    toile = "".join(t(f"M200 235 L{200 + 420 * C(a):.0f} {235 + 420 * S(a):.0f}", "#dfe6ff", 1.6, plus='opacity=".75"') for a in [i * PI / 7 for i in range(14)])
    for k in range(1, 10):
        r = 22 + k * 27
        pp = [(200 + r * C(i * PI / 7), 235 + r * S(i * PI / 7)) for i in range(15)]
        toile += t(f"M{pp[0][0]:.0f} {pp[0][1]:.0f}" + "".join(f" Q{200 + (r * .86) * C((i + .5) * PI / 7):.0f} {235 + r * .86 * S((i + .5) * PI / 7):.0f} {pp[i + 1][0]:.0f} {pp[i + 1][1]:.0f}" for i in range(14)), "#dfe6ff", 1.4, plus='opacity=".7"')
        toile += "".join(f'<circle cx="{q[0]:.0f}" cy="{q[1]:.0f}" r="2.6" fill="#fff"/>' for q in pp if h.random() < .4)
    pattes = "".join(t(f"M{c * 14} {y0} Q{c * 52} {y1} {c * 66} {y2}", "#160c22", 5.5) for c in (-1, 1) for y0, y1, y2 in ((-12, -52, 0 - 70), (-4, -26, -22), (4, 12, 40), (12, 40, 84)))
    s[8] = ciel("orage") + halo(200, 235, 130, "#8a7bc8", .4) + toile + g(pattes + '<ellipse cx="0" cy="30" rx="29" ry="36" fill="#2b1738" stroke="#6d4a86" stroke-width="2"/><circle cx="0" cy="-10" r="18" fill="#20112c"/><path d="M-9 18 L9 18 L0 30 L9 44 L-9 44 L0 30Z" fill="#c9a24a"/><circle cx="-6" cy="-16" r="2.6" fill="#ffd772"/><circle cx="6" cy="-16" r="2.6" fill="#ffd772"/>', 200, 330, 1.05) + t("M200 235 L200 305", "#dfe6ff", 1.6)
    spirale = "M" + " L".join(f"{(62 - i * .72) * C(i * .21):.1f} {(62 - i * .72) * S(i * .21):.1f}" for i in range(84))
    s[9] = ciel("foret") + halo(250, 140, 100, "#efffc0", .6) + collines(470, "#1d4a35", 3) + g(p("M-180 60 C-90 -30 90 -40 190 10 C110 90 -60 110 -180 60Z", "url(#vert)") + t("M-178 60 C-60 26 60 10 188 10", "#17402a", 3), 200, 440) + \
        g(p("M-130 40 C-96 34 -70 40 -20 40 C40 40 70 34 84 -2 C90 -28 104 -48 124 -44 C142 -40 142 -14 132 6 C118 40 84 62 40 62 L-110 62 C-124 60 -136 48 -130 40Z", "#d9b384", 'stroke="#7d5a36" stroke-width="2.5"')
          + t("M114 -42 C112 -66 106 -76 100 -88 M130 -42 C134 -64 140 -74 146 -82", "#a57f52", 5) + '<circle cx="99" cy="-90" r="5" fill="#3a2412"/><circle cx="147" cy="-84" r="5" fill="#3a2412"/>'
          + '<circle cx="-10" cy="-14" r="66" fill="#a5602c" stroke="#5b3015" stroke-width="3"/>' + g(t(spirale, "#5b3015", 6), -10, -14, 1, filtre="") + g(t(spirale, "#e9b46a", 2.4), -12, -17, 1, filtre=""), 190, 390) + goutte(90, 180, 1.4) + goutte(320, 250, 1.1) + goutte(60, 300, 1)
    s[10] = ciel("soir") + halo(290, 330, 85, "#ffd58a", .9) + '<circle cx="290" cy="340" r="44" fill="#fff0c0"/>' + nuages(230, "#f3a679", .55, 4) + mer(380, "#a85a72", "#141342", rx=290) + \
        g(t("M0 60 L0 -205", "#4a2c1c", 7) + p("M-8 -195 C-100 -130 -112 -30 -104 30 L-8 30Z", "url(#ivoire)") + p("M8 -180 C70 -120 92 -40 90 30 L8 30Z", "#f0dcb4") + p("M0 -205 L46 -192 L0 -178Z", "#c2354a")
          + t("M-8 -110 L-88 -90 M-8 -40 L-104 -26 M8 -90 L68 -80", "#c9ad7a", 2) + p("M-130 52 L130 52 C116 100 84 118 40 118 L-60 118 C-98 116 -122 92 -130 52Z", "url(#bois)", 'stroke="#d9a441" stroke-width="3"') + t("M-120 72 L122 72", "url(#or)", 4), 178, 350, 1.0) + \
        p("M0 466 Q50 450 100 466 T200 466 T300 466 T400 466 L400 590 L0 590Z", "#1a2560", 'opacity=".85"') + p("M0 500 Q50 486 100 500 T200 500 T300 500 T400 500 L400 590 L0 590Z", "#101a4a")
    criniere = "".join(f'<path d="M0 -60 C-26 -96 -20 -140 0 -164 C20 -140 26 -96 0 -60Z" transform="rotate({a})" fill="{c}"/>' for c, dec in (("#6b2f12", 0), ("#a85a1c", 11)) for a in range(dec, 360, 22))
    criniere += "".join(f'<path d="M0 -50 C-22 -80 -16 -112 0 -128 C16 -112 22 -80 0 -50Z" transform="rotate({a})" fill="#d98b30"/>' for a in range(6, 360, 24))
    s[11] = ciel("or") + halo(200, 270, 170, "#ffe7a2", .6) + g(criniere + '<circle cx="-58" cy="-66" r="21" fill="#b8702a"/><circle cx="58" cy="-66" r="21" fill="#b8702a"/><circle cx="-58" cy="-64" r="11" fill="#5b2a14"/><circle cx="58" cy="-64" r="11" fill="#5b2a14"/>'
        + p("M-70 -30 C-76 -92 76 -92 70 -30 C66 30 44 78 0 84 C-44 78 -66 30 -70 -30Z", "#eab55c") + p("M-18 -52 L18 -52 L24 20 L-24 20Z", "#f6d28a") + '<ellipse cx="-17" cy="42" rx="25" ry="20" fill="#fbe6b8"/><ellipse cx="17" cy="42" rx="25" ry="20" fill="#fbe6b8"/>'
        + p("M-20 14 L20 14 C20 28 8 36 0 38 C-8 36 -20 28 -20 14Z", "#4a1f16") + t("M0 38 L0 52 M0 52 Q-14 64 -26 56 M0 52 Q14 64 26 56", "#4a1f16", 4)
        + p("M-52 -26 Q-34 -42 -18 -22 Q-36 -14 -52 -26Z", "#fff6cf", 'stroke="#4a1f16" stroke-width="4"') + p("M52 -26 Q34 -42 18 -22 Q36 -14 52 -26Z", "#fff6cf", 'stroke="#4a1f16" stroke-width="4"')
        + '<circle cx="-34" cy="-26" r="7" fill="#2c1208"/><circle cx="34" cy="-26" r="7" fill="#2c1208"/>' + t("M-54 -44 L-20 -36 M54 -44 L20 -36", "#8a4a1a", 6) + t("M-34 40 L-88 32 M-34 48 L-86 54 M34 40 L88 32 M34 48 L86 54", "#fff3d0", 1.8), 200, 300, 1.1) + g(p("M-46 0 L-52 -40 L-24 -18 L0 -52 L24 -18 L52 -40 L46 0Z", "url(#or)", 'stroke="#7d5117" stroke-width="2"') + '<circle cx="0" cy="-12" r="7" fill="url(#rouge)"/>', 200, 128, 1)
    s[12] = ciel("orage") + halo(200, 330, 120, "#a5172d", .6) + rayons(200, 300, 20, 330, 18, "#c2354a", .13) + g(p("M-24 -60 L0 210 L24 -60Z", "url(#acier)", 'stroke="#2b324a" stroke-width="2"') + t("M0 -50 L0 180", "#4b5674", 2) + p("M-84 -66 C-60 -86 60 -86 84 -66 C92 -56 80 -46 66 -52 L-66 -52 C-80 -46 -92 -56 -84 -66Z", "url(#orv)", 'stroke="#5b3a10" stroke-width="2"')
        + '<rect x="-14" y="-172" width="28" height="100" rx="8" fill="#4a1220"/>' + t("M-14 -160 L14 -146 M-14 -140 L14 -126 M-14 -120 L14 -106 M-14 -100 L14 -86", "url(#or)", 4) + '<circle cx="0" cy="-188" r="21" fill="url(#orv)"/><circle cx="0" cy="-188" r="11" fill="url(#rouge)"/>', 200, 295, 1.08, 14)
    aile = p("M0 0 C-30 -120 -150 -150 -160 -80 C-166 -20 -90 20 0 10Z", "#e2762b", 'stroke="#2c1233" stroke-width="8"') + p("M0 8 C-60 12 -120 40 -104 96 C-88 140 -20 100 0 26Z", "#8d4bc4", 'stroke="#2c1233" stroke-width="8"')
    aile += t("M-6 -4 C-50 -60 -100 -90 -140 -92 M-6 0 C-60 -30 -110 -40 -150 -56 M-6 20 C-40 50 -66 80 -86 104", "#2c1233", 4) + "".join(f'<circle cx="{x}" cy="{y}" r="{r}" fill="#ffe7a2"/>' for x, y, r in ((-128, -78, 9), (-104, -48, 7), (-138, -46, 6), (-82, 72, 9), (-62, 48, 6)))
    s[13] = ciel("sarcelle") + halo(200, 270, 150, "#ffe7b0", .6) + "".join(etoile(h.uniform(10, 390), h.uniform(10, 580), h.uniform(4, 11)) for _ in range(20)) + g(aile + f'<g transform="scale(-1 1)">{aile}</g>' + '<ellipse cx="0" cy="18" rx="9" ry="58" fill="#24102c"/><circle cx="0" cy="-46" r="12" fill="#24102c"/>' + t("M-4 -56 C-12 -90 -30 -104 -44 -106 M4 -56 C12 -90 30 -104 44 -106", "#24102c", 4), 200, 290, 1.08, -8) + g(p("M-12 0 C-20 40 -10 76 0 84 C10 76 20 40 12 0Z", "#b89a5e", 'opacity=".9"') + t("M-12 20 L12 26 M-13 42 L13 48", "#6b5228", 2), 325, 470, .9, 12)
    s[14] = ciel("violet") + halo(200, 250, 140, "#c7a5ff", .55) + g(t("M0 60 C10 160 -14 220 0 340", "#2c5a35", 9) + p("M0 230 C-60 190 -100 210 -120 250 C-70 272 -30 268 0 230Z", "url(#vert)") + '<ellipse cx="-50" cy="-58" rx="66" ry="70" fill="#4c1f94"/><ellipse cx="50" cy="-58" rx="66" ry="70" fill="#5a28a8"/><ellipse cx="-66" cy="14" rx="66" ry="56" fill="#9a63df"/><ellipse cx="66" cy="14" rx="66" ry="56" fill="#9a63df"/>'
        + p("M0 -10 C-76 10 -80 110 0 116 C80 110 76 10 0 -10Z", "#f3c14e", 'stroke="#c98a2c" stroke-width="2"') + t("M-10 6 L-74 0 M-10 14 L-66 34 M10 6 L74 0 M10 14 L66 34 M-6 20 L-24 76 M0 22 L0 84 M6 20 L24 76", "#2c0f52", 5) + '<circle cx="0" cy="4" r="14" fill="#ffe89a" stroke="#c98a2c" stroke-width="3"/>', 200, 235) + "".join(etoile(x, y, 8) for x, y in ((60, 70), (340, 110), (320, 430), (70, 420)))
    s[15] = ciel("rose") + halo(145, 330, 80, "#ffd98a", .55) + halo(255, 270, 80, "#dcd7ff", .55) + rayons(200, 300, 130, 270, 36, "#fff", .12) + g(
        '<circle cx="-50" cy="30" r="78" fill="none" stroke="#5b3a10" stroke-width="26"/><circle cx="-50" cy="30" r="78" fill="none" stroke="url(#or)" stroke-width="20"/>' + t("M8 -28 L74 -96 M30 -100 L78 -100 L78 -52", "#5b3a10", 26) + t("M8 -28 L74 -96 M30 -100 L78 -100 L78 -52", "url(#or)", 19)
        + '<circle cx="50" cy="10" r="78" fill="none" stroke="#3d3a63" stroke-width="26"/><circle cx="50" cy="10" r="78" fill="none" stroke="url(#acier)" stroke-width="20"/>' + t("M50 92 L50 184 M8 142 L92 142", "#3d3a63", 26) + t("M50 92 L50 184 M8.1 142 L92 142.1", "#dfe4f6", 19)
        + '<path d="M-20 -42 A78 78 0 0 1 26 12" fill="none" stroke="#5b3a10" stroke-width="26"/><path d="M-22 -43 A78 78 0 0 1 27 16" fill="none" stroke="#f0c765" stroke-width="20"/>', 195, 270) + '<circle cx="70" cy="90" r="22" fill="url(#orr)"/>' + rayons(70, 90, 26, 44, 12, "#ffe9a8", .9) + p("M345 70 A28 28 0 1 0 352 120 A22 22 0 1 1 345 70Z", "url(#lune)")
    s[16] = ciel("soir") + halo(210, 260, 70, "#ffd38a", .8) + collines(290, "#5a3d6e", 4) + collines(340, "#3c3a5e", 8, 20) + collines(390, "#2c3d40", 2, 16) + p("M205 330 C150 350 290 372 246 400 C190 432 60 440 110 500 C130 530 110 560 90 590 L330 590 C330 540 250 520 220 492 C190 462 330 440 296 396 C280 366 196 352 218 330Z", "#8b8199") + t("M211 336 C176 354 282 374 268 398 C240 436 120 440 160 496 C190 530 206 550 208 590", "#f7e3a6", 3.5, plus='stroke-dasharray="11 12"') + \
        g('<rect x="-4" y="-80" width="8" height="90" fill="#5b3420"/>' + p("M0 -128 L34 -70 L-34 -70Z", "#ffd36b", 'stroke="#a5172d" stroke-width="7" stroke-linejoin="round"') + t("M0 -110 L0 -92", "#3a1a1a", 6) + '<circle cx="0" cy="-81" r="3.5" fill="#3a1a1a"/>', 335, 480) + arbre(48, 455, .75, ("#23413a", "#2f5a48", "#1a332f"), graine=4)
    s[17] = ciel("nuit") + etoiles(110, 17, 440) + rayons(200, 200, 14, 250, 16, "#bcd0ff", .22) + halo(200, 200, 80, "#cfe0ff", .9) + etoile(200, 200, 130, 4, .13, "#fff") + etoile(200, 200, 74, 4, .2, "#ffe9a8", PI / 4) + '<circle cx="200" cy="200" r="16" fill="#fff"/>' + collines(460, "#1a2660", 3) + collines(500, "#121a48", 6) + collines(545, "#0a0f30", 9, 14) + maison(95, 520, .5, "#3b3566", "#1a1440")
    s[18] = ciel("jour") + nuages(120, "#fff", .85, 11) + nuages(420, "#fff", .8, 12) + halo(310, 110, 60, "#fff3c0", .8) + collines(520, "#6aa35c", 2) + g(
        p("M-20 -6 C-60 -120 -20 -170 40 -200 C36 -170 52 -168 50 -150 C70 -156 66 -130 62 -120 C80 -120 66 -90 58 -84 C64 -60 40 -20 20 4Z", "#fbfbff", 'stroke="#9aa7c4" stroke-width="2"') + p("M40 -200 C36 -170 52 -168 50 -150 C70 -156 66 -130 62 -120 C80 -120 66 -90 58 -84 L36 -100 C40 -130 34 -160 40 -200Z", "#1e1a33")
        + p("M-90 10 C-60 -30 40 -26 70 0 C96 -10 118 -30 128 -44 C140 -56 156 -44 146 -30 C130 0 104 30 60 36 C0 46 -60 40 -90 10Z", "#fff", 'stroke="#9aa7c4" stroke-width="2"') + p("M-90 10 L-136 -4 L-124 14 L-142 22 L-96 26Z", "#1e1a33") + t("M-80 24 L-168 50 M-76 30 L-160 66", "#d9402c", 5) + p("M142 -48 L206 -20 L140 -30Z", "#e2562c") + '<circle cx="137" cy="-42" r="3" fill="#1a1433"/>'
        + t("M196 -22 C190 0 196 10 200 18", "#b98a3a", 3) + p("M200 14 C166 40 168 82 204 84 C240 82 238 40 200 14Z", "url(#ivoire)", 'stroke="#b98a3a" stroke-width="2"') + t("M200 18 C188 40 190 60 196 80 M202 18 C214 40 214 60 212 80", "#cbb68a", 2), 175, 285, .93)
    piece = '<ellipse cx="0" cy="0" rx="32" ry="11" fill="url(#or)" stroke="#7d5117" stroke-width="2"/><ellipse cx="0" cy="-1" rx="22" ry="7" fill="none" stroke="#a8751f" stroke-width="1.6"/>'
    pile = lambda x, y, n: g("".join(f'<rect x="-32" y="{-k * 10}" width="64" height="10" fill="#a8701f"/>' + g(piece, 0, -k * 10, 1, filtre="") for k in range(n)), x, y)  # noqa: E731
    s[19] = ciel("violet") + halo(200, 330, 140, "#ffd36b", .7) + g(p("M-120 -20 C-120 -110 120 -110 120 -20Z", "url(#bois)", 'stroke="url(#or)" stroke-width="8"') + '<ellipse cx="0" cy="-18" rx="114" ry="30" fill="#2a120a"/>' + "".join(g(piece, h.uniform(-86, 86), h.uniform(-46, -14), 1, h.uniform(-25, 25), "") for _ in range(24))
        + '<rect x="-120" y="-10" width="240" height="118" rx="8" fill="url(#bois)" stroke="url(#or)" stroke-width="8"/>' + t("M-70 -6 L-70 104 M70 -6 L70 104", "url(#or)", 9) + '<rect x="-22" y="8" width="44" height="46" rx="6" fill="url(#orv)" stroke="#5b3a10" stroke-width="2"/><circle cx="0" cy="26" r="6" fill="#2a120a"/><rect x="-2.5" y="28" width="5" height="16" fill="#2a120a"/>', 200, 345) + \
        pile(70, 520, 5) + pile(150, 540, 3) + pile(330, 525, 7) + pile(258, 545, 2) + "".join(etoile(x, y, r) for x, y, r in ((110, 200, 14), (290, 180, 18), (200, 130, 12), (330, 260, 10)))
    s[20] = ciel("violet") + halo(200, 200, 130, "#ffd98a", .7) + "".join(f'<circle cx="{h.uniform(20, 380):.0f}" cy="{h.uniform(20, 560):.0f}" r="{h.uniform(4, 22):.0f}" fill="#ffd98a" opacity="{h.uniform(.08, .3):.2f}"/>' for _ in range(40)) + g(flute(), 128, 330, 1.25, 14) + g(flute(), 272, 330, 1.25, -14) + rayons(200, 155, 10, 60, 14, "#fff6cf", .9) + "".join(
        f'<circle cx="{h.gauss(200, 60):.0f}" cy="{h.uniform(50, 270):.0f}" r="{h.uniform(2, 6):.1f}" fill="none" stroke="#fff3c4" stroke-width="1.5"/>' for _ in range(34))
    s[21] = ciel("nuit") + etoiles(90, 21, 380) + halo(200, 170, 80, "#e6e2ff", .7) + '<circle cx="200" cy="170" r="62" fill="url(#lune)"/><circle cx="182" cy="152" r="10" fill="#b9b2dc" opacity=".6"/><circle cx="222" cy="186" r="14" fill="#b9b2dc" opacity=".5"/><circle cx="206" cy="140" r="6" fill="#b9b2dc" opacity=".5"/>' + \
        p("M92 190 A42 42 0 1 0 92 270 A50 50 0 0 1 92 190Z", "url(#lune)") + p("M308 190 A42 42 0 1 1 308 270 A50 50 0 0 0 308 190Z", "url(#lune)") + collines(400, "#141c50", 5, 14) + mer(420, "#2a3a86", "#070b2e", "#dfe4ff", 200) + "".join(t(f"M{x} 590 C{x - 4} 550 {x + 8} 530 {x + 4} {y}", "#050822", 4) for x, y in ((30, 480), (46, 500), (60, 470), (350, 490), (366, 465), (380, 500)))
    s[22] = ciel("braise") + halo(200, 200, 150, "#ffb347", .7) + halo(200, 200, 60, "#fff3c4", .95) + rayons(200, 200, 30, 230, 24, "#ffd98a", .15) + g(p("M0 0 C-30 -20 -20 -60 0 -100 C20 -60 30 -20 0 0Z", "#ff9a2e") + p("M0 -2 C-16 -16 -10 -44 0 -70 C10 -44 16 -16 0 -2Z", "#fff6cf") + t("M0 14 L0 -14", "#2a120a", 4)
        + '<rect x="-38" y="14" width="76" height="190" rx="10" fill="url(#ivoire)"/>' + p("M-38 22 C-38 6 38 6 38 22 L38 60 C34 86 28 60 24 46 C18 34 10 90 4 60 C0 40 -10 40 -14 70 C-20 100 -26 60 -38 56Z", "#fffdf4") + p("M-92 204 L92 204 C86 236 40 244 0 244 C-40 244 -86 236 -92 204Z", "url(#orv)", 'stroke="#5b3a10" stroke-width="2"') + t("M88 212 C130 204 130 246 90 236", "url(#or)", 9), 200, 240) + '<ellipse cx="200" cy="492" rx="130" ry="14" fill="#000" opacity=".35"/>'
    s[23] = ciel("or") + "".join(f'<rect y="{430 + i * 40}" width="400" height="38" fill="url(#bois)" opacity=".95"/>' for i in range(4)) + halo(200, 260, 120, "#fff0c0", .6) + g('<rect x="-9" y="-60" width="18" height="240" rx="8" fill="url(#bois)" stroke="#2a120a" stroke-width="2"/>' + p("M-62 -100 L44 -100 C64 -96 74 -84 84 -70 C66 -76 56 -66 44 -58 L-62 -58Z", "url(#acier)", 'stroke="#2b324a" stroke-width="2"'), 215, 270, 1.15, 38) + \
        g(p("M-90 100 L-90 -110 L-64 -110 L-64 74 L100 74 L100 100Z", "url(#acier)", 'stroke="#2b324a" stroke-width="2"') + t("M-90 -90 l12 0 M-90 -70 l8 0 M-90 -50 l12 0 M-90 -30 l8 0 M-90 -10 l12 0 M-90 10 l8 0 M-90 30 l12 0 M-90 50 l8 0 M-40 100 l0 -10 M-20 100 l0 -6 M0 100 l0 -10 M20 100 l0 -6 M40 100 l0 -10 M60 100 l0 -6 M80 100 l0 -10", "#2b324a", 2), 165, 270, 1.05, -8) + \
        g('<rect x="-11" y="30" width="22" height="92" rx="9" fill="#a5172d" stroke="#4a0a14" stroke-width="2"/><rect x="-6" y="-80" width="12" height="112" fill="url(#acier)"/>' + p("M-6 -80 L-14 -100 L14 -100 L6 -80Z", "url(#acier)"), 290, 380, 1, -64) + "".join(g('<rect x="-3" y="0" width="6" height="26" fill="url(#acier)"/><ellipse cx="0" cy="0" rx="8" ry="3" fill="#dfe4f6"/>', x, y, 1, r) for x, y, r in ((70, 480, 70), (120, 520, 100), (250, 530, 60)))

    def epi(x, y, e, r):
        q = t("M0 0 C4 -80 -4 -150 0 -200", "#b8822c", 3.5)
        q += "".join(f'<ellipse cx="{c * 9}" cy="{-120 - i * 15}" rx="6" ry="11" fill="url(#or)" stroke="#8a5a1c" stroke-width="1" transform="rotate({c * 28} {c * 9} {-120 - i * 15})"/>' for i in range(7) for c in (-1, 1)) + '<ellipse cx="0" cy="-228" rx="5" ry="12" fill="url(#or)"/>'
        return g(q, x, y, e, r, "")
    s[24] = ciel("jour") + halo(285, 120, 90, "#fff3b8", .95) + '<circle cx="285" cy="120" r="46" fill="url(#orr)"/>' + rayons(285, 120, 54, 120, 24, "#fff0b0", .55) + nuages(230, "#fff", .7, 14, 4) + collines(330, "#6fa05a", 3) + collines(390, "#d9a93f", 5, 14) + "".join(epi(h.uniform(-5, 405), h.uniform(590, 640), h.uniform(.75, 1.05), h.uniform(-9, 9)) for _ in range(38)) + "".join(g("".join(f'<ellipse cx="0" cy="-10" rx="10" ry="12" fill="#d9263f" transform="rotate({a})"/>' for a in range(0, 360, 90)) + '<circle r="5" fill="#1a1010"/>', x, y, 1, filtre="") for x, y in ((60, 520), (170, 545), (330, 510)))
    s[25] = ciel("soir") + rayons(200, 270, 60, 420, 32, "#ffe9a8", .3) + halo(200, 270, 130, "#ffd36b", .8) + g(p("M-40 -170 C-44 -196 44 -196 40 -170 L22 60 C18 80 -18 80 -22 60Z", "url(#or)", 'stroke="#5b3a10" stroke-width="5"') + p("M-24 -160 C-24 -172 -6 -174 -6 -160 L-8 40 C-10 50 -14 44 -14 36Z", "#fff", 'opacity=".45"') + '<circle cx="0" cy="124" r="31" fill="url(#orr)" stroke="#5b3a10" stroke-width="5"/>', 200, 290, 1.05) + "".join(etoile(200 + r * C(a), 270 + r * S(a), 12) for a, r in ((.4, 160), (1.6, 250), (2.7, 165), (3.7, 180), (5.6, 180)))
    s[26] = ciel("desert") + halo(290, 120, 70, "#fff", .9) + '<circle cx="290" cy="120" r="38" fill="#fff9e4"/>' + p("M0 350 C80 300 160 320 230 350 C300 378 360 330 400 320 L400 590 L0 590Z", "#e2a863") + p("M0 350 C80 300 160 320 230 350 C180 370 150 420 60 440 L0 450Z", "#c98646") + p("M0 450 C120 400 220 430 400 400 L400 590 L0 590Z", "#d9954e") + p("M400 400 C300 420 260 470 150 520 L100 590 L400 590Z", "#b06f38") + g(t("M0 0 C-4 -50 6 -80 0 -120 M0 -60 C-20 -80 -34 -84 -40 -112 M0 -80 C18 -96 30 -98 38 -130 M-24 -84 L-46 -88 M22 -98 L20 -122", "#4a2c1c", 7), 105, 420) + "".join(t(f"M{x} {y} q30 -8 60 0", "#8a5228", 1.6, plus='opacity=".5"') for x, y in ((200, 480), (240, 510), (60, 520), (290, 450), (120, 555), (280, 560)))
    s[27] = ciel("aube") + nuages(150, "#fff0e0", .7, 6) + halo(300, 120, 60, "#fff3c0", .8) + "".join(g(p("M-50 0 L0 -46 L50 0Z", c) + f'<rect x="-40" y="0" width="80" height="120" fill="{m}"/><rect x="-10" y="20" width="18" height="24" rx="8" fill="#ffd772"/>', x, y, 1, filtre="") for x, y, c, m in ((40, 490, "#7a2f3f", "#c99a78"), (140, 520, "#5a2f5f", "#b98a78"), (250, 500, "#7a3a2f", "#d9b088"), (355, 480, "#5b2a4a", "#c99a80"))) + g(
        p("M-20 -10 C-70 -110 -140 -140 -170 -130 C-150 -100 -130 -40 -50 14Z", "#3f7fd0", 'stroke="#173566" stroke-width="2.5"') + p("M10 -14 C10 -110 60 -170 100 -178 C104 -130 96 -60 48 6Z", "#5b9be4", 'stroke="#173566" stroke-width="2.5"') + p("M-120 40 C-80 10 -30 -20 30 -18 C60 -40 100 -34 108 -6 L128 2 L106 12 C96 50 20 66 -40 44 L-130 78 L-112 54 L-150 52Z", "#7db4f0", 'stroke="#173566" stroke-width="2.5"') + p("M10 40 C40 44 80 34 100 14 C80 50 40 60 10 40Z", "#fbe9c8") + '<circle cx="86" cy="-10" r="5" fill="#0d1a33"/>'
        + p("M104 -4 L132 4 L104 10Z", "#f0a93e") + t("M128 6 C150 24 160 40 158 66", "#3f7a45", 4) + "".join(f'<ellipse cx="{x}" cy="{y}" rx="13" ry="6" fill="#6aa35c" transform="rotate({r} {x} {y})"/>' for x, y, r in ((146, 14, 20), (140, 32, 70), (164, 36, 40), (150, 54, 110), (166, 66, 70))), 190, 270)
    s[28] = ciel("violet") + halo(200, 330, 140, "#ff9ab0", .55) + g('<rect x="-110" y="-60" width="220" height="180" rx="8" fill="url(#rouge)"/><rect x="-122" y="-96" width="244" height="50" rx="8" fill="#c2263f" stroke="#64081f" stroke-width="2"/><rect x="-20" y="-96" width="40" height="216" fill="url(#orv)"/><rect x="-110" y="14" width="220" height="30" fill="url(#orv)" opacity=".9"/>'
        + p("M0 -96 C-40 -180 -120 -170 -104 -122 C-94 -96 -40 -92 0 -96Z", "url(#or)", 'stroke="#7d5117" stroke-width="2.5"') + p("M0 -96 C40 -180 120 -170 104 -122 C94 -96 40 -92 0 -96Z", "url(#or)", 'stroke="#7d5117" stroke-width="2.5"') + '<ellipse cx="0" cy="-104" rx="20" ry="16" fill="url(#orv)"/>', 200, 355, 1.1) + "".join(etoile(h.uniform(20, 380), h.uniform(20, 220), h.uniform(5, 16)) for _ in range(18))

    def manche(c):
        return f'<rect x="-190" y="-44" width="120" height="88" fill="{c}"/><rect x="-82" y="-48" width="26" height="96" rx="6" fill="url(#ivoire)"/><circle cx="-69" cy="30" r="5" fill="url(#orr)"/>'
    s[29] = ciel("or") + rayons(200, 290, 60, 330, 30, "#fff3c0", .3) + halo(200, 290, 110, "#fff3c0", .8) + g(
        g(manche("url(#violet)") + p("M-60 -36 C-20 -46 20 -50 52 -34 C74 -22 80 4 66 26 C40 44 -20 44 -60 36Z", "#e3b08a", 'stroke="#7d5236" stroke-width="2.5"'), 0, 0, 1, 8, "") + g('<g transform="scale(-1 1)">' + manche("#1d5a5a") + p("M-60 -36 C-30 -44 0 -42 20 -30 L30 34 C0 42 -40 42 -60 36Z", "#c98a5e", 'stroke="#5b3420" stroke-width="2.5"') + "</g>", 0, 0, 1, -8, "")
        + "".join(f'<rect x="-44" y="{y}" width="{l}" height="21" rx="10.5" fill="#c98a5e" stroke="#5b3420" stroke-width="2.5" transform="rotate(-8)"/>' for y, l in ((-22, 74), (-2, 80), (18, 74), (37, 60))) + p("M-6 -40 C-30 -62 -52 -52 -40 -34 C-28 -22 0 -18 16 -20Z", "#e3b08a", 'stroke="#7d5236" stroke-width="2.5"'), 200, 295, 1.12) + "".join(etoile(x, y, 12) for x, y in ((90, 140), (310, 130), (200, 90), (100, 460), (300, 465)))
    plateau = p("M-46 0 L46 0 C40 26 -40 26 -46 0Z", "url(#orv)", 'stroke="#5b3a10" stroke-width="2"') + t("M-44 0 L0 -96 L44 0", "url(#or)", 2.5)
    s[30] = ciel("sarcelle") + halo(200, 230, 130, "#ffe9a8", .5) + g('<rect x="-7" y="-150" width="14" height="330" rx="6" fill="url(#orv)"/>' + p("M-70 200 C-60 176 60 176 70 200Z", "url(#orv)") + '<rect x="-84" y="198" width="168" height="18" rx="6" fill="url(#orv)"/>' + g(t("M-128 0 C-70 -26 70 -26 128 0", "url(#or)", 11), 0, -128, 1, 5, "") + '<circle cx="0" cy="-158" r="15" fill="url(#orr)"/>', 200, 290) + g(plateau + g(piece, -12, -8, .8, filtre="") + g(piece, 12, -14, .8, filtre="") + g(piece, 0, -22, .8, filtre=""), 74, 246) + g(plateau + '<circle cx="-14" cy="-10" r="12" fill="#c2354a"/><circle cx="12" cy="-10" r="12" fill="#d98b30"/><circle cx="0" cy="-26" r="12" fill="#6aa35c"/>', 326, 268)
    s[31] = ciel("soir") + '<rect x="215" y="150" width="150" height="330" rx="75" fill="#3c1f18" stroke="url(#or)" stroke-width="6"/><circle cx="244" cy="340" r="7" fill="url(#orr)"/>' + halo(290, 230, 50, "#ffd772", .8) + '<rect y="480" width="400" height="110" fill="#3b2438"/>' + g(
        t("M56 110 C100 110 120 70 104 44", "#b8742e", 18) + p("M-50 130 C-70 40 -60 -20 -30 -50 L34 -50 C70 0 84 70 74 130Z", "#c98436", 'stroke="#5b3015" stroke-width="2.5"') + p("M-34 -30 C-46 30 -40 70 -20 90 C6 60 14 0 10 -36Z", "#fbe9c8") + p("M-48 60 L-52 134 L-14 134 L-16 60Z M20 80 L16 134 L72 134 C84 104 70 74 20 80Z", "#d9964a", 'stroke="#5b3015" stroke-width="2.5"')
        + '<circle cx="0" cy="-92" r="52" fill="#d9964a" stroke="#5b3015" stroke-width="2.5"/>' + p("M-40 -124 C-74 -132 -84 -80 -66 -52 C-46 -56 -40 -90 -34 -110Z M40 -124 C74 -132 84 -80 66 -52 C46 -56 40 -90 34 -110Z", "#7a4218", 'stroke="#4a240e" stroke-width="2.5"') + '<ellipse cx="0" cy="-68" rx="27" ry="22" fill="#fbe9c8"/><ellipse cx="0" cy="-80" rx="11" ry="8" fill="#24120c"/><circle cx="-20" cy="-100" r="6.5" fill="#24120c"/><circle cx="20" cy="-100" r="6.5" fill="#24120c"/><circle cx="-18" cy="-102" r="2" fill="#fff"/><circle cx="22" cy="-102" r="2" fill="#fff"/>' + t("M0 -72 L0 -64 M-12 -62 Q0 -52 12 -62", "#24120c", 3)
        + t("M-36 -46 C-14 -32 14 -32 36 -46", "#a5172d", 10) + '<circle cx="0" cy="-30" r="9" fill="url(#orr)"/>', 150, 370, 1.12)
    corps = "M-96 96 C-60 140 90 140 108 90 C120 46 -70 60 -74 14 C-76 -26 70 -14 70 -58 C70 -100 -20 -100 -16 -140"
    s[32] = ciel("foret") + halo(200, 250, 110, "#c7e08a", .4) + "".join(p(f"M{x} 590 C{x - 10} {y + 60} {x + 14} {y + 30} {x + d} {y} C{x + 24} {y + 60} {x + 16} 560 {x + 14} 590Z", h.choice(("#1a4a35", "#246043", "#123528"))) for x, y, d in [(h.uniform(-10, 390), h.uniform(340, 480), h.uniform(-30, 40)) for _ in range(34)]) + g(
        t(corps, "#123528", 52) + t(corps, "#4f9a4c", 44) + t(corps, "#c9d968", 9, plus='stroke-dasharray="3 17"') + t(corps, "#1f5c38", 34, plus='stroke-dasharray="7 26" opacity=".5"') + p("M-44 -136 C-52 -190 24 -190 14 -136 C8 -112 -36 -112 -44 -136Z", "#5fae58", 'stroke="#123528" stroke-width="4"')
        + '<ellipse cx="-30" cy="-152" rx="6" ry="8" fill="#ffd772"/><ellipse cx="0" cy="-152" rx="6" ry="8" fill="#ffd772"/><rect x="-31.5" y="-159" width="3" height="14" fill="#1a1010"/><rect x="-1.5" y="-159" width="3" height="14" fill="#1a1010"/>' + t("M-15 -118 L-15 -98 M-15 -98 L-24 -86 M-15 -98 L-6 -86", "#d9263f", 3.5), 200, 350, 1.15)
    s[33] = ciel("hiver") + halo(200, 260, 140, "#fff", .6) + '<rect y="450" width="400" height="140" fill="url(#bois)"/>' + g('<rect x="-90" y="-60" width="180" height="150" rx="6" fill="url(#ivoire)" stroke="#a58a5a" stroke-width="2"/>' + t("M-64 -30 L64 -30 M-64 -6 L64 -6 M-64 18 L40 18 M-64 42 L56 42", "#b9a67c", 3), 215, 440, 1.1, -8) + g(
        t("M-60 -190 C-70 -90 -40 -60 0 -50 C40 -60 70 -90 60 -190", "#5a6684", 9) + t("M-60 -190 C-64 -206 -48 -212 -40 -204 M60 -190 C64 -206 48 -212 40 -204", "#cfd8ea", 9) + '<circle cx="-36" cy="-202" r="8" fill="#24304a"/><circle cx="36" cy="-202" r="8" fill="#24304a"/>' + t("M0 -50 C0 40 -100 50 -96 120 C-92 180 10 190 40 130", "#24304a", 15) + t("M0 -50 C0 40 -100 50 -96 120 C-92 180 10 190 40 130", "#3f7f9a", 9)
        + '<circle cx="54" cy="102" r="37" fill="url(#acier)" stroke="#24304a" stroke-width="3"/><circle cx="54" cy="102" r="25" fill="#e9eef8" stroke="#8a96b4" stroke-width="2"/>' + g(p(COEUR, "url(#rouge)"), 54, 107, .3, filtre=""), 195, 270, 1.08)
    noisette = '<ellipse cx="0" cy="0" rx="15" ry="18" fill="#b8742e" stroke="#5b3015" stroke-width="2"/>' + p("M-17 -4 C-16 -22 16 -22 17 -4 C8 -10 -8 -10 -17 -4Z", "#7a4218") + t("M0 -18 L2 -26", "#5b3015", 3)
    s[34] = ciel("foret") + arbre(330, 480, 1.35, ("#d98b30", "#c2622a", "#e2a84a", "#6f8f3a"), graine=9) + collines(480, "#5f6b2c", 3, 12) + g(
        p("M60 120 C150 110 170 0 120 -60 C90 -100 30 -90 34 -50 C38 -24 72 -30 66 -54 C90 -20 70 40 30 70Z", "#b5541e", 'stroke="#5b2410" stroke-width="2.5"') + t("M62 104 C124 80 136 10 104 -44", "#e89a56", 9, plus='opacity=".7"') + p("M-40 120 C-60 40 -30 -10 10 -10 C60 0 76 70 60 120Z", "#c9682a", 'stroke="#5b2410" stroke-width="2.5"') + p("M-36 110 C-46 50 -26 10 -6 6 C6 40 -4 90 -10 112Z", "#fbe9c8")
        + p("M-50 -90 L-46 -122 L-30 -96Z M-14 -96 L0 -122 L6 -88Z", "#a84a1c") + '<ellipse cx="-26" cy="-60" rx="41" ry="37" fill="#c9682a" stroke="#5b2410" stroke-width="2.5"/><ellipse cx="-46" cy="-46" rx="19" ry="14" fill="#fbe9c8"/><circle cx="-34" cy="-68" r="6.5" fill="#1a0d08"/><circle cx="-36" cy="-70" r="2" fill="#fff"/><circle cx="-63" cy="-52" r="5" fill="#1a0d08"/>' + t("M-6 20 C-30 30 -46 26 -58 14 M0 36 C-20 46 -44 42 -56 32", "#a84a1c", 12) + g(noisette, -68, 18, 1.1, filtre="") + '<ellipse cx="0" cy="120" rx="34" ry="12" fill="#a84a1c"/>', 170, 380, 1.12) + g(noisette, 70, 530, 1.2, 60) + g(noisette, 118, 548, 1.1, -30) + g(noisette, 260, 540, 1.2, 20)
    s[35] = ciel("nuit") + etoiles(60, 35, 280) + halo(200, 380, 150, "#ffe1a0", .5) + collines(470, "#1c3a4a", 4, 14) + g(
        '<rect x="-130" y="-130" width="260" height="190" fill="url(#ivoire)"/><rect x="-48" y="-190" width="96" height="250" fill="#fffaf0"/>' + p("M-140 -130 L-48 -130 L-48 -148 L-128 -148Z M140 -130 L48 -130 L48 -148 L128 -148Z M-58 -190 L0 -232 L58 -190Z", "#3f6f8f") + "".join(f'<rect x="{x}" y="{y}" width="24" height="32" rx="3" fill="#ffd772" stroke="#8a7a5a" stroke-width="2"/>' for y in (-110, -56, -2) for x in (-116, -80, 56, 92)) + g(p(COEUR, "url(#rouge)"), 0, -136, .55, filtre="")
        + "".join(f'<rect x="{x}" y="-88" width="20" height="28" rx="3" fill="#ffd772" stroke="#8a7a5a" stroke-width="2"/>' for x in (-32, 12)) + '<rect x="-24" y="0" width="48" height="60" rx="22" fill="#3f6f8f"/>' + t("M0 4 L0 60", "#cfe0ea", 2), 200, 440) + p("M176 500 L224 500 L262 590 L138 590Z", "#c9bd9c") + arbre(40, 520, .8, ("#1c4a45", "#2a6258"), graine=2) + arbre(365, 520, .75, ("#1c4a45", "#2a6258"), graine=3)
    fissure = "M4 -38 L-10 -20 L8 -6 L-8 10 L6 22 L0 38"
    s[36] = ciel("orage") + "".join(t(f"M{x:.0f} {y:.0f} l-7 26", "#9fb4e0", 1.8, plus='opacity=".45"') for x, y in [(h.uniform(0, 410), h.uniform(0, 560)) for _ in range(75)]) + halo(200, 270, 130, "#a5172d", .55) + g(p(COEUR, "url(#rouge)", 'stroke="#64081f" stroke-width="1"') + '<ellipse cx="-26" cy="-38" rx="11" ry="6" fill="#fff" opacity=".4" transform="rotate(-30 -26 -38)"/>' + t(fissure, "#1a0610", 6.5) + t(fissure, "url(#or)", 2.6) + t("M8 -6 L22 -10 M-8 10 L-20 14", "url(#or)", 1.6), 200, 290, 2.75) + mer(520, "#2c2850", "#0c0b1d", "#c9a0b0", 200)
    cotes = "".join(t(f"M0 78 Q{x * .6:.0f} 0 {x} {y}", "#b8745a", 3.5) for x, y in ((-92, -10), (-74, -52), (-44, -84), (-14, -97), (14, -97), (44, -84), (74, -52), (92, -10)))
    s[37] = ciel("aube") + halo(300, 180, 60, "#fff3c0", .8) + mer(270, "#5aa5b8", "#1d5a86", "#fff6d8", 290) + p("M0 420 C100 380 220 430 400 390 L400 590 L0 590Z", "#f0d9a4") + t("M0 420 C100 380 220 430 400 390", "#fff", 9, plus='opacity=".8"') + g(p("M-30 96 L-42 74 C-110 60 -128 -20 -92 -46 C-84 -84 -50 -96 -36 -96 C-20 -116 20 -116 36 -96 C50 -96 84 -84 92 -46 C128 -20 110 60 42 74 L30 96Z", "#f7b79a", 'stroke="#a5583f" stroke-width="3.5"') + cotes + t("M-60 24 C-30 0 30 0 60 24 M-78 -14 C-40 -44 40 -44 78 -14", "#fff", 4, plus='opacity=".55"') + '<circle cx="0" cy="66" r="11" fill="url(#lune)"/>', 200, 400, 1.2, -10) + g(etoile(0, 0, 28, 5, .45, "#e2762b"), 325, 520) + "".join(f'<circle cx="{h.uniform(10, 390):.0f}" cy="{h.uniform(460, 580):.0f}" r="2" fill="#c9a86a"/>' for _ in range(50))
    s[38] = ciel("or") + rayons(200, 260, 80, 340, 28, "#fff3c0", .25) + halo(200, 270, 150, "#fff0c0", .6) + g(p("M-60 -80 C-150 -130 -186 -40 -160 40 C-140 90 -90 80 -62 40Z M60 -80 C150 -130 186 -40 160 40 C140 90 90 80 62 40Z", "#7d86a5", 'stroke="#3a4160" stroke-width="3"') + p("M-76 -60 C-130 -86 -152 -30 -138 30 C-120 60 -90 50 -72 20Z M76 -60 C130 -86 152 -30 138 30 C120 60 90 50 72 20Z", "#d9a0a8", 'opacity=".75"')
        + p("M-72 -60 C-70 -140 70 -140 72 -60 C76 0 60 30 40 50 C36 110 30 150 44 190 C50 214 20 220 6 200 C-18 160 -30 110 -40 50 C-60 30 -76 0 -72 -60Z", "#98a1bf", 'stroke="#3a4160" stroke-width="3"') + t("M-32 76 Q0 86 34 76 M-28 100 Q2 110 32 100 M-20 126 Q6 134 32 126 M-10 152 Q12 160 36 152 M4 178 Q20 184 40 176", "#5b6484", 3) + p("M-44 44 C-60 80 -76 96 -92 98 C-70 110 -40 96 -30 58Z M44 44 C60 80 76 96 92 98 C70 110 48 96 36 58Z", "url(#ivoire)", 'stroke="#8a7a5a" stroke-width="2"')
        + '<circle cx="-40" cy="-20" r="7" fill="#1a1a2e"/><circle cx="40" cy="-20" r="7" fill="#1a1a2e"/>' + p("M-66 -96 C-40 -130 40 -130 66 -96 L0 0Z", "#a5172d", 'stroke="url(#or)" stroke-width="6"') + '<circle cx="0" cy="-64" r="14" fill="url(#orr)"/><circle cx="-26" cy="-90" r="6" fill="url(#orr)"/><circle cx="26" cy="-90" r="6" fill="url(#orr)"/><circle cx="0" cy="-32" r="6" fill="url(#orr)"/><circle cx="0" cy="6" r="7" fill="url(#orr)"/>', 200, 280, 1.08)
    s[39] = ciel("nuit") + '<circle cx="320" cy="95" r="34" fill="url(#lune)"/>' + '<rect y="420" width="400" height="170" fill="#3a2433"/>' + "".join(f'<rect x="{x}" y="180" width="54" height="244" fill="#4a2f34" stroke="#241420" stroke-width="3"/>' for x in range(-10, 230, 57)) + p("M60 424 C60 340 130 340 130 424Z", "#0c0610") + g(
        t("M96 60 C150 70 170 20 150 -30 C140 -54 160 -70 176 -60", "#c98a94", 9) + p("M-110 50 C-90 -10 -40 -30 10 -46 C80 -56 120 10 104 66 L-84 70Z", "#6b6478", 'stroke="#2c2638" stroke-width="3"') + p("M-130 48 C-110 0 -70 -30 -40 -20 C-10 0 -30 60 -70 64 C-100 66 -124 62 -130 48Z", "#7d758c", 'stroke="#2c2638" stroke-width="3"') + '<circle cx="-48" cy="-26" r="21" fill="#7d758c" stroke="#2c2638" stroke-width="3"/><circle cx="-48" cy="-26" r="12" fill="#d9a0a8"/><circle cx="-90" cy="16" r="6.5" fill="#120a18"/><circle cx="-92" cy="14" r="2" fill="#fff"/><circle cx="-131" cy="46" r="7" fill="#d9808c"/>'
        + t("M-120 50 L-162 40 M-118 54 L-164 58 M-116 58 L-156 74", "#d8d0e4", 1.8) + t("M-60 68 L-84 78 M60 70 L34 80", "#d9a0a8", 8), 215, 430, 1.1) + g(p("M-44 0 L44 -20 L44 26 L-44 26Z", "#f3c14e", 'stroke="#a8751f" stroke-width="2.5"') + '<circle cx="-14" cy="12" r="7" fill="#c98a2c"/><circle cx="18" cy="2" r="9" fill="#c98a2c"/><circle cx="30" cy="18" r="4" fill="#c98a2c"/>', 80, 540)

    def feuille(x, y, r, e=1.0):
        return g('<rect x="-80" y="-110" width="160" height="220" rx="3" fill="url(#ivoire)" stroke="#a58a5a" stroke-width="2"/>' + t("M-58 -80 L20 -80", "#6b4a2c", 6) + t("".join(f"M-58 {q} L{58 - (q % 5) * 9} {q} " for q in range(-52, 70, 18)), "#b9a67c", 3), x, y, e, r)
    s[40] = ciel("violet") + '<rect y="440" width="400" height="150" fill="url(#bois)"/>' + halo(200, 280, 150, "#ffe1a0", .5) + feuille(150, 320, -14) + feuille(250, 310, 11) + feuille(200, 325, -2, 1.05) + g('<circle r="25" fill="url(#rouge)"/><circle r="17" fill="none" stroke="#ff9a92" stroke-width="2"/>' + etoile(0, 0, 13, 5, .45, "#ffb8b0"), 250, 408) + \
        g(p("M0 0 C-26 -60 -20 -150 20 -210 C40 -150 40 -70 6 -2Z", "#fbf4e4", 'stroke="#8a7a9c" stroke-width="2"') + t("M2 20 C4 -60 8 -140 20 -206", "#8a7a9c", 3) + p("M-3 2 L8 2 L3 30Z", "#d9a441"), 285, 470, 1.0, 24) + g('<rect x="-30" y="-24" width="60" height="46" rx="10" fill="#1a1440" stroke="url(#or)" stroke-width="3"/><ellipse cx="0" cy="-24" rx="20" ry="6" fill="#0a0820" stroke="url(#or)" stroke-width="3"/>', 90, 500)
    s[41] = ciel("hiver") + nuages(110, "#fff", .5, 2) + p("M0 330 L70 220 L130 300 L210 170 L290 290 L350 230 L400 300 L400 400 L0 400Z", "#566fa6") + p("M210 170 L180 220 L206 212 L222 230 L242 216Z M70 220 L52 250 L70 246 L90 252Z M350 230 L336 254 L352 248 L368 256Z", "#fff") + collines(400, "#dbe6f7", 3, 14) + sapin(60, 440, 1.3) + sapin(120, 420, .9) + sapin(350, 445, 1.5) + maison(230, 460, 1.0, "#8a5a3c", "#f4f8ff") + collines(475, "#f4f8ff", 7, 12) + sapin(20, 560, 1.7) + sapin(385, 570, 1.6) + \
        "".join(f'<circle cx="{h.uniform(0, 400):.0f}" cy="{h.uniform(0, 590):.0f}" r="{h.uniform(1.2, 4):.1f}" fill="#fff" opacity="{h.uniform(.5, 1):.2f}"/>' for _ in range(110))
    pancarte = lambda c, x, y, r, q=1: g(f'<g transform="scale({q} 1)">' + p("M-20 -23 L104 -23 L134 0 L104 23 L-20 23Z", c, 'stroke="#3b1f12" stroke-width="3"') + t("M4 0 L88 0 M70 -10 L90 0 L70 10", "#fff3c4", 6) + "</g>", x, y, 1, r)  # noqa: E731
    s[42] = ciel("aube") + nuages(130, "#fff0e0", .6, 6) + collines(420, "#7a6a9c", 4) + collines(470, "#4d6a6a", 6) + p("M190 480 C120 510 60 540 20 590 L120 590 C150 550 180 520 200 500 C220 520 250 550 280 590 L380 590 C340 540 280 510 210 480Z", "#e2cfa4") + g('<rect x="-10" y="-330" width="20" height="350" rx="4" fill="url(#bois)" stroke="#2a120a" stroke-width="2"/><circle cx="0" cy="-338" r="14" fill="url(#orr)"/>', 200, 490) + pancarte("#a5172d", 200, 200, -7) + pancarte("#1d5a8a", 200, 258, 5, -1) + pancarte("#3f7a45", 200, 318, 4) + pancarte("#7a4aa8", 200, 374, -6, -1)
    s[43] = ciel("sarcelle") + halo(200, 270, 150, "#ffe9a8", .55) + g("".join(t(f"M{-66 + i * 14} {-128 + i * 7 + (i - 5) ** 2 * .8:.0f} L{-60 + i * 14} {150 - i * 21}", "#fff6cf", 2.2) for i in range(11)) + t("M-76 160 L-76 -120 C-90 -180 -40 -190 -20 -150 C10 -100 60 -140 96 -90", "#5b3a10", 25) + t("M-76 160 L-76 -120 C-90 -180 -40 -190 -20 -150 C10 -100 60 -140 96 -90", "url(#or)", 18) + t("M-76 160 C-20 140 60 40 96 -90", "#5b3a10", 29) + t("M-76 160 C-20 140 60 40 96 -90", "url(#or)", 21) + '<rect x="-116" y="156" width="110" height="24" rx="8" fill="url(#orv)" stroke="#5b3a10" stroke-width="2"/><circle cx="96" cy="-92" r="19" fill="url(#orr)"/><circle cx="-60" cy="-164" r="15" fill="url(#orr)"/>', 200, 290, 1.12) + "".join(g('<ellipse cx="0" cy="0" rx="10" ry="7.5" transform="rotate(-20)" fill="#ffe9a8"/>' + t("M9 -3 L9 -42 C14 -34 24 -32 24 -20", "#ffe9a8", 3.5), x, y, e, r, "") for x, y, e, r in ((60, 150, 1, -8), (340, 170, 1.2, 10), (345, 440, 1, 0), (70, 470, .8, 6)))
    s[44] = ciel("nuit") + etoiles(40, 44, 200) + p("M60 590 L60 230 C60 70 340 70 340 230 L340 590Z", "#241a5a", 'stroke="url(#or)" stroke-width="9"') + "".join(f'<rect x="{x}" y="230" width="40" height="330" fill="url(#ivoire)"/><rect x="{x - 8}" y="214" width="56" height="20" rx="4" fill="url(#orv)"/><rect x="{x - 8}" y="548" width="56" height="24" rx="4" fill="url(#orv)"/>' + t(f"M{x + 12} 238 L{x + 12} 546 M{x + 28} 238 L{x + 28} 546", "#bfae88", 3) for x in (22, 338)) + halo(200, 270, 110, "#ffe9a8", .55) + \
        g(p("M-14 -40 L0 -210 L14 -40Z", "url(#acier)", 'stroke="#2b324a" stroke-width="2"') + '<rect x="-52" y="-44" width="104" height="14" rx="6" fill="url(#orv)"/><rect x="-7" y="-32" width="14" height="60" rx="5" fill="#4a1220"/><circle cx="0" cy="34" r="12" fill="url(#orr)"/>', 200, 350, 1.15) + g(p("M0 0 C-40 -24 -90 -24 -122 -6 L-122 76 C-90 58 -40 58 0 82Z", "url(#ivoire)", 'stroke="#7a5a2c" stroke-width="3"') + p("M0 0 C40 -24 90 -24 122 -6 L122 76 C90 58 40 58 0 82Z", "#fff6e0", 'stroke="#7a5a2c" stroke-width="3"') + t("M-104 14 Q-60 2 -20 20 M-104 34 Q-60 22 -20 40 M-104 54 Q-60 42 -20 60 M104 14 Q60 2 20 20 M104 34 Q60 22 20 40 M104 54 Q60 42 20 60", "#b9a67c", 3), 200, 430, 1.02)
    fenetre = '<rect x="250" y="60" width="120" height="180" rx="60" fill="#1c2a68" stroke="url(#or)" stroke-width="5"/>' + etoiles(0) + etoile(310, 130, 18) + etoile(335, 185, 8) + etoile(285, 175, 7)
    s[45] = personne("aube", "#e88aa8", "#6b3a1e", age=0, decor=nuages(120, "#fff", .6, 4), objet=fleur(120, 470, 2.0) + fleur(152, 500, 1.5, "#fff0f5") + fleur(98, 508, 1.4, "#ffc0d6"))
    s[46] = personne("jour", "#3f8a6a", "#5a3018", genre="m", age=0, decor=nuages(120, "#fff", .8, 9) + collines(430, "#6aa35c", 4), objet=g(t("M0 -160 L0 120", "#6b4424", 9) + p("M0 -150 C30 -170 60 -150 56 -120 C52 -96 14 -96 0 -110Z", "#c2354a"), 325, 460, 1, 8))
    s[47] = personne("soir", "#7a2f8a", "#3a1c14", age=1, decor=fenetre, objet="".join(f'<circle cx="{200 + x}" cy="{304 + abs(x) * -.3 + 14:.0f}" r="4.5" fill="url(#lune)"/>' for x in range(-28, 29, 8)))
    s[48] = personne("nuit", "#23407a", "#3a2418", genre="m", age=1, decor=etoiles(50, 48) + collines(440, "#1a2660", 3))
    miroir = '<ellipse cx="200" cy="215" rx="160" ry="195" fill="#d9e4ff" opacity=".25" stroke="url(#or)" stroke-width="9"/>' + etoile(200, 26, 18)
    s[49] = personne("violet", "#4a2a9c", "#7a3a1e", age=0, decor=miroir, objet=lanterne(310, 455))
    s[50] = personne("violet", "#2a3a8c", "#4a2a1a", genre="m", age=0, decor=miroir, objet=lanterne(310, 455))
    chale = p("M108 590 C104 440 130 360 172 310 L200 380 L228 310 C270 360 296 440 292 590Z", "#a8a0c8", 'opacity=".92"') + t("M172 310 L200 380 L228 310", "url(#or)", 4) + '<circle cx="200" cy="382" r="11" fill="url(#orr)"/>'
    s[51] = personne("or", "#5a3a5e", "#e6e3ec", age=2, objet=chale + lanterne(330, 440))
    s[52] = personne("foret", "#4a4a3a", "#eceaf0", genre="m", age=2, decor=arbre(70, 420, 1.5, ("#2f6a4d", "#4f8a5a", "#235040"), graine=5) + arbre(350, 420, 1.4, ("#2f6a4d", "#4f8a5a", "#235040"), graine=8), objet=g(t("M0 170 L0 -110 C0 -150 50 -150 48 -112", "#5b3420", 14), 318, 440))
    eclats = "".join(p(f"M{x:.0f} {y:.0f} l{h.uniform(8, 24):.0f} {h.uniform(-22, -6):.0f} l{h.uniform(2, 14):.0f} {h.uniform(10, 28):.0f}Z", "url(#verre)", 'stroke="#fff" stroke-width="1.6"') for x, y in [(h.uniform(60, 310), h.uniform(430, 540)) for _ in range(13)])
    s[53] = ciel("orage") + halo(200, 280, 120, "#c98a3a", .5) + '<rect y="500" width="400" height="90" fill="#241a33"/><ellipse cx="205" cy="510" rx="120" ry="16" fill="#d98d1f" opacity=".6"/>' + g(p("M-30 -150 L-12 -118 L0 -142 L14 -112 L30 -150 C34 -60 22 -6 0 4 C-22 -6 -34 -60 -30 -150Z", "url(#verre)", 'stroke="#fff" stroke-width="2.5"') + p("M-29 -76 C-26 -36 -16 -6 0 0 C16 -6 26 -36 29 -76Z", "url(#vin)", 'opacity=".85"') + t("M0 4 L0 60 L-7 68", "#f1f6ff", 6) + t("M-12 -118 L-4 -80 L-14 -50 L-2 -26 M-4 -80 L14 -60", "#fff", 2.4), 190, 330, 1.35, -9) + g(t("M0 0 L6 -44", "#f1f6ff", 6) + '<ellipse cx="0" cy="2" rx="38" ry="9" fill="url(#verre)" stroke="#fff" stroke-width="2.5"/>', 215, 492, 1.2) + eclats + "".join(goutte(x, y, e, "#ffcf70") for x, y, e in ((262, 200, 1.1), (290, 250, .8), (120, 210, .9), (100, 280, .7), (240, 420, 1)))
    s[54] = ciel("jour") + halo(90, 110, 60, "#fff3c0", .9) + nuages(150, "#fff", .85, 21) + collines(290, "#8fb98a", 5) + collines(340, "#79ad62", 2) + p("M250 590 C250 520 120 500 170 440 C210 400 240 400 226 370 L240 370 C262 402 236 420 216 450 C196 496 340 520 350 590Z", "#ead9a8") + maison(290, 390, .85) + arbre(90, 440, 1.05, ("#4f9a4c", "#6fb55a", "#3a7a42"), graine=3) + arbre(360, 440, .7, ("#4f9a4c", "#6fb55a", "#3a7a42"), graine=6) + collines(520, "#4d8a45", 8, 10) + "".join(fleur(h.uniform(5, 395), h.uniform(520, 580), h.uniform(.5, .9), h.choice(("#fff", "#ffe27a", "#ffb8c8"))) for _ in range(22))
    s[55] = ciel("or") + collines(400, "#b0682e", 4) + collines(450, "#8a4a24", 7) + arbre(200, 490, 2.1, ("#d9641e", "#e88a2a", "#c2401c", "#f3b63e", "#a8331c"), "#3b1f12", 55) + '<ellipse cx="200" cy="520" rx="190" ry="40" fill="#c2561e" opacity=".8"/>' + "".join(g(p("M0 0 C-12 -10 -10 -26 0 -34 C10 -26 12 -10 0 0Z", h.choice(("#e88a2a", "#c2401c", "#f3b63e"))) + t("M0 6 L0 -26", "#6b2a12", 1.5), h.uniform(5, 395), h.uniform(300, 585), h.uniform(.6, 1.2), h.uniform(0, 360), "") for _ in range(46))
    s[56] = ciel("soir") + etoiles(80, 56, 330) + rayons(200, 170, 8, 230, 20, "#ffe9a8", .3) + halo(200, 170, 50, "#fff3c0", .95) + p("M200 170 L380 470 L20 470Z", "url(#orv)") + p("M200 170 L380 470 L236 470Z", "#6b3d1c", 'opacity=".75"') + "".join(t(f"M{200 - (y - 170) * .6:.0f} {y} L{200 + (y - 170) * .12:.0f} {y} L{200 + (y - 170) * .6:.0f} {y}", "#5b3a10", 2, plus='opacity=".6"') for y in range(200, 470, 24)) + p("M200 170 L224 210 L176 210Z", "#fff6cf") + p("M0 470 C100 450 300 480 400 460 L400 590 L0 590Z", "#c98646") + p("M0 520 C140 490 260 540 400 510 L400 590 L0 590Z", "#a5642e")
    s[57] = ciel("nuit") + etoiles(50, 57, 260) + '<circle cx="200" cy="120" r="70" fill="url(#lune)" opacity=".55"/>' + sapin(30, 560, 2.4, "#0c1a3a", False) + sapin(375, 565, 2.5, "#0c1a3a", False) + g(
        p("M-120 200 C-120 90 -80 60 0 60 C80 60 120 90 120 200Z", "#a5764a") + p("M-78 -40 L-86 -132 L-34 -86Z M78 -40 L86 -132 L34 -86Z", "#b98a5a", 'stroke="#3b2414" stroke-width="3"') + p("M-72 -64 L-77 -108 L-48 -82Z M72 -64 L77 -108 L48 -82Z", "#5b3a2a") + t("M-86 -130 L-94 -168 M-86 -130 L-84 -166 M86 -130 L94 -168 M86 -130 L84 -166", "#1a0f0a", 5)
        + p("M-86 -20 C-90 -96 90 -96 86 -20 C104 20 118 50 106 76 C84 70 74 66 60 74 C40 98 -40 98 -60 74 C-74 66 -84 70 -106 76 C-118 50 -104 20 -86 -20Z", "#c99a66", 'stroke="#3b2414" stroke-width="3"') + p("M-96 60 C-80 40 -60 40 -50 60 C-30 88 30 88 50 60 C60 40 80 40 96 60 C80 56 72 60 60 74 C40 98 -40 98 -60 74 C-72 60 -80 56 -96 60Z", "#f6ead2") + '<ellipse cx="-19" cy="38" rx="25" ry="20" fill="#f6ead2"/><ellipse cx="19" cy="38" rx="25" ry="20" fill="#f6ead2"/>'
        + p("M-14 14 L14 14 C12 26 4 30 0 32 C-4 30 -12 26 -14 14Z", "#7a3a30") + t("M0 32 L0 44 Q-12 54 -22 46 M0 44 Q12 54 22 46", "#3b2414", 3) + p("M-62 -14 Q-42 -36 -18 -8 Q-40 2 -62 -14Z M62 -14 Q42 -36 18 -8 Q40 2 62 -14Z", "#e8d24a", 'stroke="#1a0f0a" stroke-width="4.5"') + '<ellipse cx="-39" cy="-14" rx="4.5" ry="9" fill="#120a06"/><ellipse cx="39" cy="-14" rx="4.5" ry="9" fill="#120a06"/>'
        + t("M-14 -76 L-10 -50 M14 -76 L10 -50 M0 -80 L0 -52 M-78 10 L-58 16 M-84 30 L-60 32 M78 10 L58 16 M84 30 L60 32", "#5b3420", 5) + "".join(f'<circle cx="{x}" cy="{y}" r="5" fill="#5b3420" opacity=".8"/>' for x, y in ((-60, 130), (-30, 110), (20, 120), (60, 140), (0, 150), (-84, 160), (90, 170), (-26, 170), (36, 172))) + t("M-34 38 L-104 26 M-34 46 L-102 50 M34 38 L104 26 M34 46 L102 50", "#fff", 1.6), 200, 330, 1.25)
    lierre = "".join(g(p("M0 0 C-16 -4 -18 -20 -8 -24 C-4 -34 4 -34 8 -24 C18 -20 16 -4 0 0Z", h.choice(("#3f7a45", "#5a9a52", "#2c5a35"))), x, y, h.uniform(.8, 1.3), h.uniform(-60, 60), "") for x, y in ((-20, 190), (14, 170), (-18, 140), (18, 120), (-14, 96), (16, 70), (-18, 44), (10, 20), (-10, -10), (24, -32), (44, -44), (66, -34), (-24, 210), (26, 206), (-34, 180), (86, -46)))
    s[58] = ciel("aube") + halo(200, 330, 120, "#fff0c0", .95) + rayons(200, 330, 40, 330, 26, "#fff3c0", .3) + collines(440, "#6a5a8c", 5) + collines(490, "#3f5a4a", 3) + g(p("M-26 220 L-24 -20 L-92 -20 L-92 -70 L-24 -70 L-24 -160 L24 -160 L24 -70 L92 -70 L92 -20 L24 -20 L26 220Z", "#b5b0c0", 'stroke="#5a5468" stroke-width="4"') + p("M8 220 L8 -20 L24 -20 L26 220Z M8 -160 L24 -160 L24 -70 L8 -70Z", "#7d778c", 'opacity=".6"') + '<circle cx="0" cy="-45" r="19" fill="none" stroke="#5a5468" stroke-width="4"/>' + p("M-52 236 L-44 200 L44 200 L52 236Z", "#9a94a8") + lierre, 200, 300, 1.02) + "".join(fleur(x, y, .9, "#fff") for x, y in ((110, 530), (140, 548), (270, 535), (300, 552), (80, 555)))
    ailec = "M0 -10 C-30 -50 -60 -70 -100 -76 C-140 -80 -170 -60 -188 -40 C-170 -38 -160 -26 -156 -4 C-140 -20 -120 -16 -108 8 C-94 -10 -72 -4 -60 22 C-46 4 -20 6 0 34Z"
    s[59] = ciel("nuit") + etoiles(60, 59, 420) + halo(200, 230, 140, "#e8dfb8", .5) + '<circle cx="200" cy="230" r="128" fill="url(#lune)"/><circle cx="150" cy="180" r="20" fill="#b9b2dc" opacity=".5"/><circle cx="250" cy="290" r="28" fill="#b9b2dc" opacity=".45"/><circle cx="235" cy="165" r="12" fill="#b9b2dc" opacity=".5"/>' + nuages(350, "#2a2f66", .75, 3) + g(p(ailec, "#1c0f2c") + f'<g transform="scale(-1 1)">{p(ailec, "#1c0f2c")}</g>' + t("M-10 -8 L-100 -72 M-14 4 L-154 -8 M-10 14 L-106 4 M10 -8 L100 -72 M14 4 L154 -8 M10 14 L106 4", "#4a2f66", 3)
        + '<ellipse cx="0" cy="12" rx="20" ry="35" fill="#2c1a40"/><circle cx="0" cy="-26" r="19" fill="#2c1a40"/>' + p("M-17 -34 L-20 -64 L-4 -44Z M17 -34 L20 -64 L4 -44Z", "#2c1a40") + '<circle cx="-7" cy="-28" r="3.8" fill="#ffb347"/><circle cx="7" cy="-28" r="3.8" fill="#ffb347"/>' + p("M-6 -16 L-3 -9 L0 -16Z M6 -16 L3 -9 L0 -16Z", "#fff"), 200, 260, 1.0) + sapin(50, 590, 2.2, "#080d28", False) + sapin(130, 600, 1.7, "#080d28", False) + sapin(340, 595, 2.3, "#080d28", False)
    s[60] = ciel("aube") + halo(200, 250, 150, "#fff", .85) + rayons(200, 250, 60, 340, 30, "#fff", .28) + '<circle cx="200" cy="250" r="158" fill="none" stroke="url(#or)" stroke-width="4" opacity=".85"/>' + nuages(500, "#fff", .85, 10, 7) + g(
        p("M-10 -10 C-40 -110 -110 -160 -150 -168 C-146 -140 -152 -130 -140 -112 C-150 -108 -140 -86 -126 -78 C-130 -66 -100 -40 -50 16Z", "#fff", 'stroke="#a5a8c8" stroke-width="2.5"') + p("M12 -12 C6 -110 50 -180 90 -200 C94 -170 104 -160 96 -136 C110 -130 100 -100 88 -92 C94 -70 70 -20 44 8Z", "#f4f6ff", 'stroke="#a5a8c8" stroke-width="2.5"') + t("M-126 -78 C-90 -60 -60 -34 -36 0 M-140 -112 C-100 -90 -60 -56 -28 -10 M88 -92 C66 -60 50 -30 38 0 M96 -136 C70 -100 44 -60 28 -14", "#c3c6de", 2.5)
        + p("M-120 50 C-80 8 -20 -20 34 -16 C58 -44 98 -38 106 -10 L124 0 L104 8 C92 52 20 70 -36 48 C-60 70 -100 92 -138 92 L-122 74 L-148 72Z", "#fff", 'stroke="#a5a8c8" stroke-width="2.5"') + '<circle cx="86" cy="-14" r="4.5" fill="#2a2444"/>' + p("M104 -8 L128 1 L104 6Z", "#e8a03c"), 205, 280, 1.12)
    s[61] = ciel("violet") + halo(200, 290, 150, "#ffd98a", .6) + g(p("M-112 -170 C-96 -150 96 -190 112 -170 C104 -60 120 60 108 170 C90 190 -90 150 -112 172 C-104 60 -120 -60 -112 -170Z", "#f0dcae", 'stroke="#8a6430" stroke-width="3"') + '<rect x="-132" y="-196" width="264" height="36" rx="18" fill="#e2c68c" stroke="#8a6430" stroke-width="3"/><rect x="-132" y="156" width="264" height="36" rx="18" fill="#e2c68c" stroke="#8a6430" stroke-width="3"/>' + "".join(f'<circle cx="{x}" cy="{y}" r="11" fill="#b8894a" stroke="#6b4a1c" stroke-width="3"/>' for x in (-124, 124) for y in (-178, 174))
        + t("M-70 -128 C-50 -150 -34 -110 -54 -104 C-74 -100 -74 -120 -56 -124", "#7a2f2a", 5) + t("".join(f"M{-30 if q < -90 else -80} {q} q20 -7 40 0 t40 0 t{40 if q % 3 else 20} 0 " for q in range(-122, 60, 24)), "#6b4a2c", 3) + g('<path d="M-12 20 L-24 66 L-8 54 L2 70 L4 24Z M12 20 L26 62 L10 54 L2 70Z" fill="#7a1022"/><circle r="31" fill="url(#rouge)"/><circle r="22" fill="none" stroke="#ff9a92" stroke-width="2.5"/>' + etoile(0, 0, 17, 6, .5, "#ffb8b0"), 56, 104, 1), 200, 290, 1.12)
    return s


def police(nom: str) -> str:
    return base64.b64encode((RACINE / f"ressources/polices/{nom}.ttf").read_bytes()).decode()


CADRE = """<linearGradient id="papier" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#fff6dc"/><stop offset=".5" stop-color="#ecd9ac"/><stop offset="1" stop-color="#d6b97c"/></linearGradient>"""


def carte_svg(scene: str, numero: int, nom: str) -> str:
    taille = 56 if len(nom) <= 13 else 48 if len(nom) <= 17 else 41
    coins = "".join(f'<g transform="translate({x} {y}) scale({a} {b})"><path d="M0 34 C0 12 12 0 34 0 M7 34 C8 18 18 8 34 7" fill="none" stroke="#a8751f" stroke-width="2.4"/></g>'
                    for x, y, a, b in ((14, 14, 1, 1), (466, 14, -1, 1), (14, 754, 1, -1), (466, 754, -1, -1)))
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="480" height="768" viewBox="0 0 480 768"><defs>{DEFS}{CADRE}
<clipPath id="fen"><rect x="28" y="28" width="424" height="626" rx="14"/></clipPath><clipPath id="bord"><rect width="480" height="768" rx="30"/></clipPath></defs>
<g clip-path="url(#bord)"><rect width="480" height="768" rx="30" fill="url(#papier)"/><rect width="480" height="768" filter="url(#grain)" opacity=".28"/>
<rect x="1.5" y="1.5" width="477" height="765" rx="29" fill="none" stroke="#7d5a24" stroke-width="3"/><rect x="10" y="10" width="460" height="748" rx="22" fill="none" stroke="#b88a3c" stroke-width="2"/>{coins}
<g clip-path="url(#fen)"><g transform="translate(28 28) scale(1.061)"><g filter="url(#peint)">{scene}</g><rect width="400" height="590" filter="url(#grain)" opacity=".16"/></g></g>
<rect x="28" y="28" width="424" height="626" rx="14" fill="none" stroke="#6b4a1c" stroke-width="5"/><rect x="28" y="28" width="424" height="626" rx="14" fill="none" stroke="#f2d288" stroke-width="2"/>
<ellipse cx="240" cy="40" rx="50" ry="29" fill="url(#papier)" stroke="#6b4a1c" stroke-width="4"/><ellipse cx="240" cy="40" rx="44" ry="23" fill="none" stroke="#b88a3c" stroke-width="1.5"/>
<text x="240" y="54" text-anchor="middle" font-family="Cormorant" font-weight="700" font-size="42" fill="#241508">{numero}</text>
<text x="240" y="{710 + taille * .3:.0f}" text-anchor="middle" font-family="CormorantI" font-weight="700" font-size="{taille}" fill="#241508">{nom}</text></g></svg>"""


def dos_svg() -> str:
    motif = "".join(f'<path d="M240 384 L{240 + 330 * C(a):.0f} {384 + 330 * S(a):.0f}" stroke="url(#or)" stroke-width="{1.8 if i % 2 else 3.4}" opacity=".7"/>' for i, a in enumerate(PI * k / 20 for k in range(40)))
    cercles = "".join(f'<circle cx="240" cy="384" r="{r}" fill="none" stroke="url(#or)" stroke-width="{e}" opacity=".85"/>' for r, e in ((64, 3), (74, 1.5), (128, 2), (136, 1), (190, 3)))
    lunes = "".join(f'<g transform="translate({240 + 160 * S(a):.0f} {384 - 160 * C(a):.0f}) rotate({math.degrees(a):.0f}) scale(.5)">{p("M8 -24 A26 26 0 1 0 8 24 A20 20 0 1 1 8 -24Z", "url(#or)")}</g>' for a in (k * PI / 4 for k in range(8)))
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="480" height="768" viewBox="0 0 480 768"><defs>{DEFS}<radialGradient id="fd" cx=".5" cy=".5" r=".75"><stop offset="0" stop-color="#47329a"/><stop offset=".5" stop-color="#1f1a5c"/><stop offset="1" stop-color="#0c0b30"/></radialGradient><clipPath id="b"><rect x="24" y="24" width="432" height="720" rx="18"/></clipPath></defs>
<rect width="480" height="768" rx="30" fill="#0c0b30"/><rect x="5" y="5" width="470" height="758" rx="26" fill="none" stroke="url(#or)" stroke-width="7"/><rect x="24" y="24" width="432" height="720" rx="18" fill="url(#fd)" stroke="url(#or)" stroke-width="3"/>
<g clip-path="url(#b)">{etoiles(0)}{motif}<circle cx="240" cy="384" r="62" fill="#17134c"/>{cercles}{lunes}{halo(240, 384, 50, "#ffe9a8", .5)}{etoile(240, 384, 100, 4, .16, "url(#or)")}{etoile(240, 384, 58, 4, .24, "#fff3c4", PI / 4)}<circle cx="240" cy="384" r="11" fill="#fff"/>
{"".join(etoile(x, y, r) for x, y, r in ((90, 90, 30), (390, 90, 30), (90, 678, 30), (390, 678, 30), (240, 92, 20), (240, 676, 20), (70, 384, 15), (410, 384, 15), (150, 170, 10), (330, 170, 10), (150, 598, 10), (330, 598, 10)))}</g></svg>"""


def principal(numeros: list[int]) -> None:
    from PIL import Image
    from playwright.sync_api import sync_playwright

    noms = {c["numero"]: c["nom"].replace("'", "’") for c in json.loads((JEU / "deck.json").read_text("utf-8"))["cartes"]}
    toutes = scenes()
    assert sorted(toutes) == list(range(1, 62))
    travaux = {JEU / f"cartes/{n:02d}.png": carte_svg(toutes[n], n, noms[n]) for n in numeros or toutes}
    if not numeros:
        travaux[JEU / "dos.png"] = dos_svg()
    (JEU / "cartes").mkdir(exist_ok=True)
    styles = "".join(f"@font-face{{font-family:{f};src:url(data:font/ttf;base64,{police(n)})}}" for f, n in (
        ("Marcellus", "Marcellus-Regular"), ("Cormorant", "CormorantGaramond-Bold"), ("CormorantI", "CormorantGaramond-BoldItalic")))
    with sync_playwright() as pw:
        page = pw.chromium.launch().new_page(viewport={"width": 480, "height": 768})
        page.set_content(f"<style>{styles}body{{margin:0;background:transparent}}</style><div id=z></div>")
        page.evaluate("Promise.all([...document.fonts].map(f => f.load()))")
        for chemin, svg in travaux.items():
            page.evaluate("s => { document.getElementById('z').innerHTML = s }", svg)
            image = Image.open(io.BytesIO(page.screenshot(omit_background=True)))
            image.save(chemin)
            print(chemin.name, end=" ", flush=True)


if __name__ == "__main__":
    principal([int(a) for a in sys.argv[1:]])
