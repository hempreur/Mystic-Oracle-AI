"""Décors, logo, icône de l'application et pictogrammes (Lucide, licence ISC).

Usage : python outils/decors.py [dossier lucide-static/icons]
"""

import io
import math
import random
import re
import sys
from pathlib import Path

from illustrations import DEFS, PI, C, S, etoile, g, halo, p, t

SORTIE = Path(__file__).resolve().parents[1] / "mystic_oracle/ressources"


def bougie(x, y, e, h=90):
    return halo(x, y - h * e - 20, 75 * e, "#ffb347", .75) + halo(x, y - h * e - 22, 24 * e, "#fff0c0", .95) + g(
        p("M0 0 C-13 -10 -9 -30 0 -50 C9 -30 13 -10 0 0Z", "#ffb03a") + p("M0 -3 C-6 -10 -4 -22 0 -34 C4 -22 6 -10 0 -3Z", "#fffbe0"), x, y - h * e, e, filtre="") + g(
        f'<linearGradient id="cire" x1="0" x2="1"><stop offset="0" stop-color="#b98a5e"/><stop offset=".4" stop-color="#fff0d0"/><stop offset="1" stop-color="#8a5a48"/></linearGradient>'
        f'<rect x="-24" y="{-h + 6}" width="48" height="{h}" rx="6" fill="url(#cire)"/><ellipse cx="0" cy="{-h + 7}" rx="24" ry="7" fill="#ffe2a8"/>', x, y, e)


def livre(x, y, l, h, c, r=0):
    return g(f'<rect x="0" y="0" width="{l}" height="{h}" rx="5" fill="{c}" stroke="#1a0b2a" stroke-width="2"/><rect x="8" y="5" width="{l - 8}" height="{h - 10}" fill="#d9c49a"/>'
             + t("".join(f"M10 {q} L{l - 2} {q} " for q in range(10, int(h) - 6, 5)), "#a58a5e", 1) + f'<rect x="0" y="0" width="{l * .42:.0f}" height="{h}" rx="5" fill="{c}"/>'
             + t(f"M14 0 L14 {h} M{l * .36:.0f} 0 L{l * .36:.0f} {h}", "url(#or)", 3), x, y, 1, r)


def cristal(x, y, e, r=0, c=("#f0dcff", "#a56be8", "#4a1f8a")):
    return g(p("M0 0 L-22 -20 L-18 -110 L0 -140 L18 -112 L24 -18Z", c[1]) + p("M0 0 L-22 -20 L-18 -110 L0 -140 L-3 -60Z", c[0], 'opacity=".75"') + p("M0 0 L24 -18 L18 -112 L6 -80Z", c[2], 'opacity=".7"'), x, y, e, r)


def nebuleuse(l, h, graine, n=16):
    a = random.Random(graine)
    s = '<filter id="neb" x="-40%" y="-40%" width="180%" height="180%"><feGaussianBlur stdDeviation="46"/></filter><g filter="url(#neb)">'
    for _ in range(n):
        s += f'<ellipse cx="{a.uniform(0, l):.0f}" cy="{a.uniform(0, h):.0f}" rx="{a.uniform(70, 220):.0f}" ry="{a.uniform(40, 110):.0f}" fill="{a.choice(("#7a2fb0", "#4a2aa8", "#b03f9a", "#2a3aa0", "#5b1f8a"))}" opacity="{a.uniform(.25, .55):.2f}"/>'
    s += "</g>"
    for _ in range(int(l * h / 5200)):
        s += f'<circle cx="{a.uniform(0, l):.0f}" cy="{a.uniform(0, h * .8):.0f}" r="{a.choice((.7, .9, 1.3, 1.9))}" fill="#ffeecb" opacity="{a.uniform(.25, .95):.2f}"/>'
    return s


