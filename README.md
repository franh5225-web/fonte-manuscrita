# Caligrafia manuscrita: fonte TTF + Markdown → "papel"

Transforme a sua letra em uma fonte TTF instalável e converta arquivos
Markdown em páginas A4 (JPEG/PNG/PDF) que parecem escritas à mão — tudo
processado **localmente**, sem enviar sua caligrafia a nenhum site.

Feito para anotações de engenharia: além do português completo (acentos),
a grade de captura inclui símbolos matemáticos (∑ ∫ ∂ ∇ √ ≠ ≤ ≥ ±) e
letras gregas (Δ δ θ ω φ Ω α β λ μ σ ρ ε γ τ η).

![amostra](exemplos/amostra.png)

## Instalação

Requer Python 3.10+.

```bash
pip install -r requirements.txt        # Linux/macOS
py -m pip install -r requirements.txt  # Windows (launcher py)
```

**Windows:** se `python` abrir a Microsoft Store em vez do Python instalado,
use sempre o launcher `py` (as tasks do VS Code deste projeto já fazem isso),
ou desative o alias em Configurações → Aplicativos → Aliases de execução.

## Uso: Markdown → imagem manuscrita

```bash
python md_para_imagem.py anotacoes.md                     # JPEG, um por página
python md_para_imagem.py anotacoes.md --pauta             # com linhas de caderno
python md_para_imagem.py anotacoes.md --formato pdf       # PDF multipágina
python md_para_imagem.py anotacoes.md --fonte fontes/SuaFonte.ttf --tamanho 40
```

No **VS Code**: abra esta pasta, abra o `.md` e pressione `Ctrl+Shift+B`
(a task padrão em `.vscode/tasks.json` roda o conversor no arquivo aberto).
O conversor usa o primeiro `.ttf` encontrado em `fontes/` — troque pelo seu.

### Modo entrega (trabalhos em PDF)

```bash
python md_para_imagem.py resposta.md --entrega
```

Gera, nesta ordem: JPEG por página → PDF único com todas as páginas.
Convenção de pastas (a task "Entrega ASP" do VS Code usa isso): se o `.md`
está em uma pasta `Respostas_md_<sufixo>/`, a saída vai para a pasta irmã
`Respostas_Tarefas_<sufixo>/` (PDF na raiz, JPEGs em `<nome>_paginas/`).
Fora dessa convenção, a saída fica ao lado do `.md` (ou use `--saida`).

Atalho de terminal (`asp_manuscrito.py`, na raiz do repositório e da pasta do semestre):

```bash
py asp_manuscrito.py tarefa5        # teste: JPEG(s) na pasta espelhada
py asp_manuscrito.py tarefa5 pdf    # entrega: JPEGs + PDF único
```

O nome sem caminho é procurado automaticamente em `Respostas_md_*/`.

Suporte Markdown: `#`/`##`/`###` (títulos sublinhados), listas `-` e `1.`,
citações `>`, `**negrito**` (traço reforçado; títulos sem sublinhado — use --sublinhar para tê-lo); `` `código` `` tem os
marcadores removidos.

### Notação matemática (estilo caderno de engenharia)

| Você escreve | Sai no papel |
|---|---|
| `V_1`, `z_eq`, `V_{base}` | subscrito pequeno e baixo |
| `X^2`, `V^{2n}`, `( )^*`, `V²` | sobrescrito elevado |
| `sqrt(x_d + x_q^2)` | raiz com vínculo cobrindo todo o argumento |
| `bar(I)_12` | barra de fasor sobre o símbolo |
| `a*b` | ponto central de multiplicação (·) |
| `frac(V_1 - V_2)(z_eq)` | fração empilhada com traço horizontal |
| `1,02∠8,15°` ou `ang(8,15°)` | ângulo de fasor (diagonal + linha sob o valor) |
| `→` ou `->` | seta manuscrita |

Demonstrações em `exemplos/matematica.md` e `exemplos/matematica2.md` → `exemplos/matematica_p1.jpeg`.

O `*` solto vira ponto de multiplicação — para negrito continue usando
`**texto**`.

## Crie a fonte com a SUA letra

1. Imprima `criar_fonte/gabarito_fonte_manuscrita.pdf` em **100%**
   (sem "ajustar à página").
2. Preencha com caneta **preta**, um caractere por célula, apoiado na linha
   tracejada, letras **soltas** (sem traço de ligação — fontes não emendam
   letras). Pernas de g, j, p, q, y descem abaixo da linha.
3. Escaneie a 300 dpi (ou fotografe de cima, folha plana, boa luz, os 4
   quadrados pretos visíveis) e salve como JPG/PNG, uma imagem por página.
4. Rode:

   ```bash
   cd criar_fonte
   python segmentar.py pagina1.jpg pagina2.jpg
   python fazer_fonte.py --nome "SeuNome"
   ```

5. Instale o `.ttf` gerado (clique direito → Instalar) e/ou copie para
   `fontes/`. Pronto: Word, VS Code e este conversor usam a sua letra.

Para refazer um único caractere depois, veja
`criar_fonte/substituir_glifo_exemplo.py`.

## Estrutura

```
md_para_imagem.py      conversor Markdown → JPEG/PNG/PDF
fontes/                fontes .ttf dos usuários
criar_fonte/           pipeline: gabarito → segmentação → TTF
exemplos/              exemplo.md e saídas de demonstração
.vscode/tasks.json     Ctrl+Shift+B no VS Code
originais/             (fora do git) scans pessoais usados na criação
```

## Limitações conhecidas

- Letras não se ligam como cursiva emendada (cada glifo é isolado).
- Caracteres fora do conjunto capturado (ex.: ² ³ ≈ ∈) não aparecem.
- Sem kerning: espaçamento uniforme por glifo.
- Matrizes/frações grandes são trabalho do editor de equações, não da fonte.
