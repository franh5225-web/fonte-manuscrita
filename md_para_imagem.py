#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Converte Markdown em imagens A4 com fonte manuscrita.

Uso:
    python md_para_imagem.py anotacoes.md [--sem-pauta] [--formato jpeg|png|pdf]
    python md_para_imagem.py resposta.md --entrega     # JPEGs -> PDF unico

Markdown: # ## ### titulos, - listas, 1. listas, > citacao, **negrito**.
Notacao matematica (em qualquer texto):
    V_1  z_eq  V_{base}      subscritos
    X^2  ( )^*  V^{2n}       sobrescritos   (² e ³ tambem funcionam)
    sqrt(3.V_2)              raiz com vinculo sobre o argumento
    bar(I)_12                barra de fasor sobre o simbolo
    a*b                      * vira ponto central de multiplicacao
"""
import argparse, glob, os, re, subprocess, sys
from PIL import Image, ImageDraw, ImageFont

A4_MM = (210, 297)
SUB_ESCALA, SUB_DESLOC = 0.58, 0.20      # subscrito: menor e abaixo da baseline
SUP_ESCALA, SUP_DESLOC = 0.58, -0.52     # sobrescrito: menor e elevado


def abrir_arquivo(caminho):
    if sys.platform == "win32":
        os.startfile(caminho)          # type: ignore[attr-defined]
    elif sys.platform == "darwin":
        subprocess.run(["open", caminho], check=False)
    else:
        subprocess.run(["xdg-open", caminho], check=False)


def pasta_entrega(md_path):
    """Espelha .../Respostas_md*/... -> .../Respostas_Tarefas*/..."""
    partes = os.path.normpath(os.path.abspath(md_path)).split(os.sep)
    for i, seg in enumerate(partes[:-1]):
        if seg.startswith("Respostas_md"):
            partes[i] = seg.replace("Respostas_md", "Respostas_Tarefas", 1)
            destino = os.sep.join(partes[:-1])
            os.makedirs(destino, exist_ok=True)
            return destino
    return os.path.dirname(os.path.abspath(md_path))


def achar_fonte(explicita):
    if explicita:
        return explicita
    here = os.path.dirname(os.path.abspath(__file__))
    ttfs = sorted(glob.glob(os.path.join(here, "fontes", "*.ttf")))
    if not ttfs:
        sys.exit("ERRO: nenhum .ttf em fontes/ — use --fonte caminho/arquivo.ttf")
    return ttfs[0]


# ------------------------------------------------------------ parser
def _argumento(s, i):
    """s[i] == '(' -> (conteudo, indice apos ')')"""
    nivel, j = 1, i + 1
    while j < len(s) and nivel:
        nivel += {"(": 1, ")": -1}.get(s[j], 0)
        j += 1
    return s[i + 1:j - 1], j


def _token(s, i):
    """apos _ ou ^: {…} ou sequencia alfanumerica (ou * ° ′)."""
    if i < len(s) and s[i] == "{":
        j = s.index("}", i) if "}" in s[i:] else len(s)
        return s[i + 1:j], j + 1
    j = i
    while j < len(s) and (s[j].isalnum() or s[j] in "*°′"):
        j += 1
        if s[j - 1] in "*°′":
            break
    return s[i:j], j


def _tem_alto(nos):
    """True se ha sobrescrito/fracao no conteudo (raiz precisa ser maior)."""
    for no in nos:
        if no[0] in ("sup", "frac"):
            return True
        for sub in no[1:]:
            if isinstance(sub, list) and _tem_alto(sub):
                return True
    return False


def parse_math(s):
    """string -> lista de nos: txt/sub/sup/sqrt/bar/dot"""
    s = s.replace("²", "^2").replace("³", "^3")
    nos, buf, i = [], "", 0

    def flush():
        nonlocal buf
        if buf:
            nos.append(("txt", buf)); buf = ""

    while i < len(s):
        if s.startswith("sqrt(", i):
            flush(); arg, i = _argumento(s, i + 4); nos.append(("sqrt", parse_math(arg)))
        elif s.startswith("bar(", i):
            flush(); arg, i = _argumento(s, i + 3); nos.append(("bar", parse_math(arg)))
        elif s.startswith("ang(", i):
            flush(); arg, i = _argumento(s, i + 3); nos.append(("ang", parse_math(arg)))
        elif s.startswith("frac(", i):
            flush(); num, i = _argumento(s, i + 4)
            den = ""
            if i < len(s) and s[i] == "(":
                den, i = _argumento(s, i)
            nos.append(("frac", parse_math(num), parse_math(den)))
        elif s[i] == "_" and i + 1 < len(s):
            flush(); tok, i = _token(s, i + 1); nos.append(("sub", parse_math(tok)))
        elif s[i] == "^" and i + 1 < len(s):
            flush(); tok, i = _token(s, i + 1)
            # ^* e o conjugado: o asterisco fica literal, nao vira ponto
            nos.append(("sup", [("txt", "*")] if tok == "*" else parse_math(tok)))
        elif s[i] == "*":
            flush(); nos.append(("dot",)); i += 1
        else:
            buf += s[i]; i += 1
    flush()
    return nos


def _proteger_espacos(s):
    """troca espacos por \\x00 dentro dos argumentos de sqrt(/bar( para a
    construcao inteira permanecer numa unica 'palavra' (vinculo continuo)."""
    def fim_grupo(j):
        nivel = 1
        j += 1
        while j < len(s) and nivel:
            nivel += {"(": 1, ")": -1}.get(s[j], 0)
            j += 1
        return j

    out, i = [], 0
    while i < len(s):
        m = re.match(r"(sqrt|bar|ang|frac)\(", s[i:])
        if m:
            j = fim_grupo(i + m.end() - 1)
            if m.group(1) == "frac" and j < len(s) and s[j] == "(":
                j = fim_grupo(j)                       # segundo grupo do frac
            out.append(s[i:j].replace(" ", "\x00"))
            i = j
        else:
            out.append(s[i]); i += 1
    return "".join(out)


def _ang_auto(texto):
    """troca ∠<valor> por ang(<valor>); aceita virgula decimal (8,15°)."""
    out, i = [], 0
    while i < len(texto):
        if texto[i] == "∠":
            j = i + 1
            while j < len(texto) and texto[j] == " ":
                j += 1
            k = j
            while k < len(texto):
                c = texto[k]
                if c.isalnum() or c in "°.^{}+-_−":   # inclui menos U+2212
                    k += 1
                elif c == "," and k + 1 < len(texto) and texto[k + 1].isdigit():
                    k += 1
                else:
                    break
            if k > j:
                out.append(f"ang({texto[j:k]})")
                i = k
                continue
        out.append(texto[i]); i += 1
    return "".join(out)


def tokenizar(texto):
    """remove marcadores ** e ` (caneta nao tem negrito); * e _ sao matematica."""
    out = []
    for parte in re.split(r"\*\*(.+?)\*\*", texto):
        limpo = parte.replace("`", "")
        if limpo:
            out.append((limpo, False))
    return out or [("", False)]


# ---------------------------------------------------------- renderer
class Tipografo:
    def __init__(self, cfg):
        self.cfg = cfg
        self._fontes, self._tracos, self._diags = {}, {}, {}

    def F(self, px):
        px = max(8, int(px))
        if px not in self._fontes:
            self._fontes[px] = ImageFont.truetype(self.cfg["fonte"], px)
        return self._fontes[px]

    def traco(self, w, px):
        """imagem do glifo '−' esticada ate w (vinculo/barra manuscritos)."""
        w = max(4, int(w))
        key = (w, int(px))
        if key not in self._tracos:
            f = self.F(px)
            bb = f.getbbox("−")
            im = Image.new("L", (bb[2] + 2, bb[3] + 2), 0)
            ImageDraw.Draw(im).text((0, 0), "−", font=f, fill=255)
            im = im.crop(im.getbbox())
            self._tracos[key] = im.resize((w, max(2, im.height)), Image.LANCZOS)
        return self._tracos[key]

    def diagonal(self, h, px):
        """glifo '/' com altura h e inclinacao ~70 graus (tan 70 ~ 2,75)."""
        h = max(6, int(h))
        key = (h, int(px))
        if key not in self._diags:
            f = self.F(px)
            bb = f.getbbox("/")
            im = Image.new("L", (bb[2] + 2, bb[3] + 2), 0)
            ImageDraw.Draw(im).text((0, 0), "/", font=f, fill=255)
            im = im.crop(im.getbbox())
            self._diags[key] = im.resize((max(3, int(h / 2.75)), h),
                                         Image.LANCZOS)
        return self._diags[key]

    def desenhar(self, im, d, nos, x, base_y, px, negrito, tinta=True):
        """desenha (ou so mede, tinta=False) e retorna largura total."""
        cor = self.cfg["cor_tinta"]
        stroke = 1 if negrito else 0
        x0 = x
        for no in nos:
            tipo = no[0]
            if tipo == "txt":
                f = self.F(px)
                if tinta:
                    d.text((x, base_y), no[1], font=f, fill=cor, anchor="ls",
                           stroke_width=stroke, stroke_fill=cor if negrito else None)
                x += d.textlength(no[1], font=f)
            elif tipo == "dot":
                f = self.F(px)
                pad = px * 0.10
                if tinta:
                    d.text((x + pad, base_y - px * 0.20), ".", font=f, fill=cor,
                           anchor="ls", stroke_width=stroke)
                x += d.textlength(".", font=f) + 2 * pad
            elif tipo == "sub":
                x += self.desenhar(im, d, no[1], x, base_y + SUB_DESLOC * px,
                                   px * SUB_ESCALA, negrito, tinta)
            elif tipo == "sup":
                x += self.desenhar(im, d, no[1], x, base_y + SUP_DESLOC * px,
                                   px * SUP_ESCALA, negrito, tinta)
            elif tipo == "bar":
                w = self.desenhar(im, d, no[1], x, base_y, px, negrito, False)
                if tinta:
                    self.desenhar(im, d, no[1], x, base_y, px, negrito, True)
                    barra = self.traco(w * 0.88, px)
                    im.paste(cor, (int(x + 0.06 * w), int(base_y - 0.86 * px)),
                             barra)
                x += w
            elif tipo == "frac":
                pxf = px * 0.72
                wn = self.desenhar(im, d, no[1], 0, 0, pxf, negrito, False)
                wd = self.desenhar(im, d, no[2], 0, 0, pxf, negrito, False)
                wbar = max(wn, wd) + px * 0.40
                eixo = base_y - px * 0.34              # linha da fracao
                if tinta:
                    self.desenhar(im, d, no[1], x + (wbar - wn) / 2,
                                  eixo - px * 0.34, pxf, negrito, True)
                    barra = self.traco(wbar, px)
                    im.paste(cor, (int(x), int(eixo - barra.height / 2)), barra)
                    self.desenhar(im, d, no[2], x + (wbar - wd) / 2,
                                  eixo + pxf * 1.12, pxf, negrito, True)
                x += wbar
            elif tipo == "ang":
                h = px * 0.66                       # acompanha a altura dos numeros
                dia = self.diagonal(h, px)
                wdia = dia.width + px * 0.08
                wa = self.desenhar(im, d, no[1], x + wdia, base_y,
                                   px, negrito, False)
                wtot = wdia + wa
                if tinta:
                    # tinta "firme" (ignora a ponta esmaecida do traco manuscrito)
                    def _firme(g):
                        bb = g.point(lambda v: 255 if v >= 128 else 0).getbbox()
                        return bb if bb else (0, 0, g.width, g.height)
                    barra = self.traco(wtot + px * 0.10, px)
                    y_barra = int(base_y + px * 0.08)
                    x_dia = int(x)
                    # coluna da ponta inferior da diagonal (tinta firme do rodape)
                    rodape = dia.crop((0, dia.height - max(3, dia.height // 6),
                                       dia.width, dia.height))
                    tip = _firme(rodape)[0]
                    # vertice soldado: extremidade esquerda da barra coincide
                    # com a ponta inferior da diagonal
                    x_bar = x_dia + tip - _firme(barra)[0]
                    if x_bar < x_dia:               # alarga p/ manter cobertura a direita
                        barra = self.traco(wtot + px * 0.10 + (x_dia - x_bar), px)
                        x_bar = x_dia + tip - _firme(barra)[0]
                    # desce a diagonal ate dentro da barra (solda vertical)
                    y_dia = int(y_barra + barra.height / 2 - h) + max(2, int(px * 0.08))
                    im.paste(cor, (x_dia, y_dia), dia)
                    self.desenhar(im, d, no[1], x + wdia, base_y,
                                  px, negrito, True)
                    im.paste(cor, (x_bar, y_barra), barra)
                x += wtot + px * 0.15
            elif tipo == "sqrt":
                px_r = px * (1.30 if _tem_alto(no[1]) else 1.0)
                f = self.F(px_r)
                bbr = f.getbbox("√")               # (x0,y0,x1,y1) rel. origem "ls"
                asc = f.getmetrics()[0]
                w_r = d.textlength("√", font=f)
                w_a = self.desenhar(im, d, no[1], x + w_r, base_y, px, negrito, False)
                if tinta:
                    d.text((x, base_y), "√", font=f, fill=cor, anchor="ls",
                           stroke_width=stroke)
                    topo = base_y - asc + bbr[1]   # y do topo do radical
                    barra = self.traco(w_a + px * 0.25, px)
                    im.paste(cor, (int(x + w_r * 0.82), int(topo)), barra)
                    self.desenhar(im, d, no[1], x + w_r, base_y, px, negrito, True)
                x += w_r + w_a + px * 0.25
        return x - x0


class Pagina:
    def __init__(self, cfg, num):
        self.cfg = cfg
        self.im = Image.new("RGB", cfg["tam_px"], cfg["cor_papel"])
        self.d = ImageDraw.Draw(self.im)
        self.y = cfg["margem_px"] + cfg["pitch"]
        self.num = num
        if cfg["pauta"]:
            y = self.y
            while y < cfg["tam_px"][1] - cfg["margem_px"] * 0.6:
                self.d.line([(cfg["margem_px"] * 0.6, y),
                             (cfg["tam_px"][0] - cfg["margem_px"] * 0.6, y)],
                            fill=(191, 205, 224), width=2)
                y += cfg["pitch"]

    def cabe(self):
        return self.y <= self.cfg["tam_px"][1] - self.cfg["margem_px"]


def renderizar(md_texto, cfg):
    paginas = [Pagina(cfg, 1)]
    tip = Tipografo(cfg)

    def nova_linha(n=1):
        paginas[-1].y += int(cfg["pitch"] * n)
        if not paginas[-1].cabe():
            paginas.append(Pagina(cfg, len(paginas) + 1))

    def escrever(tokens, escala=1.0, indent=0, sublinha=False):
        px = cfg["tamanho"] * escala
        p = paginas[-1]
        x = cfg["margem_px"] + indent
        x_max = cfg["tam_px"][0] - cfg["margem_px"]
        ini = x
        for texto, negrito in tokens:
            texto = texto.replace("→", "->").replace("⇒", "=>")
            texto = _ang_auto(texto)
            texto = _proteger_espacos(texto)
            for palavra in re.split(r"(\s+)", texto):
                if not palavra:
                    continue
                palavra = palavra.replace("\x00", " ")
                if palavra.isspace():
                    x += p.d.textlength(" " * len(palavra), font=tip.F(px))
                    continue
                nos = parse_math(palavra)
                w = tip.desenhar(p.im, p.d, nos, x, p.y, px, negrito, tinta=False)
                if x + w > x_max:
                    if sublinha:
                        p.d.line([(ini, p.y + 8), (x, p.y + 8)],
                                 fill=cfg["cor_tinta"], width=3)
                    nova_linha()
                    p = paginas[-1]
                    x = cfg["margem_px"] + indent
                tip.desenhar(p.im, p.d, nos, x, p.y, px, negrito, tinta=True)
                x += w
        if sublinha:
            p.d.line([(ini, p.y + 8), (x, p.y + 8)], fill=cfg["cor_tinta"], width=3)

    def altura_paragrafo(tokens, escala=1.0, indent=0):
        """Mede quantas linhas o paragrafo vai ocupar, sem desenhar nada
        (mesma logica de quebra de linha de escrever(), so medindo)."""
        px = cfg["tamanho"] * escala
        p = paginas[-1]
        x = cfg["margem_px"] + indent
        x_max = cfg["tam_px"][0] - cfg["margem_px"]
        linhas = 1
        for texto, negrito in tokens:
            texto = texto.replace("→", "->").replace("⇒", "=>")
            texto = _ang_auto(texto)
            texto = _proteger_espacos(texto)
            for palavra in re.split(r"(\s+)", texto):
                if not palavra:
                    continue
                palavra = palavra.replace("\x00", " ")
                if palavra.isspace():
                    x += p.d.textlength(" " * len(palavra), font=tip.F(px))
                    continue
                nos = parse_math(palavra)
                w = tip.desenhar(p.im, p.d, nos, x, p.y, px, negrito, tinta=False)
                if x + w > x_max:
                    linhas += 1
                    x = cfg["margem_px"] + indent
                x += w
        return linhas

    def paragrafo_cabe_inteiro(tokens):
        """Se o paragrafo cabe inteiro numa pagina (nova ou atual) mas NAO cabe
        no espaco restante da pagina atual, forca quebra de pagina ANTES de
        escrever - evita paragrafo cortado no meio entre paginas."""
        n_linhas = altura_paragrafo(tokens)
        altura_nec = n_linhas * cfg["pitch"]
        altura_util = (cfg["tam_px"][1] - cfg["margem_px"]) - (cfg["margem_px"] + cfg["pitch"])
        espaco_restante = (cfg["tam_px"][1] - cfg["margem_px"]) - paginas[-1].y
        if altura_nec <= altura_util and altura_nec > espaco_restante:
            paginas.append(Pagina(cfg, len(paginas) + 1))

    # une linhas consecutivas de um mesmo paragrafo
    logicas, buf = [], []
    ESTRUT = re.compile(r"^(\s*)([-*]\s|\d+\.\s|#{1,3}\s|>|```)")
    for ln in md_texto.splitlines():
        if ln.strip() and not ESTRUT.match(ln):
            buf.append(ln.strip())
        else:
            if buf:
                logicas.append(" ".join(buf)); buf = []
            logicas.append(ln)
    if buf:
        logicas.append(" ".join(buf))

    em_codigo = False
    for linha in logicas:
        crua = linha.rstrip()
        if crua.startswith("```"):
            em_codigo = not em_codigo
            continue
        if not crua.strip():
            nova_linha(0.6)
            continue
        m = re.match(r"^(#{1,3})\s+(.*)", crua)
        if m and not em_codigo:
            nivel = len(m.group(1))
            escala = {1: 1.55, 2: 1.3, 3: 1.15}[nivel]
            nova_linha()
            escrever(tokenizar(m.group(2)), escala,
                     sublinha=nivel <= 2 and cfg["sublinhar"])
            nova_linha()
            continue
        m = re.match(r"^(\s*)-\s+(.*)", crua)
        if m and not em_codigo:
            indent = int(cfg["tamanho"] * 0.9) * (1 + len(m.group(1)) // 2)
            escrever([("- ", False)] + tokenizar(m.group(2)), 1.0, indent)
            nova_linha()
            continue
        m = re.match(r"^(\s*)(\d+)\.\s+(.*)", crua)
        if m and not em_codigo:
            indent = int(cfg["tamanho"] * 0.9) * (1 + len(m.group(1)) // 2)
            escrever([(m.group(2) + ". ", False)] + tokenizar(m.group(3)), 1.0, indent)
            nova_linha()
            continue
        m = re.match(r"^>\s?(.*)", crua)
        if m and not em_codigo:
            p = paginas[-1]
            y0 = p.y
            escrever(tokenizar(m.group(1)), 1.0, int(cfg["tamanho"] * 1.1))
            paginas[-1].d.line([(cfg["margem_px"] + 6, y0 - cfg["tamanho"]),
                                (cfg["margem_px"] + 6, paginas[-1].y)],
                               fill=(150, 150, 150), width=4)
            nova_linha()
            continue
        toks_par = tokenizar(crua)
        # 2026-08-30: paragrafo_cabe_inteiro() desativada a pedido do Francisco
        # ("pode deixar que os paragrafos se quebrem entre as paginas") -- a
        # funcao continua definida acima, caso ele peca para reativar depois.
        escrever(toks_par)
        nova_linha()
    return [p.im for p in paginas]


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("entrada", help="arquivo .md")
    ap.add_argument("--fonte", default=None, help=".ttf da caligrafia")
    ap.add_argument("--formato", default="jpeg", choices=["jpeg", "png", "pdf"])
    ap.add_argument("--tamanho", type=int, default=34, help="tamanho da letra (px)")
    ap.add_argument("--dpi", type=int, default=150)
    ap.add_argument("--pauta", action="store_true",
                    help="liga as linhas de caderno; tem prioridade sobre --sem-pauta")
    ap.add_argument("--sem-pauta", action="store_true",
                    help="desliga as linhas de caderno")
    ap.add_argument("--sublinhar", action="store_true",
                    help="sublinha titulos # e ## (desligado por padrao)")
    ap.add_argument("--saida", default=None, help="pasta de saida")
    ap.add_argument("--abrir", action="store_true", help="abre o resultado")
    ap.add_argument("--entrega", action="store_true",
                    help="md -> JPEGs -> PDF unico; espelha Respostas_Tarefas*")
    args = ap.parse_args()

    cfg = {
        "fonte": achar_fonte(args.fonte),
        "tamanho": args.tamanho,
        "tam_px": (int(A4_MM[0] / 25.4 * args.dpi), int(A4_MM[1] / 25.4 * args.dpi)),
        "margem_px": int(20 / 25.4 * args.dpi),
        "pitch": int(args.tamanho * 1.55),
        "pauta": args.pauta or not args.sem_pauta,
        "sublinhar": args.sublinhar,
        "cor_papel": (253, 251, 244),
        "cor_tinta": (28, 28, 70),
    }
    texto = open(args.entrada, encoding="utf-8").read()
    imagens = renderizar(texto, cfg)

    base = os.path.splitext(os.path.basename(args.entrada))[0]
    if args.entrega:
        destino = args.saida or pasta_entrega(args.entrada)
        pasta_jpeg = os.path.join(destino, base + "_paginas")
        os.makedirs(pasta_jpeg, exist_ok=True)
        gerados = []
        for i, im in enumerate(imagens, 1):            # etapa 1: md -> JPEG
            c = os.path.join(pasta_jpeg, f"{base}_p{i}.jpeg")
            im.save(c, quality=92)
            gerados.append(c)
        paginas = [Image.open(c).convert("RGB") for c in gerados]
        pdf = os.path.join(destino, base + ".pdf")     # etapa 2: JPEG -> PDF
        paginas[0].save(pdf, save_all=True, append_images=paginas[1:],
                        resolution=args.dpi)
        for c in gerados + [pdf]:
            print("gerado:", c)
        if args.abrir:
            abrir_arquivo(pdf)
        return
    pasta = args.saida or os.path.dirname(os.path.abspath(args.entrada))
    os.makedirs(pasta, exist_ok=True)
    gerados = []
    if args.formato == "pdf":
        caminho = os.path.join(pasta, base + ".pdf")
        imagens[0].save(caminho, save_all=True, append_images=imagens[1:],
                        resolution=args.dpi)
        gerados.append(caminho)
    else:
        for i, im in enumerate(imagens, 1):
            caminho = os.path.join(pasta, f"{base}_p{i}.{args.formato}")
            im.save(caminho, quality=92)
            gerados.append(caminho)
    for c in gerados:
        print("gerado:", c)
    if args.abrir and gerados:
        abrir_arquivo(gerados[0])


if __name__ == "__main__":
    main()
