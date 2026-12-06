## Distribuição de inclinações de ruas — São Carlos (SP)
### Objetivo
Documentar a razão com que cada inclinação percentual (em valor absoluto, arredondada para inteiro) aparece na malha viária de São Carlos (SP).
### Metodologia (resumo)
- Recorte: consulta por lugar via OSM (`São Carlos, São Paulo, Brazil`).
- Rede viária: `network_type=drive`, `simplify=False`.
- Elevação: default SRTM via `srtm.py` (tiles sob demanda e cache).
- Inclinação por segmento: \(s = 100 * (\Delta h / d)\), com \(|s|\) e bin inteiro por arredondamento.
- Peso da razão: comprimento horizontal do segmento (m).
- Filtro: segmentos com comprimento < 10.0 m são descartados.
- Bins: valores acima de 30% são agrupados em **30% (≥)**.

### Resultados
- Segmentos usados: 62231
- Comprimento total analisado: 3899967.78 m

Tabela (bin de inclinação inteira → comprimento total → razão):

| inclinacao_int_% | comprimento_m | razao |
|---:|---:|---:|
| 0 | 1028988.91 | 0.263845 |
| 1 | 530539.08 | 0.136037 |
| 2 | 496533.65 | 0.127317 |
| 3 | 386150.42 | 0.099014 |
| 4 | 344376.17 | 0.088302 |
| 5 | 235605.21 | 0.060412 |
| 6 | 190064.56 | 0.048735 |
| 7 | 143200.95 | 0.036718 |
| 8 | 115386.15 | 0.029586 |
| 9 | 75373.05 | 0.019327 |
| 10 | 57586.95 | 0.014766 |
| 11 | 48842.89 | 0.012524 |
| 12 | 34970.39 | 0.008967 |
| 13 | 30208.60 | 0.007746 |
| 14 | 22836.82 | 0.005856 |
| 15 | 20136.52 | 0.005163 |
| 16 | 16484.13 | 0.004227 |
| 17 | 12340.60 | 0.003164 |
| 18 | 10831.84 | 0.002777 |
| 19 | 10918.18 | 0.002800 |
| 20 | 7863.97 | 0.002016 |
| 21 | 6965.79 | 0.001786 |
| 22 | 7489.70 | 0.001920 |
| 23 | 5753.73 | 0.001475 |
| 24 | 4858.90 | 0.001246 |
| 25 | 3239.28 | 0.000831 |
| 26 | 4484.33 | 0.001150 |
| 27 | 3567.81 | 0.000915 |
| 28 | 3673.18 | 0.000942 |
| 29 | 1935.41 | 0.000496 |
| 30 | 38760.61 | 0.009939 |

### Observações e limitações
- A elevação SRTM tem resolução limitada; ruído pode afetar segmentos curtos (por isso o filtro mínimo de comprimento).
- O recorte por “lugar” no OSM pode divergir ligeiramente do limite administrativo oficial; isso é ajustável trocando o recorte por polígono.
