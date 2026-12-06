#!/usr/bin/env python3
"""Rend une sortie de terminal réelle (avec ses couleurs ANSI) en capture PNG au rendu du kitty de cyber-arch :
police CaskaydiaCove Nerd Font Mono, thème Catppuccin Mocha, zone de texte seule (sans fenêtre).

Usage : ansi2png.py <sortie.txt> <capture.png> [commande affichée après l'invite]
La 1re ligne affichée est l'invite « [user@cyber-arch ~]$ <commande> », comme dans le vrai terminal.
"""
import re, sys, pathlib
from PIL import Image, ImageDraw, ImageFont

FONTS = pathlib.Path.home() / ".local/share/fonts/CaskaydiaCove"
REG = ImageFont.truetype(str(FONTS / "CaskaydiaCoveNerdFontMono-Regular.ttf"), 17)
BOLD = ImageFont.truetype(str(FONTS / "CaskaydiaCoveNerdFontMono-Bold.ttf"), 17)
SECOURS = ImageFont.truetype(str(pathlib.Path.home() / ".local/share/fonts/MapleMono/MapleMono-Regular.ttf"), 17)
SANS_GLYPHE = set("✔✘")   # absents de CaskaydiaCove : dessinés avec Maple Mono
LH, PAD = 24, 22
BG, FG = (0x1E, 0x1E, 0x2E), (0xCD, 0xD6, 0xF4)
PAL = [(0x43, 0x46, 0x5A), (0xF3, 0x8B, 0xA8), (0xA6, 0xE3, 0xA1), (0xF9, 0xE2, 0xAF),
       (0x87, 0xB0, 0xF9), (0xF5, 0xC2, 0xE7), (0x94, 0xE2, 0xD5), (0xCD, 0xD6, 0xF4)]
BRIGHT = PAL[:7] + [(0xA1, 0xA8, 0xC9)]
SGR = re.compile(r"\x1b\[([0-9;]*)m")
AUTRE = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]|\r")
PC = re.compile(r"^\[user@cyber-arch ~\]\$ (.*)$")
PVE = re.compile(r"^root@pve:~# (.*)$")


def segments(line):
    """Découpe une ligne en (texte, couleur, gras) selon les codes SGR."""
    out, color, bold, pos = [], FG, False, 0
    line = AUTRE.sub("", line)
    for m in SGR.finditer(line):
        if m.start() > pos:
            out.append((line[pos:m.start()], color, bold))
        codes = [int(c) for c in m.group(1).split(";") if c] or [0]
        for c in codes:
            if c == 0:
                color, bold = FG, False
            elif c == 1:
                bold = True
            elif c == 22:
                bold = False
            elif 30 <= c <= 37:
                color = PAL[c - 30]
            elif 90 <= c <= 97:
                color = BRIGHT[c - 90]
            elif c == 39:
                color = FG
        pos = m.end()
    if pos < len(line):
        out.append((line[pos:], color, bold))
    return out


def main():
    src, dst = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
    cmd = sys.argv[3] if len(sys.argv) > 3 else None
    lines = src.read_text(errors="replace").expandtabs(8).rstrip("\n").split("\n")
    rows = []
    if cmd is not None:
        rows.append([("[", FG, False), ("user@cyber-arch", PAL[2], True), (" ~", PAL[4], True), ("]$ ", FG, False), (cmd, FG, False)])
    for l in lines:   # invites écrites dans le fichier : poste (cyber-arch) ou pve
        mpc, mpve = PC.match(l), PVE.match(l)
        if mpc:
            rows.append([("[", FG, False), ("user@cyber-arch", PAL[2], True), (" ~", PAL[4], True), ("]$ ", FG, False), (mpc.group(1), FG, False)])
        elif mpve:
            rows.append([("root@pve", PAL[1], True), (":", FG, False), ("~", PAL[4], True), ("# ", FG, False), (mpve.group(1), FG, False)])
        else:
            rows.append(segments(l))
    cw = REG.getlength("M")
    width = max(sum(len(t) for t, _, _ in r) for r in rows)
    W = int(PAD * 2 + cw * max(width, 60))
    H = PAD * 2 + LH * len(rows)
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    for i, r in enumerate(rows):
        x = PAD
        for t, col, b in r:
            for ch in t:
                police = SECOURS if ch in SANS_GLYPHE else (BOLD if b else REG)
                d.text((x, PAD + i * LH), ch, font=police, fill=col)
                x += cw
    img.save(dst)
    print(f"{dst} ({W}x{H})")


if __name__ == "__main__":
    main()
