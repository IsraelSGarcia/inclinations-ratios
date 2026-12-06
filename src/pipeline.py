from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

import numpy as np
import osmnx as ox
import pandas as pd

from .elevation import ElevationProvider, SrtmPyProvider


class _SlopeBinConfig(Protocol):
    min_edge_length_m: float
    max_slope_bin: int | None


@dataclass(frozen=True)
class PipelineConfig:
    place_query: str = "São Carlos, São Paulo, Brazil"
    network_type: str = "drive"
    simplify: bool = False
    min_edge_length_m: float = 10.0
    max_slope_bin: int | None = 30  # anything above becomes this bin as ">= max"


@dataclass(frozen=True)
class RoutePipelineConfig:
    origin_query: str = "São Carlos, São Paulo, Brazil"
    destination_query: str = "Pouso Alegre, Minas Gerais, Brazil"
    bbox_margin_deg: float = 0.04
    network_type: str = "drive"
    simplify: bool = False
    min_edge_length_m: float = 10.0
    max_slope_bin: int | None = 30


def _safe_round_half_away_from_zero(x: float) -> int:
    # Round-half-up for non-negative values (we only pass abs values).
    return int(np.floor(x + 0.5))


def _bin_slope_percent(slope_abs_percent: float, *, max_bin: int | None) -> int:
    b = _safe_round_half_away_from_zero(slope_abs_percent)
    if max_bin is not None and b > max_bin:
        return max_bin
    return b


def _aggregate_slope_bins(edges: pd.DataFrame, cfg: _SlopeBinConfig) -> tuple[pd.DataFrame, float, int]:
    """edges must include length_m, elev_u_m, elev_v_m."""
    edges = edges.copy()
    edges["length_m"] = pd.to_numeric(edges["length_m"], errors="coerce")
    edges = edges[edges["length_m"].notna()]
    edges = edges[edges["length_m"] >= cfg.min_edge_length_m]

    edges["delta_h_m"] = edges["elev_v_m"] - edges["elev_u_m"]
    edges["slope_percent"] = 100.0 * (edges["delta_h_m"] / edges["length_m"])
    edges["slope_abs_percent"] = edges["slope_percent"].abs()

    edges = edges[edges["slope_abs_percent"].notna()]

    n_used = len(edges)

    edges["slope_bin_int"] = edges["slope_abs_percent"].map(
        lambda x: _bin_slope_percent(float(x), max_bin=cfg.max_slope_bin)
    )

    grouped = edges.groupby("slope_bin_int", as_index=False)["length_m"].sum()
    total_len = float(grouped["length_m"].sum())
    grouped["ratio"] = grouped["length_m"] / total_len if total_len > 0 else np.nan
    grouped = grouped.sort_values("slope_bin_int", ascending=True).reset_index(drop=True)
    return grouped, total_len, n_used


def build_road_graph(cfg: PipelineConfig):
    # Using place query keeps the pipeline simple and reproducible.
    # For stricter municipality boundaries, we can swap in an explicit polygon later.
    G = ox.graph_from_place(cfg.place_query, network_type=cfg.network_type, simplify=cfg.simplify)
    G = ox.distance.add_edge_lengths(G)
    return G


def compute_slopes_distribution(
    cfg: PipelineConfig,
    elevation: ElevationProvider,
) -> tuple[pd.DataFrame, dict[str, str]]:
    G = build_road_graph(cfg)
    nodes, edges = ox.graph_to_gdfs(G, nodes=True, edges=True, node_geometry=False, fill_edge_geometry=False)

    # Nodes: columns x (lon), y (lat)
    node_ids = nodes.index.to_list()
    lats = nodes["y"].to_numpy(dtype=float)
    lons = nodes["x"].to_numpy(dtype=float)

    elev_results = elevation.get_many(lats, lons)
    node_elev_m = pd.Series(
        data=[r.elevation_m for r in elev_results],
        index=node_ids,
        dtype="float64",
        name="elevation_m",
    )

    edges = edges.reset_index()  # keep u,v,key as columns
    edges = edges.merge(node_elev_m.rename("elev_u_m"), left_on="u", right_index=True, how="left")
    edges = edges.merge(node_elev_m.rename("elev_v_m"), left_on="v", right_index=True, how="left")

    edges["length_m"] = pd.to_numeric(edges["length"], errors="coerce")

    grouped, total_len, n_used = _aggregate_slope_bins(edges, cfg)

    meta = {
        "place_query": cfg.place_query,
        "network_type": cfg.network_type,
        "simplify": str(cfg.simplify),
        "min_edge_length_m": str(cfg.min_edge_length_m),
        "max_slope_bin": str(cfg.max_slope_bin) if cfg.max_slope_bin is not None else "None",
        "elevation_source": getattr(elevation.get_elevation_m(0.0, 0.0), "source", "unknown"),
        "edges_used": str(n_used),
        "total_length_m": f"{total_len:.2f}",
    }

    return grouped, meta


