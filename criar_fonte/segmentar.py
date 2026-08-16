#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Segmenta os glifos do gabarito preenchido (fotos/scans, 1 imagem por pagina).

Uso:
    python segmentar.py pagina1.jpg pagina2.jpg
    (na ordem das paginas; aceita .jpg/.png; scan 300 dpi ou foto nitida)

Saidas (no diretorio atual): glifos/uXXXX.png + glifos/meta.json
"""
import argparse, json, os, sys
import numpy as np
import cv2

DPI = 300
MMPX = DPI / 25.4
PAGE_W, PAGE_H = int(210 * MMPX), int(297 * MMPX)

HERE = os.path.dirname(os.path.abspath(__file__))
mapa = json.load(open(os.path.join(HERE, "mapa_caracteres.json"), encoding="utf-8"))
COLS, ROWS = mapa["cols"], mapa["rows"]
CW, CH = mapa["cell_mm"][0] * MMPX, mapa["cell_mm"][1] * MMPX
GX0 = mapa["grid_x0_mm"] * MMPX
GY0 = (297 - (mapa["grid_y0_mm"] + ROWS * mapa["cell_mm"][1])) * MMPX
BASE_FRAC = mapa["baseline_frac"]
CHARS = mapa["chars"]

FID_C = 12.0
REF = np.float32([[FID_C*MMPX, FID_C*MMPX], [(210-FID_C)*MMPX, FID_C*MMPX],
                  [FID_C*MMPX, (297-FID_C)*MMPX], [(210-FID_C)*MMPX, (297-FID_C)*MMPX]])


def find_fiducials(gray):
    h, w = gray.shape
    exp_area = (8 * MMPX * w / (194 * MMPX)) ** 2
    mask = (gray < 100).astype(np.uint8)
    n, lab, stats, cent = cv2.connectedComponentsWithStats(mask, 8)
    cands = []
    for i in range(1, n):
        a = stats[i, cv2.CC_STAT_AREA]
        bw, bh = stats[i, cv2.CC_STAT_WIDTH], stats[i, cv2.CC_STAT_HEIGHT]
        if 0.25*exp_area < a < 4*exp_area and 0.6 < bw/bh < 1.7 and a/(bw*bh) > 0.75:
            cands.append(tuple(cent[i]))
    if len(cands) < 4:
        sys.exit("ERRO: fiduciais nao encontrados — confira iluminacao e enquadramento.")
    out = [min(cands, key=lambda p: (p[0]-cx)**2 + (p[1]-cy)**2)
           for cx, cy in [(0, 0), (w, 0), (0, h), (w, h)]]
    return np.float32(out)


def clean_cell(cell, t_ink):
    ink = (cell < t_ink).astype(np.uint8)
    n, lab, stats, _ = cv2.connectedComponentsWithStats(ink, 8)
    keep = np.zeros_like(ink)
    for i in range(1, n):
        a = stats[i, cv2.CC_STAT_AREA]
        x, y = stats[i, cv2.CC_STAT_LEFT], stats[i, cv2.CC_STAT_TOP]
        bw, bh = stats[i, cv2.CC_STAT_WIDTH], stats[i, cv2.CC_STAT_HEIGHT]
        if a < 25:
            continue
        if x + bw < 6*MMPX and y + bh < 5*MMPX and a < 900:
            continue                      # residuo do rotulo impresso
        keep[lab == i] = 1
    return keep


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("imagens", nargs="+", help="imagens das paginas, em ordem")
    args = ap.parse_args()

    os.makedirs("glifos", exist_ok=True)
    meta = {"dpi": DPI, "baseline_frac": BASE_FRAC, "glyphs": {}}
    inner = int(1.3 * MMPX)

    for page, img_path in enumerate(args.imagens, start=1):
        gray = cv2.imread(img_path, cv2.IMREAD_GRAYSCALE)
        if gray is None:
            sys.exit(f"ERRO: nao consegui ler {img_path} (use .jpg/.png)")
        H = cv2.getPerspectiveTransform(find_fiducials(gray), REF)
        warp = cv2.warpPerspective(gray, H, (PAGE_W, PAGE_H),
                                   flags=cv2.INTER_CUBIC, borderValue=255)
        ys = [int(GY0 + r * CH) for r in range(ROWS + 1)]
        samp = np.concatenate([warp[y-1:y+2, int(GX0):int(GX0+COLS*CW)].ravel() for y in ys])
        gray_print = float(np.percentile(samp[samp < 240], 30))
        dark = warp[warp < gray_print - 10]
        ink_black = float(np.percentile(dark, 10)) if dark.size else 60.0
        t_ink = (gray_print + ink_black) / 2

        for r in range(ROWS):
            for c in range(COLS):
                idx = (page - 1) * ROWS * COLS + r * COLS + c
                if idx >= len(CHARS):
                    break
                ch = CHARS[idx]
                x0, y0 = int(GX0 + c * CW), int(GY0 + r * CH)
                cell = warp[y0+inner:y0+int(CH)-inner, x0+inner:x0+int(CW)-inner]
                binim = clean_cell(cell, t_ink)
                ys_i, xs_i = np.where(binim > 0)
                name = f"u{ord(ch):04X}"
                rec = {"char": ch, "empty": bool(len(xs_i) == 0)}
                if len(xs_i):
                    rec.update(bbox=[int(xs_i.min()), int(ys_i.min()),
                                     int(xs_i.max()), int(ys_i.max())],
                               baseline_px=float((1 - BASE_FRAC) * CH - inner))
                    cv2.imwrite(f"glifos/{name}.png", (1 - binim) * 255)
                meta["glyphs"][name] = rec

    json.dump(meta, open("glifos/meta.json", "w", encoding="utf-8"), ensure_ascii=False)
    vazios = [v["char"] for v in meta["glyphs"].values() if v["empty"]]
    print(f"glifos com tinta: {len(meta['glyphs']) - len(vazios)}/{len(meta['glyphs'])}")
    if vazios:
        print("VAZIOS (reescreva e refaca):", " ".join(vazios))


if __name__ == "__main__":
    main()