def plateau():
    l, h = 1680, 1080
    cx, cy = 900, 470
    s = nebuleuse(l, h, 12, 26)
    s += '<g fill="none" stroke="#e3b765">' + "".join(f'<circle cx="{cx}" cy="{cy}" r="{r}" stroke-width="{e}" opacity="{o}"/>' for r, e, o in ((455, 2.2, .5), (440, 1, .4), (330, 1.6, .4), (215, 1.4, .4)))
    s += "".join(f'<circle cx="{cx + 215 * C(k * PI / 4):.0f}" cy="{cy + 215 * S(k * PI / 4):.0f}" r="215" stroke-width="1.2" opacity=".28"/>' for k in range(8)) + "</g>"
    s += "".join(etoile(cx + r * C(a), cy + r * S(a), q) for a, r, q in ((.62, 440, 20), (2.5, 440, 22), (3.8, 440, 18), (5.6, 440, 24), (1.2, 330, 12), (4.4, 330, 14), (0, 455, 16), (PI, 455, 18)))
    s += '<linearGradient id="table" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#5b2a96" stop-opacity=".0"/><stop offset=".12" stop-color="#4a2288" stop-opacity=".85"/><stop offset="1" stop-color="#180a34"/></linearGradient>'
    s += p("M0 850 C400 805 1280 805 1680 850 L1680 1080 L0 1080Z", "url(#table)") + halo(900, 880, 300, "#a44fe0", .35)
    a = random.Random(3)
    s += "".join(t(f"M{(x := a.uniform(0, l)):.0f} {(y := a.uniform(860, 1070)):.0f} q60 {a.uniform(-10, 10):.0f} {a.uniform(90, 200):.0f} 0", "#c99aff", 1.2, plus='opacity=".18"') for _ in range(50))
    s += livre(1420, 905, 260, 48, "#3a1a5c") + livre(1445, 862, 235, 44, "#5a1f3a") + livre(1475, 822, 205, 40, "#1f3a6a") + bougie(1590, 824, .95, 110)
    s += g(p("M-60 0 C-76 -60 -66 -120 -34 -140 L34 -140 C66 -120 76 -60 60 0Z", "url(#orv)", 'stroke="#3a1f0a" stroke-width="3"') + halo(0, -70, 58, "#ffb347", .95) + t("".join(f"M{x} -20 C{x - 14} -50 {x + 14} -90 {x} -122 " for x in range(-44, 52, 22)) + "M-60 -70 L60 -70 M-54 -100 L54 -100 M-56 -36 L56 -36", "#6b3d10", 5) + '<rect x="-68" y="-4" width="136" height="14" rx="6" fill="url(#orv)"/>' + p("M-38 -140 C-30 -170 30 -170 38 -140Z", "url(#orv)"), 150, 990, 1.25)
    s += bougie(300, 1000, .95, 70) + cristal(380, 1010, 1.0, -6) + cristal(425, 1022, .7, 14) + cristal(345, 1030, .5, -20) + cristal(1330, 1010, .85, 8) + cristal(1290, 1026, .55, -14)
    return svg(l, h, s)


def boule():
    l, h = 560, 560
    s = halo(280, 200, 210, "#7a3fd0", .6) + p("M0 430 C140 400 420 400 560 430 L560 560 L0 560Z", "#1c0b38") + livre(-30, 462, 420, 92, "#4a1a5e") + livre(-40, 415, 130, 46, "#2a1a5e", -3) + livre(-30, 372, 105, 42, "#6a2340", 2) + bougie(472, 520, 1.15, 120)
    s += '<radialGradient id="bg" cx=".42" cy=".35" r=".75"><stop offset="0" stop-color="#cfa8ff"/><stop offset=".45" stop-color="#7a45d8"/><stop offset=".85" stop-color="#2a1470"/><stop offset="1" stop-color="#8d6be8"/></radialGradient>'
    s += p("M150 400 C170 350 390 350 410 400 C430 430 420 446 440 462 L120 462 C140 446 130 430 150 400Z", "url(#orv)", 'stroke="#3a1f0a" stroke-width="3"') + t("M165 418 C220 396 340 396 395 418 M150 440 C220 420 340 420 410 440", "#5b3410", 4)
    s += '<circle cx="280" cy="230" r="158" fill="url(#bg)" opacity=".94"/>'
    a = random.Random(8)
    s += "".join(f'<circle cx="{280 + (r := 145 * math.sqrt(a.random())) * C(q := a.uniform(0, 7)):.0f}" cy="{230 + r * S(q):.0f}" r="{a.choice((1, 1.6, 2.4))}" fill="#fff" opacity="{a.uniform(.3, .95):.2f}"/>' for _ in range(70))
    aile = p("M0 0 C-20 -70 -90 -92 -100 -50 C-104 -10 -56 14 0 6Z", "#f7c8ff", 'opacity=".85"') + p("M0 6 C-40 10 -76 30 -64 62 C-52 88 -12 60 0 18Z", "#c99aff", 'opacity=".9"') + t("M-4 -2 C-32 -36 -62 -56 -88 -58 M-6 2 C-40 -16 -68 -24 -94 -32 M-4 14 C-24 32 -40 48 -54 64", "#fff", 2.4)
    s += halo(280, 235, 80, "#ffb8ff", .8) + g(aile + f'<g transform="scale(-1 1)">{aile}</g>' + '<ellipse cx="0" cy="10" rx="5" ry="32" fill="#fff"/>' + t("M-2 -20 C-8 -40 -20 -48 -28 -50 M2 -20 C8 -40 20 -48 28 -50", "#fff", 2.4), 280, 236, 1.0, -10, "")
    s += '<circle cx="280" cy="230" r="158" fill="none" stroke="#e2ccff" stroke-width="3" opacity=".8"/><ellipse cx="225" cy="135" rx="52" ry="24" fill="#fff" opacity=".4" transform="rotate(-34 225 135)"/><path d="M400 300 A140 140 0 0 1 320 372" stroke="#fff" stroke-width="7" fill="none" opacity=".35" stroke-linecap="round"/>'
    masque = '<linearGradient id="mq" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#000"/><stop offset=".16" stop-color="#fff"/></linearGradient><linearGradient id="mx"><stop offset="0" stop-color="#000"/><stop offset=".07" stop-color="#000" stop-opacity="0"/><stop offset=".86" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#000"/></linearGradient><mask id="m"><rect width="560" height="560" fill="url(#mq)"/><rect width="560" height="560" fill="url(#mx)"/></mask>'
    return svg(l, h, f'{masque}<g mask="url(#m)">{s}</g>')


