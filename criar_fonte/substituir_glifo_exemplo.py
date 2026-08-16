#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Substitui o glifo do Â na TTF pelo novo desenho fotografado.

Normalizacoes p/ consistencia com a fonte existente:
- escala: corpo do A novo -> mesma altura (em unidades) do 'A' da fonte;
- baseline: base do corpo em y = yMin do 'A' existente;
- vao acento-corpo: mesma proporcao usada na fonte (8px/57px do cap).
"""
import numpy as np
import cv2
from PIL import Image
import potrace
from fontTools.ttLib import TTFont
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.pens.cu2quPen import Cu2QuPen

LSB = 45
GAP_RATIO = 8.0 / 57.0

# ---------------------------------------------------------- extracao
gray = cv2.imread("acirc-1.png", cv2.IMREAD_GRAYSCALE)
H, W = gray.shape
ink = (gray < 128).astype(np.uint8)
n, lab, stats, cent = cv2.connectedComponentsWithStats(ink, 8)

body = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
body_h = stats[body, cv2.CC_STAT_HEIGHT]
body_top = stats[body, cv2.CC_STAT_TOP]
body_bot = body_top + body_h

keep_ids = [body]
for i in range(1, n):
    if i == body:
        continue
    a = stats[i, cv2.CC_STAT_AREA]
    x, y = stats[i, cv2.CC_STAT_LEFT], stats[i, cv2.CC_STAT_TOP]
    h_i = stats[i, cv2.CC_STAT_HEIGHT]
    cx, cy = cent[i]
    if a < 0.002 * stats[body, cv2.CC_STAT_AREA]:
        continue                                   # poeira / tracinhos da linha
    if cx < 0.20 * W and cy < 0.20 * H and h_i < 0.35 * body_h:
        continue                                   # rotulo impresso no canto
    if y > body_bot - 5:
        continue                                   # residuos na linha de base
    keep_ids.append(i)

acc_ids = [i for i in keep_ids if i != body and
           stats[i, cv2.CC_STAT_TOP] + stats[i, cv2.CC_STAT_HEIGHT] <= body_top]
print(f"componentes mantidos: {len(keep_ids)} (corpo + {len(acc_ids)} acento)")

fg = np.zeros_like(ink, dtype=bool)
for i in keep_ids:
    fg[lab == i] = True

# vao alvo entre acento e corpo
if acc_ids:
    acc_bottom = max(stats[i, cv2.CC_STAT_TOP] + stats[i, cv2.CC_STAT_HEIGHT]
                     for i in acc_ids)
    delta = int(body_top - acc_bottom - GAP_RATIO * body_h)
    if delta > 0:
        for i in acc_ids:
            m = lab == i
            fg[m] = False
            ys, xs = np.where(m)
            fg[np.clip(ys + delta, 0, H - 1), xs] = True
        print(f"acento aproximado em {delta}px (vao alvo {GAP_RATIO*body_h:.0f}px)")

ys, xs = np.where(fg)
x0, y0, x1, y1 = xs.min(), ys.min(), xs.max(), ys.max()
print(f"bbox glifo: {x1-x0+1}x{y1-y0+1}px  corpo {body_h}px")

# ------------------------------------------------- escala pela fonte atual
font = TTFont("CaligrafiaFrancisco-Regular.ttf")
glyf = font["glyf"]
gA = glyf["u0041"]
A_h_units = gA.yMax - gA.yMin
scale = A_h_units / body_h
base_y = body_bot                        # baseline = base do corpo
y_off = gA.yMin                          # alinhar com o A existente
print(f"A: {A_h_units} un -> escala {scale:.4f} un/px")

def fx(p):
    return (LSB + (p.x - x0) * scale, (base_y - p.y) * scale + y_off)

path = potrace.Bitmap(~fg).trace(turdsize=10, alphamax=1.0, opttolerance=0.2)
tt = TTGlyphPen(None)
pen = Cu2QuPen(tt, max_err=1.5)
for curve in path:
    pen.moveTo(fx(curve.start_point))
    for seg in curve:
        if seg.is_corner:
            pen.lineTo(fx(seg.c)); pen.lineTo(fx(seg.end_point))
        else:
            pen.curveTo(fx(seg.c1), fx(seg.c2), fx(seg.end_point))
    pen.closePath()

new_glyph = tt.glyph()
glyf["u00C2"] = new_glyph
aw = int(round(LSB + (x1 - x0 + 1) * scale + LSB))
font["hmtx"]["u00C2"] = (aw, LSB)
font.save("CaligrafiaFrancisco-Regular.ttf")
ng = TTFont("CaligrafiaFrancisco-Regular.ttf")["glyf"]["u00C2"]
print(f"novo Â: aw={aw} yMax={ng.yMax} yMin={ng.yMin} (Á atual: "
      f"yMax={glyf['u00C1'].yMax})")
