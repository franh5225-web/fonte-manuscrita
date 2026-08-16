#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Vetoriza os glifos segmentados e monta uma fonte TTF valida no Windows.

Uso:
    python fazer_fonte.py --nome "Fulano"
    (le glifos/meta.json gerado por segmentar.py; salva Caligrafia<Nome>.ttf)
"""
import argparse, json, re
import numpy as np
import cv2
from PIL import Image
import potrace
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.pens.cu2quPen import Cu2QuPen

UPM, CAP_TARGET, LSB = 1000, 700, 45
ACCENTED = set("áàâãéêíóôõúüijÁÀÂÃÉÊÍÓÔÕÚÜ'\"")
ACCENT_GAP_PX = 8

ap = argparse.ArgumentParser()
ap.add_argument("--nome", required=True, help='ex.: --nome "Fulano"')
args = ap.parse_args()
FAMILY = f"Caligrafia {args.nome}"
PSNAME = "Caligrafia" + re.sub(r"[^A-Za-z0-9]", "", args.nome) + "-Regular"
OUT = PSNAME.replace("-Regular", "") + "-Regular.ttf"

meta = json.load(open("glifos/meta.json", encoding="utf-8"))
G = meta["glyphs"]

caps = [G[f"u{ord(c):04X}"]["bbox"][3] - G[f"u{ord(c):04X}"]["bbox"][1] + 1
        for c in "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
        if not G.get(f"u{ord(c):04X}", {"empty": True})["empty"]]
SCALE = CAP_TARGET / float(np.median(caps))


def normalize_accents(fg, ch):
    if ch not in ACCENTED:
        return fg
    n, lab, stats, _ = cv2.connectedComponentsWithStats(fg.astype(np.uint8), 8)
    if n <= 2:
        return fg
    main = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
    top = stats[main, cv2.CC_STAT_TOP]
    acc = [i for i in range(1, n) if i != main and
           stats[i, cv2.CC_STAT_TOP] + stats[i, cv2.CC_STAT_HEIGHT] <= top]
    if not acc:
        return fg
    bottom = max(stats[i, cv2.CC_STAT_TOP] + stats[i, cv2.CC_STAT_HEIGHT] for i in acc)
    delta = int(top - bottom - ACCENT_GAP_PX)
    if delta <= 0:
        return fg
    out = fg.copy()
    for i in acc:
        m = lab == i
        out[m] = False
        ys, xs = np.where(m)
        out[np.clip(ys + delta, 0, fg.shape[0] - 1), xs] = True
    return out


def trace(name, g):
    im = np.array(Image.open(f"glifos/{name}.png").convert("L"))
    fg = normalize_accents(im < 128, g["char"])
    ys, xs = np.where(fg)
    x0, y0, x1, y1 = int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())
    g["bbox"] = [x0, y0, x1, y1]
    base = g["baseline_px"]

    def fx(p):
        return (LSB + (p.x - x0) * SCALE, (base - p.y) * SCALE)

    tt = TTGlyphPen(None)
    pen = Cu2QuPen(tt, max_err=1.5)
    for curve in potrace.Bitmap(~fg).trace(turdsize=4, alphamax=1.0, opttolerance=0.2):
        pen.moveTo(fx(curve.start_point))
        for s in curve:
            if s.is_corner:
                pen.lineTo(fx(s.c)); pen.lineTo(fx(s.end_point))
            else:
                pen.curveTo(fx(s.c1), fx(s.c2), fx(s.end_point))
        pen.closePath()
    return tt.glyph()


glyphs, metrics, cmap = {}, {}, {}
ymin_all, ymax_all = 0, 0
for name, g in G.items():
    if g["empty"]:
        continue
    glyphs[name] = trace(name, g)
    metrics[name] = (int(round(2*LSB + (g["bbox"][2]-g["bbox"][0]+1) * SCALE)), LSB)
    cmap[ord(g["char"])] = name
    ymax_all = max(ymax_all, (g["baseline_px"] - g["bbox"][1]) * SCALE)
    ymin_all = min(ymin_all, (g["baseline_px"] - g["bbox"][3]) * SCALE)

glyphs[".notdef"] = TTGlyphPen(None).glyph(); metrics[".notdef"] = (500, 0)
glyphs["space"] = TTGlyphPen(None).glyph(); metrics["space"] = (320, 0)
cmap[0x20] = "space"; cmap[0xA0] = "space"
for cp, ch in {0x2018: "'", 0x2019: "'", 0x201C: '"', 0x201D: '"', 0x2013: '-',
               0x2014: '−', 0x2010: '-', 0x03A3: '∑', 0x00B5: 'μ', 0x2126: 'Ω',
               0x2206: 'Δ', 0x00B4: '′', 0x22C5: '.', 0x2212: '−'}.items():
    t = f"u{ord(ch):04X}"
    if t in glyphs and cp not in cmap:
        cmap[cp] = t

asc, desc = int(np.ceil(ymax_all)) + 20, int(np.floor(ymin_all)) - 20
fb = FontBuilder(UPM, isTTF=True)
fb.setupGlyphOrder([".notdef", "space"] + [n for n in glyphs if n not in (".notdef", "space")])
fb.setupCharacterMap(cmap)
fb.setupGlyf(glyphs)
fb.setupHorizontalMetrics(metrics)
fb.setupHorizontalHeader(ascent=asc, descent=desc)
fb.setupNameTable({"familyName": FAMILY, "styleName": "Regular", "fullName": FAMILY,
                   "psName": PSNAME, "uniqueFontIdentifier": f"{PSNAME};2026",
                   "version": "Version 1.0"})
fb.setupOS2(sTypoAscender=asc, sTypoDescender=desc, sTypoLineGap=90,
            usWinAscent=asc, usWinDescent=-desc,
            sxHeight=int(CAP_TARGET*0.66), sCapHeight=CAP_TARGET,
            fsSelection=0x40,                                  # bit REGULAR (Windows exige)
            ulCodePageRange1=(1 << 0) | (1 << 3))              # Latin-1 + grego
fb.setupPost()
try:
    fb.font["OS/2"].recalcUnicodeRanges(fb.font)
except Exception:
    pass
fb.save(OUT)
print(f"OK: {OUT}  ({len(glyphs)} glifos, {len(cmap)} codepoints)")
