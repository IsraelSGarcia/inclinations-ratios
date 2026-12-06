# Inclinations & Ratios

Pipeline científico e reprodutível em Python para quantificação da **distribuição de inclinações viárias por comprimento** na malha urbana de **São Carlos (SP)** e na rota rodoviária **São Carlos (SP) → Pouso Alegre (MG)**, acompanhado de um simulador físico para estimativa de **potência elétrica média e autonomia de e-bikes**.

---

## 1. Formulação Matemática e Pipeline Geoespacial

### 1.1 Cálculo de Declividade e Agrupamento (`src/pipeline.py`)
Para cada segmento direcionado $(u, v)$ da malha viária obtida via OpenStreetMap (`osmnx`, `network_type="drive"`, `simplify=False`), com comprimento horizontal $d \ge 10.0\text{ m}$ (filtro `min_edge_length_m` para mitigar ruído de discretização do SRTM):

1. Consultam-se as elevações dos nós $h_u, h_v$ usando o provedor SRTM (`SrtmPyProvider` em `src/elevation.py`).
2. Calcula-se a declividade percentual absoluta do segmento:
   $$s = 100 \cdot \frac{h_v - h_u}{d}, \qquad |s| = \left| 100 \cdot \frac{\Delta h}{d} \right|$$
3. Cada segmento é atribuído a uma faixa inteira $G \in \{0, 1, \dots, 30\}$ por arredondamento half-away-from-zero ($\lfloor |s| + 0.5 \rfloor$), agregando valores acima de $30\%$ no bin terminal $\ge 30\%$.
4. A razão $w_G$ de cada faixa é ponderada pelo comprimento horizontal acumulado:
   $$w_G = \frac{\sum_{e \in \text{bin } G} d_e}{\sum_{\text{todos } e} d_e}$$

### 1.2 Recortes Analisados
- **Malha Urbana — São Carlos (`run_pipeline.py`):** Consulta `São Carlos, São Paulo, Brazil` (`62.231` segmentos válidos, comprimento total analisado de `3.899.967,78 m`).
  - Principais resultados (`outputs/RELATORIO_SAO_CARLOS_INCLINACOES.md`): `26,38%` da malha em `0%`, `13,60%` em `1%`, `12,73%` em `2%`, `9,90%` em `3%`, `8,83%` em `4%` e `0,99%` em `≥ 30%`.
- **Rota Regional — São Carlos → Pouso Alegre (`run_route_sc_pa.py`):** Extração via bounding box com margem `bbox_margin_deg = 0.04` e menor caminho ponderado por `length` (`4.461` segmentos válidos após filtro, comprimento total de `246.310,78 m`).

---

## 2. Modelo Físico de Potência para E-Bike (`scripts/ebike_power_sao_carlos.py`)

Utiliza a distribuição empírica $w_G$ de São Carlos (`outputs/sao_carlos_slope_distribution_by_length.csv`) em um ciclo simétrico (**50% subida / 50% descida**) com os seguintes parâmetros físicos (`PhysicalParams`):

| Parâmetro | Símbolo | Valor Padrão |
|---|---|---:|
| Massa total (ciclista + bike + carga) | $m$ | `105.0 kg` (`70 + 30 + 5`) |
| Velocidade alvo | $v_{\text{alvo}}$ | `32.0 km/h` |
| Coeficiente de resistência ao rolamento | $C_{rr}$ | `0.008` |
| Área de arrasto aerodinâmico | $C_d A$ | `0.40 m²` |
| Densidade do ar | $\rho$ | `1.15 kg/m³` |
| Aceleração da gravidade | $g$ | `9.81 m/s²` |
| Potência humana constante | $P_{\text{human}}$ | `100.0 W` |
| Eficiência elétrica → mecânica | $\eta$ | `0.80` |
| Teto elétrico nominal do motor (bateria) | $P_{\text{elec,max}}$ | `1000.0 W` ($P_{\text{mec,max}} = 800.0\text{ W}$) |

### Equilíbrio em Subida e Descida
Para cada inclinação $G\%$, com $\sin\theta(G) = \frac{G}{\sqrt{G^2 + 10000}}$:

$$P_{\text{rol+arrasto}}(v) = C_{rr} m g v + \frac{1}{2} \rho C_d A v^3$$

$$P_{\text{subida}}(v) = P_{\text{rol+arrasto}}(v) + m g v \sin\theta$$

$$P_{\text{descida}}(v) = \max\left(0,\; P_{\text{rol+arrasto}}(v) - m g v \sin\theta\right)$$

Quando $P_{\text{dem}}(v_{\text{alvo}}) > P_{\text{human}} + P_{\text{mec,max}}$, o motor satura no limite mecânico e o script resolve numericamente por bissecção (80 iterações) a velocidade real de equilíbrio $v < v_{\text{alvo}}$. Em descidas, assume-se teto de $32.0\text{ km/h}$ sem regeneração.

### Principais Resultados Obtidos (`outputs/RELATORIO_EBIKE_POTENCIA_SAO_CARLOS.md`)
- **Potência elétrica média ponderada da bateria ($\bar P_{\text{batt}}$):** **`276.37 W`** (faixa de sensibilidade `264.22 – 289.55 W` para $\eta \in [0.75, 0.85]$).
- **Velocidade média ponderada resultante:** **`31.38 km/h`** (`228.48 rpm` e torque médio de `10.29 N·m` em roda `29×2,10`).

---

## 3. Estrutura do Projeto

```text
inclinations-ratios/
├── run_pipeline.py                                    # Ponto de entrada: distribuição urbana de São Carlos
├── run_route_sc_pa.py                                 # Ponto de entrada: rota São Carlos → Pouso Alegre
├── requirements.txt                                   # Dependências Python
├── src/
│   ├── elevation.py                                   # Interface ElevationProvider e SrtmPyProvider (SRTM)
│   └── pipeline.py                                    # Extração OSM, cálculo de declividades e agregação
├── scripts/
│   └── ebike_power_sao_carlos.py                      # Simulação física de potência, torque e velocidade
└── outputs/
    ├── sao_carlos_slope_distribution_by_length.csv
    ├── sao_carlos_pouso_alegre_slope_distribution_by_length.csv
    ├── ebike_power_sao_carlos_table.csv
    ├── RELATORIO_SAO_CARLOS_INCLINACOES.md
    ├── RELATORIO_SAO_CARLOS_POUSO_ALEGRE_INCLINACOES.md
    └── RELATORIO_EBIKE_POTENCIA_SAO_CARLOS.md
```

---

## 4. Instalação e Execução

```bash
pip install -r requirements.txt

# 1. Gerar distribuição de inclinações de São Carlos
python run_pipeline.py

# 2. Gerar distribuição de inclinações da rota São Carlos → Pouso Alegre
python run_route_sc_pa.py

# 3. Calcular potência elétrica média e tabela detalhada por inclinação
python scripts/ebike_power_sao_carlos.py
```

> **Nota sobre Cache:** O `osmnx` e o `srtm.py` armazenam cache de requisições/tiles localmente em `cache/` (ignorado pelo Git). A primeira execução requer acesso à internet para download da malha OSM e dos blocos SRTM.
