#!/usr/bin/env python3
"""Floute les IP sensibles (Tailscale, réseau local, lab) dans une capture rendue par ansi2png.py.

Usage : flouter_ip.py <sortie.txt> <capture.png>
Retrouve chaque IP dans le texte brut, calcule sa case dans la grille de ansi2png (même police, même marge)
et floute seulement cette zone. Les adresses de la sandbox (10.99.0.x) et les adresses publiques connues
(1.1.1.1, 100.100.100.100) restent lisibles.
"""
import re, sys, pathlib
from PIL import Image, ImageFilter

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from ansi2png import REG, LH, PAD, SGR, AUTRE, PC, PVE  # noqa: E402

SENSIBLE = re.compile(r"100\.86\.\d+\.\d+|192\.168\.\d+\.\d+|10\.10\.10\.\d+")


def main():
    src, png = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
    lignes = src.read_text(errors="replace").expandtabs(8).rstrip("\n").split("\n")
    img = Image.open(png).convert("RGB")
    rangs = (img.height - 2 * PAD) // LH
    decalage = rangs - len(lignes)          # 1 si une invite a été ajoutée en tête au rendu
    cw = REG.getlength("M")
    n = 0
    for i, l in enumerate(lignes):
        m_pc, m_pve = PC.match(l), PVE.match(l)
        if m_pc:
            texte = "[user@cyber-arch ~]$ " + m_pc.group(1)
        elif m_pve:
            texte = "root@pve:~# " + m_pve.group(1)
        else:
            texte = SGR.sub("", AUTRE.sub("", l))
        for m in SENSIBLE.finditer(texte):
            x0 = int(PAD + cw * m.start()) - 3
            x1 = int(PAD + cw * m.end()) + 3
            y0 = PAD + (i + decalage) * LH - 1
            y1 = y0 + LH + 2
            zone = img.crop((x0, y0, x1, y1))
            for _ in range(3):
                zone = zone.filter(ImageFilter.GaussianBlur(5))
            img.paste(zone, (x0, y0))
            n += 1
    img.save(png)
    print(f"{png.name} : {n} IP floutées")


if __name__ == "__main__":
    main()
