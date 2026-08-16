#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Substitui em lote glifos da TTF por correcoes fotografadas (1 char/celula).

Ancoras de consistencia:
- escala: corpo novo -> mesma altura (unidades) do corpo do glifo antigo;
- baseline: linha tracejada detectada na foto (preserva pezinhos abaixo dela);
  fallback = base do corpo alinhada ao yMin antigo;
- pingo do i: mantido como desenhado (escala uniforme).
"""
import sys
import numpy as np
import cv2
from PIL import Image
import potrace
from fontTools.ttLib import TTFont
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.pens.cu2quPen import Cu2QuPen

LSB = 45
CHARS = ["i", "l", "s", "u", "x", "θ"]
font = TTFont("CaligrafiaFrancisco-Regular.ttf")
glyf = font["glyf"]


def contour_bboxes(glyph):
    coords, ends = glyph.coordinates, glyph.endPtsOfContours
    out, start = [], 0
    for e in ends:
        pts = coords[start:e + 1]
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        out.append((min(xs), min(ys), max(xs), max(ys)))
        start = e + 1
    return out


def old_body_metrics(name):
    """Altura do corpo (excluindo pingo) e yMin do glifo antigo."""
    g = glyf[name]
    bbs = contour_bboxes(g)
    if len(bbs) > 1:
        floor_ymax = max(b[1] for b in bbs)          # maior yMin entre contornos
        body = [b for b in bbs if not all(b[1] > o[3] for o in bbs if o is not b)]
        # contorno "pingo" = inteiramente acima de todos os outros
        dots = [b for b in bbs if all(b[1] > o[3] for o in bbs if o is not b)]
        use = body if body else bbs
    else:
        use = bbs
    y0 = min(b[1] for b in use); y1 = max(b[3] for b in use)
    return y1 - y0, g.yMin


def extract(char):
    gray = cv2.imread(f"corr_{char}-1.png", cv2.IMREAD_GRAYSCALE)
    H, W = gray.shape
    sub = gray[gray < 235]
    t = int(np.clip(cv2.threshold(sub.reshape(-1, 1).astype(np.uint8), 0, 255,
                                  cv2.THRESH_BINARY | cv2.THRESH_OTSU)[0], 110, 190))
    ink = (gray < t).astype(np.uint8)
    n, lab, stats, cent = cv2.connectedComponentsWithStats(ink, 8)
    ids = [i for i in range(1, n) if stats[i, cv2.CC_STAT_AREA] >= 40]

    # linha tracejada: muitas pecas pequenas com mesmo cy espalhadas em x
    small = [i for i in ids if stats[i, cv2.CC_STAT_AREA] < 800]
    baseline_y = None
    if small:
        bins = {}
        for i in small:
            bins.setdefault(int(cent[i][1] // 25), []).append(i)
        for b, members in sorted(bins.items(), key=lambda kv: -len(kv[1])):
            if len(members) >= 4:
                xs = [cent[i][0] for i in members]
                if max(xs) - min(xs) > 0.35 * W:
                    baseline_y = float(np.median([cent[i][1] for i in members]))
                    ids = [i for i in ids if i not in members]
                    break

    body = max(ids, key=lambda i: stats[i, cv2.CC_STAT_AREA])
    bh = stats[body, cv2.CC_STAT_HEIGHT]
    bx0 = stats[body, cv2.CC_STAT_LEFT]
    bx1 = bx0 + stats[body, cv2.CC_STAT_WIDTH]
    by0 = stats[body, cv2.CC_STAT_TOP]
    by1 = by0 + bh
    barea = stats[body, cv2.CC_STAT_AREA]

    # whitelist: corpo, pingo/acento sobre o corpo, fragmentos colados ao corpo
    keep = [body]
    for i in ids:
        if i == body:
            continue
        x, y = stats[i, cv2.CC_STAT_LEFT], stats[i, cv2.CC_STAT_TOP]
        w, h = stats[i, cv2.CC_STAT_WIDTH], stats[i, cv2.CC_STAT_HEIGHT]
        a = stats[i, cv2.CC_STAT_AREA]
        overlap_x = min(bx1, x + w) - max(bx0, x)
        acima = y + h <= by0 + 0.1 * bh and overlap_x > 0.3 * w and \
                y + h > by0 - 1.2 * bh and a > 0.01 * barea
        colado = a > 0.02 * barea and \
                 min(bx1, x + w) - max(bx0, x) > -15 and \
                 min(by1, y + h) - max(by0, y) > -15
        if acima or colado:
            keep.append(i)

    fg = np.zeros_like(ink, dtype=bool)
    for i in keep:
        fg[lab == i] = True
    # suaviza bordas serrilhadas (caneta fraca/foto) sem alterar a forma
    fg = cv2.medianBlur(fg.astype(np.uint8) * 255, 7) > 127
    body_top = stats[body, cv2.CC_STAT_TOP]
    body_bot = body_top + bh
    if baseline_y is not None and not \
       (body_bot - 0.25 * bh < baseline_y < body_bot + 0.6 * bh):
        baseline_y = None                 # deteccao implausivel -> fallback
    return fg, t, baseline_y, (body_top, body_bot)


def replace(char):
    name = f"u{ord(char):04X}"
    old_h, old_ymin = old_body_metrics(name)
    fg, t, baseline_y, (btop, bbot) = extract(char)
    ys, xs = np.where(fg)
    x0, x1 = int(xs.min()), int(xs.max())

    # corpo novo = sem o pingo (componentes inteiramente acima do corpo)
    scale = old_h / float(bbot - btop)
    if baseline_y is None:
        base = bbot
        y_off = old_ymin
        src_base = "corpo"
    else:
        base = baseline_y
        y_off = 0
        src_base = "tracejado"

    def fx(p):
        return (LSB + (p.x - x0) * scale, (base - p.y) * scale + y_off)

    tt = TTGlyphPen(None)
    pen = Cu2QuPen(tt, max_err=1.5)
    for curve in potrace.Bitmap(~fg).trace(turdsize=10, alphamax=1.0,
                                           opttolerance=0.2):
        pen.moveTo(fx(curve.start_point))
        for s in curve:
            if s.is_corner:
                pen.lineTo(fx(s.c)); pen.lineTo(fx(s.end_point))
            else:
                pen.curveTo(fx(s.c1), fx(s.c2), fx(s.end_point))
        pen.closePath()
    glyf[name] = tt.glyph()
    font["hmtx"][name] = (int(round(2 * LSB + (x1 - x0 + 1) * scale)), LSB)
    print(f"{char}: limiar={t} baseline={src_base} escala={scale:.3f} "
          f"corpo_novo={bbot-btop}px corpo_antigo={old_h}un")
    # debug: salva o recorte binario
    Image.fromarray((~fg[min(ys):max(ys)+1, x0:x1+1] * 255).astype(np.uint8)).save(
        f"debug_{name}.png")


for c in CHARS:
    replace(c)
font.save("CaligrafiaFrancisco-Regular.ttf")
print("TTF atualizada")
