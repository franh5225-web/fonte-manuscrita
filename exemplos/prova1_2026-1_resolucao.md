# Prova 1 - ASP 1 - 2026.1

Aluno: Francisco Holanda de Melo — resolução no padrão da disciplina.

## Questão 1a — Tensão na barra 1 com carga ZIP (1,0 pt)

Dados: V_2 = 0,95 pu; Z = (0,02 + j0,16) pu; carga em 1 pu: S_n = (0,6 + j0,4) pu; modelo ZIP em P e Q: 30% Z cte, 20% I cte, 50% P cte.

(1) --- R + jX --- (2) -> carga ZIP

Fórmula-mestra: S(V) = S_n*(0,5 + 0,2*V + 0,3*V^2)

S = (0,6 + j0,4)*(0,5 + 0,2*0,95 + 0,3*0,95^2) = (0,6 + j0,4)*0,96075 = (0,5764 + j0,3843) pu

I = (S/V_2)^{*} = (0,6068 − j0,4045) pu

V_1 = V_2 + Z*I = 0,95 + (0,02 + j0,16)*(0,6068 − j0,4045) = (1,0269 + j0,0890) pu

Resultado: bar(V)_1 = 1,0307 ∠4,95° pu

Interpretação: V_1 > V_2 — a fonte precisa manter tensão maior para cobrir a queda em R e X alimentando carga indutiva; em 0,95 pu a carga ZIP consome só 96% da nominal (alívio próprio do modelo).

## Questão 1b — Equipamento na barra 3 (2,0 pt)

Dados: V_1 = 1,02 pu (cte); quero V_2 = 1,00 pu; S_c = (0,8 + j0,1) pu; Z_{LT} = (0,02 + j0,18) pu; trafo X_T = j0,1 pu com tap 1,00:1,02 (lado 3 elevado); S_b = 100 MVA.

(1) --- Z_{LT} --- (2) -- X_T, tap 1,00:1,02 -- (3) -> shunt

Passo 1 — ângulo δ pela potência ativa recebida na barra 2 (com R):

P_r = frac(V_1*V_2)(|Z|)*cos(θ_z − δ) − frac(V_2^2*R)(|Z|^2), com |Z| = 0,1811 pu e θ_z = 83,66°

cos(θ_z − δ) = frac((0,8 + 0,6098)*0,1811)(1,02) = 0,2503 → δ = 8,15°

Passo 2 — corrente e potência recebidas na barra 2:

I_{12} = frac(V_1 − V_2)(Z) = (0,7997 + j0,0350) pu; S_r = V_2*I_{12}^{*} = (0,7997 − j0,0350) pu

Passo 3 — LCK de potências na barra 2:

S_T = S_c − S_r = (0,0003 + j0,1350) pu → P_T = 0 (ok, shunt ideal) e Q_T = 0,135 pu

O trafo deve INJETAR 0,135 pu de reativo na barra 2 → o equipamento da barra 3 precisa GERAR reativo → capacitor.

Passo 4 — referindo a barra 2 ao lado do tap: V_2' = 1,02*1,00 = 1,02 pu; sem P, ângulos iguais:

Q_T = frac(V_2'*(V_3 − V_2'))(X_T) → V_3 = 1,02 + frac(0,135*0,1)(1,02) = 1,0332 pu