def compute_route_slopes_distribution(
    cfg: RoutePipelineConfig,
    elevation: ElevationProvider,
) -> tuple[pd.DataFrame, dict[str, str]]:
    lat_o, lon_o = ox.geocode(cfg.origin_query)
    lat_d, lon_d = ox.geocode(cfg.destination_query)

    margin = cfg.bbox_margin_deg
    left = min(float(lon_o), float(lon_d)) - margin
    right = max(float(lon_o), float(lon_d)) + margin
    bottom = min(float(lat_o), float(lat_d)) - margin
    top = max(float(lat_o), float(lat_d)) + margin
    bbox = (left, bottom, right, top)

    G = ox.graph_from_bbox(bbox, network_type=cfg.network_type, simplify=cfg.simplify)
    G = ox.distance.add_edge_lengths(G)

    orig = ox.distance.nearest_nodes(G, X=float(lon_o), Y=float(lat_o))
    dest = ox.distance.nearest_nodes(G, X=float(lon_d), Y=float(lat_d))

    route = ox.shortest_path(G, orig, dest, weight="length")
    if route is None:
        raise RuntimeError(f"No path between nodes {orig} and {dest} in bbox graph.")

    route_edges = ox.routing.route_to_gdf(G, route, weight="length").reset_index()

    route_edges["length_m"] = pd.to_numeric(route_edges["length"], errors="coerce")

    node_ids = pd.unique(pd.concat([route_edges["u"], route_edges["v"]], ignore_index=True)).tolist()
    lats = np.array([float(G.nodes[n]["y"]) for n in node_ids], dtype=float)
    lons = np.array([float(G.nodes[n]["x"]) for n in node_ids], dtype=float)

    elev_results = elevation.get_many(lats, lons)
    node_elev_m = pd.Series(
        data=[r.elevation_m for r in elev_results],
        index=node_ids,
        dtype="float64",
        name="elevation_m",
    )

    route_edges = route_edges.merge(node_elev_m.rename("elev_u_m"), left_on="u", right_index=True, how="left")
    route_edges = route_edges.merge(node_elev_m.rename("elev_v_m"), left_on="v", right_index=True, how="left")

    grouped, total_len, n_used = _aggregate_slope_bins(route_edges, cfg)

    meta = {
        "origin_query": cfg.origin_query,
        "destination_query": cfg.destination_query,
        "bbox": f"({left:.6f}, {bottom:.6f}, {right:.6f}, {top:.6f})",
        "bbox_margin_deg": str(cfg.bbox_margin_deg),
        "network_type": cfg.network_type,
        "simplify": str(cfg.simplify),
        "min_edge_length_m": str(cfg.min_edge_length_m),
        "max_slope_bin": str(cfg.max_slope_bin) if cfg.max_slope_bin is not None else "None",
        "elevation_source": getattr(elevation.get_elevation_m(0.0, 0.0), "source", "unknown"),
        "edges_used": str(n_used),
        "total_length_m": f"{total_len:.2f}",
        "route_nodes": str(len(route)),
        "route_orig_node": str(orig),
        "route_dest_node": str(dest),
    }
    return grouped, meta


