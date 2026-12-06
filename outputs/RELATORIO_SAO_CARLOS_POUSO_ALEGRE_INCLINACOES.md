## Distribuição de inclinações — trajeto São Carlos (SP) → Pouso Alegre (MG)
### Objetivo
Documentar a razão com que cada inclinação percentual (em valor absoluto, arredondada para inteiro) aparece nos segmentos da **rota rodoviária de menor comprimento** na rede OSM (`drive`) entre dois pontos geocodificados (origem e destino).
### Metodologia (resumo)
- Origem (geocode OSM): `São Carlos, São Paulo, Brazil`.
- Destino (geocode OSM): `Pouso Alegre, Minas Gerais, Brazil`.
- Grafo na caixa limitadora `(left,bottom,right,top)`: `(-47.931154, -22.274386, -45.892724, -21.978040)` (margem `bbox_margin_deg=0.04`).
- Rota: menor caminho com peso `length` entre nós mais próximos dos dois pontos (`route_nodes=5318`).
- Rede viária: `network_type=drive`, `simplify=False`.
- Elevação: SRTM via `srtm.py` (apenas nós incidentes aos segmentos da rota).
- Inclinação por segmento: \(s = 100 * (\Delta h / d)\), com \(|s|\) e bin inteiro por arredondamento.
- Peso da razão: comprimento horizontal do segmento (m).
- Filtro: segmentos com comprimento < 10.0 m são descartados.
- Bins: valores acima de 30% são agrupados em **30% (≥)**.

### Resultados
- Nós origem/destino na rede: `9190978077` → `2497826727`.
- Segmentos da rota (após filtro de comprimento): 4461
- Comprimento total analisado (soma dos segmentos ponderadores): 246310.78 m

Tabela (bin de inclinação inteira → comprimento total → razão):

| inclinacao_int_% | comprimento_m | razao |
|---:|---:|---:|
| 0 | 74745.32 | 0.303459 |
| 1 | 38409.59 | 0.155940 |
| 2 | 27259.73 | 0.110672 |
| 3 | 18886.09 | 0.076676 |
| 4 | 18072.21 | 0.073372 |
| 5 | 11750.61 | 0.047706 |
| 6 | 9906.54 | 0.040220 |
| 7 | 6505.95 | 0.026414 |
| 8 | 4721.40 | 0.019168 |
| 9 | 4439.70 | 0.018025 |
| 10 | 3577.57 | 0.014525 |
| 11 | 2785.32 | 0.011308 |
| 12 | 2493.82 | 0.010125 |
| 13 | 1522.36 | 0.006181 |
| 14 | 1460.37 | 0.005929 |
| 15 | 1437.35 | 0.005836 |
| 16 | 1423.02 | 0.005777 |
| 17 | 807.98 | 0.003280 |
| 18 | 1371.98 | 0.005570 |
| 19 | 1046.88 | 0.004250 |
| 20 | 815.09 | 0.003309 |
| 21 | 1049.70 | 0.004262 |
| 22 | 569.54 | 0.002312 |
| 23 | 684.94 | 0.002781 |
| 24 | 549.36 | 0.002230 |
| 25 | 260.27 | 0.001057 |
| 26 | 649.16 | 0.002636 |
| 27 | 499.74 | 0.002029 |
| 28 | 379.30 | 0.001540 |
| 29 | 515.06 | 0.002091 |
| 30 | 7714.83 | 0.031322 |

### Observações e limitações
- A elevação SRTM tem resolução limitada; ruído pode afetar segmentos curtos (por isso o filtro mínimo de comprimento).
- Este relatório descreve **uma** rota de menor distância na rede OSM disponível na caixa limitadora; não inclui todas as vias possíveis entre as cidades nem impõe itinerário oficial de rodovia.