def embleme():
    petale = "M0 60 C-34 20 -30 -40 0 -84 C30 -40 34 20 0 60Z"
    lotus = "".join(g(p(petale, c, 'stroke="url(#or)" stroke-width="4"'), 0, 0, e, r, "") for r, e, c in ((-74, .86, "#3b1f86"), (74, .86, "#3b1f86"), (-42, .98, "#5b32b0"), (42, .98, "#5b32b0"), (0, 1.12, "#8a55e0")))
    lune = p("M30 -150 A112 112 0 1 0 118 -6 A92 92 0 1 1 30 -150Z", "url(#or)", 'stroke="#7d5117" stroke-width="1.5"')
    return halo(200, 210, 120, "#9a5ff0", .5) + g(lune, 196, 206, 1.12, 4, "") + g(lotus, 205, 268, 1.0) + etoile(262, 120, 26) + etoile(318, 170, 13) + etoile(286, 66, 10) + etoile(96, 92, 9)


def icone():
    return svg(400, 400, '<radialGradient id="fi" cx=".5" cy=".4" r=".8"><stop offset="0" stop-color="#4a2a9c"/><stop offset="1" stop-color="#0d0828"/></radialGradient><rect x="8" y="8" width="384" height="384" rx="84" fill="url(#fi)" stroke="url(#or)" stroke-width="10"/>' + g(embleme(), 28, 28, .86, filtre=""))


def svg(l, h, corps):
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{l}" height="{h}" viewBox="0 0 {l} {h}"><defs>{DEFS}</defs>{corps}</svg>'


PICTOS = """house book-open history notebook-pen chart-column settings x minus square copy shuffle zap sparkles plus check chevron-down
chevron-right chevron-left search star trash-2 download file-text upload send info triangle-alert link scissors rotate-ccw pencil save folder-open cpu
message-circle layers undo-2 circle-stop heart briefcase coins users leaf compass eye hand keyboard maximize circle-check arrow-right external-link lightbulb""".split()


def principal():
    from PIL import Image
    from playwright.sync_api import sync_playwright
    travaux = {"images/plateau.png": plateau(), "images/boule.png": boule(), "images/embleme.png": svg(400, 400, embleme()), "images/icone.png": icone()}
    with sync_playwright() as pw:
        page = pw.chromium.launch().new_page()
        for nom, dessin in travaux.items():
            l, h = map(int, re.search(r'width="(\d+)" height="(\d+)"', dessin).groups())
            page.set_viewport_size({"width": l, "height": h})
            page.set_content(f"<style>body{{margin:0;background:transparent}}</style>{dessin}")
            Image.open(io.BytesIO(page.screenshot(omit_background=True))).save(SORTIE / nom)
    Image.open(SORTIE / "images/icone.png").save(SORTIE / "images/icone.ico", sizes=[(n, n) for n in (16, 24, 32, 48, 64, 128, 256)])
    if len(sys.argv) > 1:
        for nom in PICTOS:
            brut = (Path(sys.argv[1]) / f"{nom}.svg").read_text()
            for suffixe, couleur in (("", "#F2D08A"), ("-clair", "#F4EEFF")):
                (SORTIE / f"icones/{nom}{suffixe}.svg").write_text(re.sub(r"<!--.*?-->\s*", "", brut, flags=re.S).replace("currentColor", couleur).replace('stroke-width="2"', 'stroke-width="1.7"'))
    cartes = '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="{c}" stroke-width="1.5" stroke-linejoin="round"><rect x="8" y="4" width="9" height="15" rx="1.6" transform="rotate(12 12 12)"/><path d="M7.6 6.2 4.4 7a1.5 1.5 0 0 0-1.1 1.8l2.4 9.6a1.5 1.5 0 0 0 1.8 1.1l1.2-.3"/><path d="M13.2 9.3l.6 1.7 1.7.6-1.7.6-.6 1.7-.6-1.7-1.7-.6 1.7-.6z"/></svg>'
    for suffixe, couleur in (("", "#F2D08A"), ("-clair", "#F4EEFF")):
        (SORTIE / f"icones/cartes{suffixe}.svg").write_text(cartes.replace("{c}", couleur))


if __name__ == "__main__":
    principal()