def write_outputs(dist: pd.DataFrame, meta: dict[str, str], out_dir: Path) -> tuple[Path, Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    csv_path = out_dir / "sao_carlos_slope_distribution_by_length.csv"
    dist.to_csv(csv_path, index=False)

    report_path = out_dir / "RELATORIO_SAO_CARLOS_INCLINACOES.md"
    lines: list[str] = []
    lines.append("## Distribuição de inclinações de ruas — São Carlos (SP)\n")
    lines.append("### Objetivo\n")
    lines.append("Documentar a razão com que cada inclinação percentual (em valor absoluto, arredondada para inteiro) aparece na malha viária de São Carlos (SP).\n")
    lines.append("### Metodologia (resumo)\n")
    lines.append(f"- Recorte: consulta por lugar via OSM (`{meta['place_query']}`).\n")
    lines.append(f"- Rede viária: `network_type={meta['network_type']}`, `simplify={meta['simplify']}`.\n")
    lines.append("- Elevação: default SRTM via `srtm.py` (tiles sob demanda e cache).\n")
    lines.append("- Inclinação por segmento: \\(s = 100 * (\\Delta h / d)\\), com \\(|s|\\) e bin inteiro por arredondamento.\n")
    lines.append("- Peso da razão: comprimento horizontal do segmento (m).\n")
    lines.append(f"- Filtro: segmentos com comprimento < {meta['min_edge_length_m']} m são descartados.\n")
    if meta["max_slope_bin"] != "None":
        lines.append(f"- Bins: valores acima de {meta['max_slope_bin']}% são agrupados em **{meta['max_slope_bin']}% (≥)**.\n")
    lines.append("\n### Resultados\n")
    lines.append(f"- Segmentos usados: {meta['edges_used']}\n")
    lines.append(f"- Comprimento total analisado: {meta['total_length_m']} m\n\n")
    lines.append("Tabela (bin de inclinação inteira → comprimento total → razão):\n\n")
    lines.append("| inclinacao_int_% | comprimento_m | razao |\n")
    lines.append("|---:|---:|---:|\n")
    for _, row in dist.iterrows():
        b = int(row["slope_bin_int"])
        length_m = float(row["length_m"])
        ratio = float(row["ratio"])
        lines.append(f"| {b} | {length_m:.2f} | {ratio:.6f} |\n")
    lines.append("\n### Observações e limitações\n")
    lines.append("- A elevação SRTM tem resolução limitada; ruído pode afetar segmentos curtos (por isso o filtro mínimo de comprimento).\n")
    lines.append("- O recorte por “lugar” no OSM pode divergir ligeiramente do limite administrativo oficial; isso é ajustável trocando o recorte por polígono.\n")

    report_path.write_text("".join(lines), encoding="utf-8")
    return csv_path, report_path


def write_route_outputs(dist: pd.DataFrame, meta: dict[str, str], out_dir: Path) -> tuple[Path, Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    csv_path = out_dir / "sao_carlos_pouso_alegre_slope_distribution_by_length.csv"
    dist.to_csv(csv_path, index=False)

    report_path = out_dir / "RELATORIO_SAO_CARLOS_POUSO_ALEGRE_INCLINACOES.md"
    lines: list[str] = []
    lines.append("## Distribuição de inclinações — trajeto São Carlos (SP) → Pouso Alegre (MG)\n")
    lines.append("### Objetivo\n")
    lines.append(
        "Documentar a razão com que cada inclinação percentual (em valor absoluto, arredondada para inteiro) "
        "aparece nos segmentos da **rota rodoviária de menor comprimento** na rede OSM (`drive`) entre dois pontos "
        "geocodificados (origem e destino).\n"
    )
    lines.append("### Metodologia (resumo)\n")
    lines.append(f"- Origem (geocode OSM): `{meta['origin_query']}`.\n")
    lines.append(f"- Destino (geocode OSM): `{meta['destination_query']}`.\n")
    lines.append(f"- Grafo na caixa limitadora `(left,bottom,right,top)`: `{meta['bbox']}` (margem `bbox_margin_deg={meta['bbox_margin_deg']}`).\n")
    lines.append(f"- Rota: menor caminho com peso `length` entre nós mais próximos dos dois pontos (`route_nodes={meta['route_nodes']}`).\n")
    lines.append(f"- Rede viária: `network_type={meta['network_type']}`, `simplify={meta['simplify']}`.\n")
    lines.append("- Elevação: SRTM via `srtm.py` (apenas nós incidentes aos segmentos da rota).\n")
    lines.append("- Inclinação por segmento: \\(s = 100 * (\\Delta h / d)\\), com \\(|s|\\) e bin inteiro por arredondamento.\n")
    lines.append("- Peso da razão: comprimento horizontal do segmento (m).\n")
    lines.append(f"- Filtro: segmentos com comprimento < {meta['min_edge_length_m']} m são descartados.\n")
    if meta["max_slope_bin"] != "None":
        lines.append(f"- Bins: valores acima de {meta['max_slope_bin']}% são agrupados em **{meta['max_slope_bin']}% (≥)**.\n")
    lines.append("\n### Resultados\n")
    lines.append(f"- Nós origem/destino na rede: `{meta['route_orig_node']}` → `{meta['route_dest_node']}`.\n")
    lines.append(f"- Segmentos da rota (após filtro de comprimento): {meta['edges_used']}\n")
    lines.append(f"- Comprimento total analisado (soma dos segmentos ponderadores): {meta['total_length_m']} m\n\n")
    lines.append("Tabela (bin de inclinação inteira → comprimento total → razão):\n\n")
    lines.append("| inclinacao_int_% | comprimento_m | razao |\n")
    lines.append("|---:|---:|---:|\n")
    for _, row in dist.iterrows():
        b = int(row["slope_bin_int"])
        length_m = float(row["length_m"])
        ratio = float(row["ratio"])
        lines.append(f"| {b} | {length_m:.2f} | {ratio:.6f} |\n")
    lines.append("\n### Observações e limitações\n")
    lines.append("- A elevação SRTM tem resolução limitada; ruído pode afetar segmentos curtos (por isso o filtro mínimo de comprimento).\n")
    lines.append(
        "- Este relatório descreve **uma** rota de menor distância na rede OSM disponível na caixa limitadora; "
        "não inclui todas as vias possíveis entre as cidades nem impõe itinerário oficial de rodovia.\n"
    )

    report_path.write_text("".join(lines), encoding="utf-8")
    return csv_path, report_path


def run(cfg: PipelineConfig, out_dir: Path) -> tuple[Path, Path]:
    elevation = SrtmPyProvider()
    dist, meta = compute_slopes_distribution(cfg, elevation=elevation)
    return write_outputs(dist, meta, out_dir)


def run_route(cfg: RoutePipelineConfig, out_dir: Path) -> tuple[Path, Path]:
    elevation = SrtmPyProvider()
    dist, meta = compute_route_slopes_distribution(cfg, elevation=elevation)
    return write_route_outputs(dist, meta, out_dir)