I_T = frac(V_3 − V_2')(X_T) = 0,1324 pu; Q_{cap} = V_3*I_T = 0,1367 pu

Resultado: capacitor de 13,7 MVAr na barra 3 (em V_3 = 1,0332 pu). Como o banco é susceptância fixa, a potência nominal em 1,0 pu é 12,8 MVAr.

Interpretação: para sustentar V_2 = 1 pu é preciso fonte de reativo (a LT recebe Q negativo da barra 1); o tap 1,02 eleva V_3 e aumenta a geração efetiva do banco, que entrega 13,5 MVAr na barra 2 após as perdas em X_T.

## Questão 2a — Grandezas em pu (0,5 pt)

Dados: S_b = 30 MVA; Y_b = 0,0066 S → Z_b = frac(1)(Y_b) = 151,52 Ω (V_b = sqrt(Z_b*S_b) = 67,4 kV).

P = frac(20)(30) = 0,667 pu; Q = frac(12)(30) = 0,400 pu

R = frac(4)(151,52) = 0,0264 pu; X = frac(90)(151,52) → j0,594 pu

Interpretação: basta dividir cada grandeza pela base coerente; a base de tensão fica implícita no par (S_b, Y_b).

## Questão 2b — Sistema da Figura 2

Hipótese: lado Y do banco T1 tem tensão de linha sqrt(3)*173 = 300 kV; banco 3×35 = 105 MVA.

Bases: S_b = 100 MVA; V_{b1} = 13,8 kV; V_{b2} = 13,8*frac(300)(14) = 295,71 kV; V_{b4} = 295,71*frac(230)(300) = 226,71 kV.

- X_{T1} = 0,10*(frac(100)(105))*(frac(14)(13,8))^2 = 0,0980 pu
- Z_{b2} = frac(295,71^2)(100) = 874,5 Ω → X_{LT} = frac(400)(874,5) = 0,4574 pu
- X_{T2} = 0,12*(frac(100)(40))*(frac(300)(295,71))^2 = 0,3088 pu
- X_{T3} = 0,14*(frac(100)(60))*(frac(300)(295,71))^2 = 0,2401 pu
- X_{T2} // X_{T3} = frac(0,3088*0,2401)(0,3088 + 0,2401) = 0,1351 pu
- Carga: V_4 = frac(226)(226,71) = 0,9969 pu; φ = arccos(0,9) = 25,84°; S_c = 0,8 ∠25,84° = (0,72 + j0,3487) pu

### i. Tensão na barra 1 (1,25 pt)

I = (S_c/V_4)^{*} = 0,8025 ∠−25,84° = (0,7223 − j0,3498) pu

X_{eq} = 0,0980 + 0,4574 + 0,1351 = 0,6905 pu

V_1 = V_4 + jX_{eq}*I = 0,9969 + j0,6905*(0,7223 − j0,3498) = (1,2384 + j0,4987) pu

Resultado: bar(V)_1 = 1,335 ∠21,9° pu (18,4 kV na zona de 13,8 kV)

Interpretação: X_{eq} elevado (0,69 pu) com carga de 0,8 pu indutiva exige tensão bem acima da nominal na barra 1 — gerador fortemente sobreexcitado; na prática pediria compensação de reativo junto à carga ou ajuste de taps.

### ii. Corrente I_{bc} no delta de T1 (0,75 pt)

Corrente de linha no lado delta (pu da série): I_A = 0,8025 ∠−25,84°

Relação do delta: I_{AB} = frac(−I_A)(1 − a), com 1 − a = sqrt(3) ∠−30° → I_{AB} = 0,4633 ∠184,16° pu

I_{BC} = a^2*I_{AB} = 0,4633 ∠64,16° pu

Base de corrente: I_{b1} = frac(100 MVA)(sqrt(3)*13,8 kV) = 4184 A; corrente de linha = 0,8025*4184 = 3357 A

Resultado: I_{bc} = 0,4633*4184 = 1938 A ∠64,2° (= 3357/sqrt(3))

Interpretação: o enrolamento em delta conduz frac(1)(sqrt(3)) da corrente de linha; a unidade 1F suporta frac(35 MVA)(14 kV) = 2500 A → carregamento de 78%, sem sobrecarga.

### iii. P e Q em T2 e T3 (1,0 pt)

Trafos em paralelo — divisão inversa às reatâncias (mesma tensão nos terminais):

S_{T2} = S_c*frac(X_{T3})(X_{T2} + X_{T3}) = 0,4375*S_c = (0,315 + j0,1526) pu

S_{T3} = 0,5625*S_c = (0,405 + j0,1961) pu

Resultado: T2: 31,5 MW + 15,3 MVAr (35 MVA = 87,5% de 40 MVA); T3: 40,5 MW + 19,6 MVAr (45 MVA = 75% de 60 MVA)

Interpretação: T2 fica proporcionalmente mais carregado que T3; se a carga crescer, T2 atinge o nominal primeiro (com carga total de 91 MVA) — limitação típica de paralelismo com Z% desiguais.

## Questão 3a — Nova LT na rede básica do SIN (0,5 pt)

A necessidade é definida no planejamento: a EPE identifica os reforços nos estudos do PDE/PET e o ONS aponta as necessidades operativas no PAR/PEL; o MME consolida e autoriza. A ANEEL elabora o edital e promove o leilão de transmissão, vencendo quem oferecer a menor RAP. A vencedora constitui SPE, assina contrato de concessão de 30 anos, obtém o licenciamento ambiental e constrói. A operação é integrada ao SIN pelo CPST firmado com o ONS (com CCT/CUST); a manutenção é da transmissora, remunerada pela RAP via TUST (paga por disponibilidade), com fiscalização da ANEEL.

## Questão 3b — LT 500 kV, 200 km, transposta

Dados: r = 0,022 Ω/km; x = 0,35 Ω/km; b = 5,8×10^{-6} S/km; l = 200 km; g = 0.

### i. Ciclo de transposição (0,5 pt)

Três trechos iguais de frac(l)(3) = 66,7 km, com rotação das fases em l/3 e 2l/3 — cada fase ocupa cada posição por 1/3 do comprimento:

- trecho 1 (0 a 66,7 km): posições (sup, meio, inf) = (a, b, c)
- trecho 2 (66,7 a 133,3 km): (c, a, b)
- trecho 3 (133,3 a 200 km): (b, c, a)

Interpretação: equaliza os acoplamentos mútuos → matriz de fases simétrica (z_p na diagonal, z_m fora) e sequências desacopladas, com z_1 = z_p − z_m.

### ii. Modelo da linha (1,0 pt)

l = 200 km → linha MÉDIA (80 < l ≤ 240 km) → modelo π NOMINAL (o π equivalente, com correção hiperbólica, só se justifica para linha longa).

Z = (0,022 + j0,35)*200 = (4,4 + j70) Ω

Y = j5,8×10^{-6}*200 = j1,16×10^{-3} S → frac(Y)(2) = j0,58 mS em cada extremidade

### iii. Tensão no final da LT em vazio (0,5 pt)

Em vazio (I_R = 0): V_S = A*V_R, com A = 1 + frac(Z*Y)(2) = (0,9594 + j0,0026) → |A| = 0,9594

Resultado: |V_R| = frac(1)(0,9594) = 1,0423 pu

Interpretação: efeito Ferranti — a corrente capacitiva da própria linha, circulando pela reatância série, ELEVA a tensão do terminal aberto em 4,2%.

### iv. Compensação shunt prática (1,0 pt)

Critério: |V_R| ≤ 1,05 pu com V_S = 1,0 pu. Como 1,0423 ≤ 1,05, a condição JÁ é atendida sem equipamento.

Resultado: compensação shunt necessária = 0 MVAr (nenhum reator).

Verificação: |V_R| = 1,05 exigiria frac(x*b*l^2)(2) = 0,0476 → l_{lim} = 217 km > 200 km.

Interpretação: a linha gera Q_C = V^2*b*l = 290 MVAr em vazio, mas o critério de tensão pedido não obriga compensação; reatores shunt aqui seriam dimensionados por manobra/rejeição de carga, não pelo perfil em vazio.

## Convenções adotadas

Fasores em pu com S_b = 100 MVA (salvo 2a); ∠ em graus; hipóteses declaradas em cada item; j = operador imaginário; a = 1 ∠120°.
