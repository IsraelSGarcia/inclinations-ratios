## Potência média da bateria — modelo São Carlos (SP)

Relatório gerado por `scripts/ebike_power_sao_carlos.py` (reprodutível).

### Parâmetros fixos (rastreabilidade)

| Símbolo | Valor | Unidade / nota |
|---|---:|---|
| Massa total \(m\) | 105.0 | kg (70 + 30 + 5) |
| Velocidade **alvo** \(v\) | 32.0 | km/h (atingida quando motor+bixo permitem) |
| \(C_{rr}\) | 0.008 | — |
| \(C_d A\) | 0.4 | m² |
| \\(\\rho\\) (ar) | 1.15 | kg/m³ (altitude moderada) |
| \(g\) | 9.81 | m/s² |
| Auxílio humano | 100.0 | W |
| \\(\\eta\\) (elétrico \\(\\to\\) mecânico na roda) | 0.8 | — |
| Potência elétrica nominal máx. motor | 1000.0 | W (teto na bateria / entrada) |
| \(\\Rightarrow P_{\\mathrm{motor,mec,max}} = \\eta \\cdot P_{\\mathrm{elec,max}}\\) | 800.0 | W |
| Bin inclinação ≥30% (OSM) | inclinação representativa | 30.0% (ver sensibilidade) |

Fonte de pesos: `outputs/sao_carlos_slope_distribution_by_length.csv`.

### Modelo de limite

- Subida: se \(P_{\\mathrm{dem}}(v_{\\mathrm{alvo}}) \\leq P_{\\mathrm{human}} + P_{\\mathrm{motor,mec,max}}\\), mantém-se \(v = v_{\\mathrm{alvo}}\\).
- Caso contrário, resolve-se \(v < v_{\\mathrm{alvo}}\\) com \(P_{\\mathrm{dem}}(v) = P_{\\mathrm{human}} + P_{\\mathrm{motor,mec,max}}\\) (motor saturado).
- Descida: mantém-se o teto \(v_{\\mathrm{alvo}}\\) com freio dissipando o excesso quando \(P_{\\mathrm{dem}}=0\\).

### Geometria da roda (29×2,10)

| Grandeza | Valor |
|---|---:||
| Diâmetro externo estimado | 0.7287 m |
| Raio | 0.3643 m |
| Velocidade média ponderada (modelo) | 31.38 km/h |
| RPM médio (ponderado, \\(\\approx v/r\\)) | 228.48 rpm |

Torque médio ponderado (motor, cubo direto \\(\\approx\\) roda): **10.29 N·m**.

### Referência: \(P_{\\mathrm{base}}\\) só a **velocidade alvo** (arrasto+rolamento)

| Grandeza | Valor |
|---|---:||
| \\(\\sum_G w_G\\) | 1.000000000000 |
| \\(\\sum_G w_G \\sin\\theta(G)\\) | 0.037465898394 |
| \\(P_{\\mathrm{base}}\\) a \(v=v_{\\mathrm{alvo}}\\) | 234.784351 W |

### Médias ponderadas (50% subida / 50% descida, distribuição CSV)

| Grandeza | Valor |
|---|---:||
| \\(\\sum_G w_G P_{\\mathrm{up,tot}}\\) (equilíbrio) | 500.747693 W |
| \\(\\sum_G w_G P_{\\mathrm{down,tot}}\\) (equilíbrio) | 88.013627 W |
| \\(\\bar P_{\\mathrm{tot,mec}}\\) | 294.380660 W |
| \\(\\bar P_{\\mathrm{motor,mec}}\\) | 221.095330 W |

### Resultado: potência elétrica média da bateria

| Métrica | Valor (W) |
|---|---:||
| \\(\\bar P_{\\mathrm{batt}}\\) (média ponderada; \\(\\eta=0.8\\)) | **276.3692** |
| Sensibilidade: mesma simulação com \\(\\eta=0.75\\) e \\(\\eta=0.85\\) (teto mecânico muda) | 264.22 – 289.55 |

**Valor único recomendado para autonomia:** **276.37 W** (com motor limitado a **1000 W** elétricos nominais).

### Sensibilidade do bin ≥30%

Com inclinação representativa **35%** no último bin: \\(\\bar P_{\\mathrm{batt}} \\approx 276.37\\) W; \\( \\bar v \\approx 31.38\\) km/h.

### Tabela por inclinação

`outputs/ebike_power_sao_carlos_table.csv`: inclui `v_kmh_alvo`, `v_kmh_actual`, potências, torque no motor e `motor_mech_saturated` (1 = motor no teto mecânico).

### Limitações

- \\(\\eta\\) constante (sem mapa de eficiência por torque/RPM).
- 100 W humanos constantes.
- Sem regeneração.
- Malha OSM/SRTM ≠ sua rota.
