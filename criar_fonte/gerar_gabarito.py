#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Gera o gabarito PDF (A4) para captura de caligrafia.

- 4 fiduciais (quadrados pretos 8x8 mm) nos cantos -> correcao de perspectiva.
- Grade 8x10 (celulas 22,5 x 25 mm), borda e rotulo cinza-claro,
  linha de base tracejada a 30% da altura.
- Impressos em cinza-claro para remocao por limiar; escrita em caneta preta.

Saidas: gabarito_fonte_manuscrita.pdf, mapa_caracteres.json
"""
import json
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

pdfmetrics.registerFont(TTFont("DejaVu", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"))

LOWER = list("abcdefghijklmnopqrstuvwxyz")
UPPER = list("ABCDEFGHIJKLMNOPQRSTUVWXYZ")
DIGITS = list("0123456789")
ACC_LOWER = list("áàâãéêíóôõúüç")
ACC_UPPER = list("ÁÀÂÃÉÊÍÓÔÕÚÜÇ")
PUNCT = list(".,;:!?'\"()[]{}-_/\\|@#$%&*+=<>^~")
MATH = list("×÷−≠≤≥±√π∞°§")
CALC = list("∑∫∂∇′")            # somatorio, integral, parcial, nabla, linha
GREEK = list("ΔδθωφΩαβλμσρεγτη")  # gregas usadas em ASP/engenharia

CHARS = LOWER + UPPER + DIGITS + ACC_LOWER + ACC_UPPER + PUNCT + MATH + CALC + GREEK
assert len(CHARS) == len(set(CHARS)), "caractere duplicado"

PAGE_W, PAGE_H = A4
COLS, ROWS = 8, 10
CELL_W, CELL_H = 22.5 * mm, 25 * mm
GRID_X0 = (PAGE_W - COLS * CELL_W) / 2
GRID_Y0 = 22 * mm
FID = 8 * mm
FID_OFF = 8 * mm
BASELINE_FRAC = 0.30
LIGHT = (0.72, 0.72, 0.72)


def draw_fiducials(c):
    c.setFillGray(0)
    for x in (FID_OFF, PAGE_W - FID_OFF - FID):
        for y in (FID_OFF, PAGE_H - FID_OFF - FID):
            c.rect(x, y, FID, FID, stroke=0, fill=1)


def draw_page(c, chars, page_no, total_pages):
    draw_fiducials(c)
    c.setFillGray(0.45)
    c.setFont("DejaVu", 9)
    c.drawCentredString(PAGE_W / 2, PAGE_H - 12 * mm,
        f"GABARITO DE CALIGRAFIA — página {page_no}/{total_pages} — "
        "imprima em 100% (sem 'ajustar à página')")
    c.setFont("DejaVu", 7.5)
    c.drawCentredString(PAGE_W / 2, PAGE_H - 16 * mm,
        "Caneta PRETA, letras SOLTAS (sem traço de ligação). Um caractere por célula, apoiado na linha tracejada.")
    c.drawCentredString(PAGE_W / 2, PAGE_H - 19.5 * mm,
        "Pernas de g, j, p, q, y descem abaixo da linha. Não toque as bordas da célula.")

    idx = 0
    for r in range(ROWS):
        for col in range(COLS):
            if idx >= len(chars):
                return
            ch = chars[idx]
            idx += 1
            x = GRID_X0 + col * CELL_W
            y = GRID_Y0 + (ROWS - 1 - r) * CELL_H
            c.setStrokeColorRGB(*LIGHT)
            c.setLineWidth(0.6)
            c.setDash()
            c.rect(x, y, CELL_W, CELL_H, stroke=1, fill=0)
            by = y + BASELINE_FRAC * CELL_H
            c.setDash(2, 2)
            c.line(x + 1.5 * mm, by, x + CELL_W - 1.5 * mm, by)
            c.setDash()
            c.setFillColorRGB(*LIGHT)
            c.setFont("DejaVu", 8)
            c.drawString(x + 1.2 * mm, y + CELL_H - 3.6 * mm, ch)


def main():
    pdf_path = "gabarito_fonte_manuscrita.pdf"
    c = canvas.Canvas(pdf_path, pagesize=A4)
    total = (len(CHARS) + COLS * ROWS - 1) // (COLS * ROWS)
    for p in range(total):
        draw_page(c, CHARS[p * COLS * ROWS:(p + 1) * COLS * ROWS], p + 1, total)
        c.showPage()
    c.save()
    mapa = {"cols": COLS, "rows": ROWS, "cell_mm": [22.5, 25.0],
            "grid_x0_mm": GRID_X0 / mm, "grid_y0_mm": GRID_Y0 / mm,
            "fiducial_mm": FID / mm, "fiducial_offset_mm": FID_OFF / mm,
            "baseline_frac": BASELINE_FRAC, "page_mm": [210.0, 297.0],
            "chars": CHARS}
    with open("mapa_caracteres.json", "w", encoding="utf-8") as f:
        json.dump(mapa, f, ensure_ascii=False, indent=1)
    print(f"OK: {pdf_path} ({total} paginas, {len(CHARS)} caracteres)")


if __name__ == "__main__":
    main()
