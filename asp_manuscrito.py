#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Atalho de linha de comando para gerar respostas manuscritas.

    py asp.py tarefa5            # teste rapido: gera JPEG(s) na pasta espelhada
    py asp.py tarefa5 pdf        # entrega: JPEGs por pagina + PDF unico
    py asp.py caminho\\arquivo.md jpeg

O nome sem caminho e procurado em <pasta ASP>\\Respostas_md_*\\.
"""
import glob, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import md_para_imagem as mpi


def achar_md(nome):
    for cand in (nome, nome + ".md"):
        if os.path.isfile(cand):
            return os.path.abspath(cand)
    raiz = os.path.dirname(HERE)
    hits = sorted(glob.glob(os.path.join(raiz, "Respostas_md_*", "**",
                                         nome + ".md"), recursive=True))
    if not hits:
        sys.exit(f"ERRO: nao achei '{nome}.md' em {raiz}{os.sep}Respostas_md_*")
    return hits[0]


def main():
    if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help"):
        sys.exit(__doc__)
    md = achar_md(sys.argv[1])
    modo = (sys.argv[2] if len(sys.argv) > 2 else "jpeg").lower()
    script = os.path.join(HERE, "md_para_imagem.py")
    if modo in ("pdf", "entrega"):
        cmd = [sys.executable, script, md, "--entrega"]
    else:
        cmd = [sys.executable, script, md, "--saida", mpi.pasta_entrega(md)]
    raise SystemExit(subprocess.call(cmd))


if __name__ == "__main__":
    main()
