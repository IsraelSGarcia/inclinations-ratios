# Inclinations & Ratios

Pipeline em Python para análise de distribuição de inclinações viárias por comprimento e estimativa de demanda de potência para e-bikes na malha urbana de **São Carlos (SP)** e na rota regional **São Carlos – Pouso Alegre (MG)**.

---

## Metodologia

1. **Extração da Malha Viária:** Download da rede viária via OpenStreetMap (`osmnx`) com configuração de tipo de rede (`drive`), simplificação e comprimento mínimo de segmento (`min_edge_length_m = 10.0`).
2. **Altimetria:** Consulta de elevação por vértice utilizando dados SRTM (`srtm.py` via `SrtmPyProvider`).
3. **Distribuição de Inclinações:** Cálculo de declividade por segmento viário, agrupamento em faixas percentuais (`max_slope_bin = 30`, com faixa `>= 30%`) ponderadas pelo comprimento.
4. **Estimativa de Potência (E-bike):** Modelagem física de potência requerida para diferentes inclinações e cenários de deslocamento em São Carlos (`scripts/ebike_power_sao_carlos.py`).

---

## Estrutura do Projeto

```text
inclinations-ratios/
├── run_pipeline.py                 # Executa a análise da malha urbana de São Carlos
├── run_route_sc_pa.py              # Executa a análise da rota São Carlos – Pouso Alegre
├── requirements.txt                # Dependências Python
├── src/
│   ├── elevation.py                # Provedor de dados de elevação (SRTM)
│   └── pipeline.py                 # Pipeline de malha viária, rotas e distribuição de inclinações
├── scripts/
│   └── ebike_power_sao_carlos.py   # Estimativa de potência requerida para e-bikes
└── outputs/
    ├── sao_carlos_slope_distribution_by_length.csv
    ├── sao_carlos_pouso_alegre_slope_distribution_by_length.csv
    ├── ebike_power_sao_carlos_table.csv
    ├── RELATORIO_SAO_CARLOS_INCLINACOES.md
    ├── RELATORIO_SAO_CARLOS_POUSO_ALEGRE_INCLINACOES.md
    └── RELATORIO_EBIKE_POTENCIA_SAO_CARLOS.md
```

---

## Instalação e Uso

### Requisitos

- Python 3.10+
- Dependências listadas em `requirements.txt` (`osmnx`, `pandas`, `numpy`, `srtm.py`, `pyproj`, `shapely`, `scikit-learn`)

```bash
pip install -r requirements.txt
```

### Execução

```bash
# Análise da malha urbana de São Carlos
python run_pipeline.py

# Análise da rota São Carlos – Pouso Alegre
python run_route_sc_pa.py

# Estimativa de potência para e-bikes
python scripts/ebike_power_sao_carlos.py
```

Os resultados em CSV e os relatórios em Markdown são gravados automaticamente em `outputs/`.
