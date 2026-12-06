# Inclinations & Ratios

Pipeline de análise de inclinações viárias e demanda de potência para e-bikes em São Carlos (SP) e na rota São Carlos – Pouso Alegre.

## Estrutura

- `src/elevation.py` & `src/pipeline.py` — Coleta de dados de elevação e cálculo de distribuições de inclinação por comprimento.
- `run_pipeline.py` — Executa a análise principal para São Carlos.
- `run_route_sc_pa.py` — Executa a análise de inclinações da rota São Carlos – Pouso Alegre.
- `scripts/ebike_power_sao_carlos.py` — Estimativa de potência requerida para e-bikes.
- `outputs/` — Tabelas CSV e relatórios em Markdown gerados pelo pipeline.

## Como executar

```bash
pip install -r requirements.txt
python run_pipeline.py
python run_route_sc_pa.py
```
