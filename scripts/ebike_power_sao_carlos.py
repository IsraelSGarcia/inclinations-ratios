"""
Potência média da bateria (modelo São Carlos): lê distribuição de inclinações,
aplica limite elétrico nominal do motor e resolve velocidade real (alvo 32 km/h
quando a oferta mecânica humana+motor permite).
"""

from __future__ import annotations

import csv
import math
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class PhysicalParams:
    m_kg: float = 105.0  # 70 + 30 + 5
    v_kmh_target: float = 32.0
    c_rr: float = 0.008
    cd_a_m2: float = 0.40
    rho_kg_m3: float = 1.15
    g: float = 9.81
    human_w: float = 100.0
    eta_motor: float = 0.80  # elétrico → mecânico na roda (referência)
    # Nominal elétrico "antes da eficiência": teto na BATERIA / entrada do motor
    motor_elec_nominal_max_w: float = 1000.0
    # Bin OSM ≥30%: inclinação representativa (%)
    bin_30_grade_pct: float = 30.0


def sin_theta_from_grade_pct(g: float) -> float:
    """Grade G% => tan(theta)=G/100 => sin(theta)=G/sqrt(G^2+10000)."""
    return g / math.sqrt(g * g + 10_000.0)


def p_roll_drag(v_ms: float, p: PhysicalParams) -> float:
    return p.c_rr * p.m_kg * p.g * v_ms + 0.5 * p.rho_kg_m3 * p.cd_a_m2 * v_ms**3


def p_up_dem(v_ms: float, sin_theta: float, p: PhysicalParams) -> float:
    return p_roll_drag(v_ms, p) + p.m_kg * p.g * v_ms * sin_theta


def p_down_dem(v_ms: float, sin_theta: float, p: PhysicalParams) -> float:
    p_grav_line = p.m_kg * p.g * v_ms * sin_theta
    return max(0.0, p_roll_drag(v_ms, p) - p_grav_line)


def motor_mech_max_w(p: PhysicalParams) -> float:
    return p.eta_motor * p.motor_elec_nominal_max_w


def equilibrium_uphill(
    v_target_ms: float,
    sin_theta: float,
    p: PhysicalParams,
) -> tuple[float, float, float, float]:
    """
    Retorna (v_ms, P_tot_mec, P_motor_mec, P_batt_elec).
    P_batt_elec = P_motor_mec / eta (teto elétrico aplicado implicitamente via mec_max).
    """
    mech_max = motor_mech_max_w(p)
    p_supply = p.human_w + mech_max
    need_t = p_up_dem(v_target_ms, sin_theta, p)

    if need_t <= p_supply:
        v_ms = v_target_ms
        p_tot = need_t
        p_motor = max(0.0, p_tot - p.human_w)
        p_motor = min(p_motor, mech_max)
        p_batt = p_motor / p.eta_motor
        return v_ms, p_tot, p_motor, p_batt

    # Saturação: velocidade cai até P_dem = humano + motor no teto mecânico
    lo = 1e-5
    hi = v_target_ms
    if p_up_dem(lo, sin_theta, p) > p_supply:
        # Inclinação extrema numérica: mantém lo
        v_ms = lo
        p_tot = p_up_dem(v_ms, sin_theta, p)
        p_motor = min(mech_max, max(0.0, p_tot - p.human_w))
        p_batt = p_motor / p.eta_motor
        return v_ms, p_tot, p_motor, p_batt

    for _ in range(80):
        mid = 0.5 * (lo + hi)
        if p_up_dem(mid, sin_theta, p) < p_supply:
            lo = mid
        else:
            hi = mid
    v_ms = 0.5 * (lo + hi)
    p_tot = p_up_dem(v_ms, sin_theta, p)
    p_motor = mech_max
    p_batt = p_motor / p.eta_motor
    return v_ms, p_tot, p_motor, p_batt


def equilibrium_downhill(
    v_target_ms: float,
    sin_theta: float,
    p: PhysicalParams,
) -> tuple[float, float, float, float]:
    """Descida com teto de velocidade = alvo; excesso gravitacional vai ao freio."""
    mech_max = motor_mech_max_w(p)
    p_supply = p.human_w + mech_max
    need_t = p_down_dem(v_target_ms, sin_theta, p)

    if need_t <= p_supply:
        v_ms = v_target_ms
        p_tot = need_t
        p_motor = max(0.0, p_tot - p.human_w)
        p_motor = min(p_motor, mech_max)
        p_batt = p_motor / p.eta_motor
        return v_ms, p_tot, p_motor, p_batt

    lo = 1e-5
    hi = v_target_ms
    if p_down_dem(lo, sin_theta, p) > p_supply:
        v_ms = lo
        p_tot = p_down_dem(v_ms, sin_theta, p)
        p_motor = min(mech_max, max(0.0, p_tot - p.human_w))
        p_batt = p_motor / p.eta_motor
        return v_ms, p_tot, p_motor, p_batt

    for _ in range(80):
        mid = 0.5 * (lo + hi)
        if p_down_dem(mid, sin_theta, p) < p_supply:
            lo = mid
        else:
            hi = mid
    v_ms = 0.5 * (lo + hi)
    p_tot = p_down_dem(v_ms, sin_theta, p)
    p_motor = mech_max
    p_batt = p_motor / p.eta_motor
    return v_ms, p_tot, p_motor, p_batt


def load_ratios(csv_path: Path) -> list[tuple[int, float]]:
    rows: list[tuple[int, float]] = []
    with csv_path.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            g = int(row["slope_bin_int"])
            r = float(row["ratio"])
            rows.append((g, r))
    return rows


def wheel_geometry_mm() -> tuple[float, float]:
    """ETRTO 622 mm + 2× largura nominal 2,10\" em mm."""
    etrto_mm = 622.0
    tire_in = 2.10
    tire_mm = tire_in * 25.4
    d_m = (etrto_mm + 2.0 * tire_mm) / 1000.0
    r_m = d_m / 2.0
    return d_m, r_m


def grade_for_bin(g_bin: int, p: PhysicalParams) -> float:
    if g_bin == 30:
        return p.bin_30_grade_pct
    return float(g_bin)


def aggregate_for_params(
    p: PhysicalParams,
    weights: list[tuple[int, float]],
) -> dict[str, float]:
    v_target_ms = p.v_kmh_target / 3.6
    d_m, r_m = wheel_geometry_mm()

    e_sin = 0.0
    e_up_tot = 0.0
    e_down_tot = 0.0
    e_up_batt = 0.0
    e_down_batt = 0.0
    e_up_motor = 0.0
    e_down_motor = 0.0
    e_v_up = 0.0
    e_v_down = 0.0
    e_torque_up = 0.0
    e_torque_down = 0.0

    for g_bin, w in weights:
        g = grade_for_bin(g_bin, p)
        st = sin_theta_from_grade_pct(g)
        e_sin += w * st

        v_u, p_tot_u, p_mot_u, p_b_u = equilibrium_uphill(v_target_ms, st, p)
        v_d, p_tot_d, p_mot_d, p_b_d = equilibrium_downhill(v_target_ms, st, p)

        e_up_tot += w * p_tot_u
        e_down_tot += w * p_tot_d
        e_up_batt += w * p_b_u
        e_down_batt += w * p_b_d
        e_up_motor += w * p_mot_u
        e_down_motor += w * p_mot_d
        e_v_up += w * v_u
        e_v_down += w * v_d

        omega_u = v_u / r_m if v_u > 1e-9 else 0.0
        omega_d = v_d / r_m if v_d > 1e-9 else 0.0
        t_u = p_mot_u / omega_u if omega_u > 1e-12 else 0.0
        t_d = p_mot_d / omega_d if omega_d > 1e-12 else 0.0
        e_torque_up += w * t_u
        e_torque_down += w * t_d

    p_tot_mec_avg = 0.5 * e_up_tot + 0.5 * e_down_tot
    p_motor_mec_avg = 0.5 * e_up_motor + 0.5 * e_down_motor
    p_batt_avg = 0.5 * e_up_batt + 0.5 * e_down_batt
    v_ms_avg = 0.5 * e_v_up + 0.5 * e_v_down
    torque_nm_avg = 0.5 * e_torque_up + 0.5 * e_torque_down

    omega_avg = v_ms_avg / r_m if v_ms_avg > 1e-9 else 0.0
    rpm_avg = omega_avg * 60.0 / (2.0 * math.pi)

    return {
        "e_sin": e_sin,
        "e_up_tot": e_up_tot,
        "e_down_tot": e_down_tot,
        "p_tot_mec_avg": p_tot_mec_avg,
        "p_motor_mec_avg": p_motor_mec_avg,
        "p_batt_avg": p_batt_avg,
        "v_kmh_avg": v_ms_avg * 3.6,
        "torque_nm_avg": torque_nm_avg,
        "rpm_avg": rpm_avg,
        "omega_avg": omega_avg,
        "r_m": r_m,
        "d_m": d_m,
        "v_target_ms": v_target_ms,
    }


def main() -> None:
    repo = Path(__file__).resolve().parents[1]
    slope_csv = repo / "outputs" / "sao_carlos_slope_distribution_by_length.csv"
    out_table = repo / "outputs" / "ebike_power_sao_carlos_table.csv"
    out_report = repo / "outputs" / "RELATORIO_EBIKE_POTENCIA_SAO_CARLOS.md"

    p = PhysicalParams()
    weights = load_ratios(slope_csv)
    ratio_sum = sum(r for _, r in weights)
    if abs(ratio_sum - 1.0) > 1e-9:
        raise SystemExit(f"Soma das ratios deve ser 1.0, obtido {ratio_sum}")

    agg = aggregate_for_params(p, weights)
    v_target_ms = agg["v_target_ms"]
    r_m = agg["r_m"]
    d_m = agg["d_m"]

    p_roll_t = p.c_rr * p.m_kg * p.g * v_target_ms
    p_drag_t = 0.5 * p.rho_kg_m3 * p.cd_a_m2 * v_target_ms**3
    p_base_at_target = p_roll_t + p_drag_t

    # η afeta simultaneamente conversão e teto mecânico (1000 W elétricos × η)
    eta_min, eta_max = 0.75, 0.85
    agg_eta_lo = aggregate_for_params(
        PhysicalParams(eta_motor=eta_min), weights
    )
    agg_eta_hi = aggregate_for_params(
        PhysicalParams(eta_motor=eta_max), weights
    )
    lo_b, hi_b = agg_eta_lo["p_batt_avg"], agg_eta_hi["p_batt_avg"]
    p_batt_band = (min(lo_b, hi_b), max(lo_b, hi_b))

    mech_max = motor_mech_max_w(p)

    # Sensibilidade bin 30 → 35%
    p_g35 = PhysicalParams(bin_30_grade_pct=35.0)
    agg_g35 = aggregate_for_params(p_g35, weights)

    # Tabela por bin
    fieldnames = [
        "slope_bin_int",
        "grade_repr_pct",
        "cena",
        "v_kmh_alvo",
        "v_kmh_actual",
        "P_total_mec_W",
        "P_motor_mech_W",
        "P_batt_W",
        "torque_motor_Nm",
        "motor_mech_saturated",
    ]
    table_rows: list[dict[str, float | int | str]] = []
    v_t_ms = p.v_kmh_target / 3.6

    for g_bin, _w in weights:
        g = grade_for_bin(g_bin, p)
        st = sin_theta_from_grade_pct(g)

        v_u, p_tot_u, p_mot_u, p_b_u = equilibrium_uphill(v_t_ms, st, p)
        v_d, p_tot_d, p_mot_d, p_b_d = equilibrium_downhill(v_t_ms, st, p)

        omega_u = v_u / r_m if v_u > 1e-9 else 0.0
        omega_d = v_d / r_m if v_d > 1e-9 else 0.0
        tq_u = p_mot_u / omega_u if omega_u > 1e-12 else 0.0
        tq_d = p_mot_d / omega_d if omega_d > 1e-12 else 0.0

        sat_u = p_mot_u >= mech_max - 1e-6
        sat_d = p_mot_d >= mech_max - 1e-6

        for scene_name, vv, pt, pm, pb, tq, sat in (
            ("subida", v_u, p_tot_u, p_mot_u, p_b_u, tq_u, sat_u),
            ("descida", v_d, p_tot_d, p_mot_d, p_b_d, tq_d, sat_d),
        ):
            table_rows.append(
                {
                    "slope_bin_int": g_bin,
                    "grade_repr_pct": round(g, 4),
                    "cena": scene_name,
                    "v_kmh_alvo": p.v_kmh_target,
                    "v_kmh_actual": round(vv * 3.6, 4),
                    "P_total_mec_W": round(pt, 4),
                    "P_motor_mech_W": round(pm, 4),
                    "P_batt_W": round(pb, 4),
                    "torque_motor_Nm": round(tq, 4),
                    "motor_mech_saturated": int(sat),
                }
            )

    with out_table.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for row in table_rows:
            writer.writerow(row)

    p_batt_avg = agg["p_batt_avg"]

    report = fr"""## Potência média da bateria — modelo São Carlos (SP)

Relatório gerado por `scripts/ebike_power_sao_carlos.py` (reprodutível).

### Parâmetros fixos (rastreabilidade)

| Símbolo | Valor | Unidade / nota |
|---|---:|---|
| Massa total \(m\) | {p.m_kg} | kg (70 + 30 + 5) |
| Velocidade **alvo** \(v\) | {p.v_kmh_target} | km/h (atingida quando motor+bixo permitem) |
| \(C_{{rr}}\) | {p.c_rr} | — |
| \(C_d A\) | {p.cd_a_m2} | m² |
| \\(\\rho\\) (ar) | {p.rho_kg_m3} | kg/m³ (altitude moderada) |
| \(g\) | {p.g} | m/s² |
| Auxílio humano | {p.human_w} | W |
| \\(\\eta\\) (elétrico \\(\\to\\) mecânico na roda) | {p.eta_motor} | — |
| Potência elétrica nominal máx. motor | {p.motor_elec_nominal_max_w} | W (teto na bateria / entrada) |
| \(\\Rightarrow P_{{\\mathrm{{motor,mec,max}}}} = \\eta \\cdot P_{{\\mathrm{{elec,max}}}}\\) | {mech_max:.1f} | W |
| Bin inclinação ≥30% (OSM) | inclinação representativa | {p.bin_30_grade_pct}% (ver sensibilidade) |

Fonte de pesos: `outputs/sao_carlos_slope_distribution_by_length.csv`.

### Modelo de limite

- Subida: se \(P_{{\\mathrm{{dem}}}}(v_{{\\mathrm{{alvo}}}}) \\leq P_{{\\mathrm{{human}}}} + P_{{\\mathrm{{motor,mec,max}}}}\\), mantém-se \(v = v_{{\\mathrm{{alvo}}}}\\).
- Caso contrário, resolve-se \(v < v_{{\\mathrm{{alvo}}}}\\) com \(P_{{\\mathrm{{dem}}}}(v) = P_{{\\mathrm{{human}}}} + P_{{\\mathrm{{motor,mec,max}}}}\\) (motor saturado).
- Descida: mantém-se o teto \(v_{{\\mathrm{{alvo}}}}\\) com freio dissipando o excesso quando \(P_{{\\mathrm{{dem}}}}=0\\).

### Geometria da roda (29×2,10)

| Grandeza | Valor |
|---|---:||
| Diâmetro externo estimado | {d_m:.4f} m |
| Raio | {r_m:.4f} m |
| Velocidade média ponderada (modelo) | {agg["v_kmh_avg"]:.2f} km/h |
| RPM médio (ponderado, \\(\\approx v/r\\)) | {agg["rpm_avg"]:.2f} rpm |

Torque médio ponderado (motor, cubo direto \\(\\approx\\) roda): **{agg["torque_nm_avg"]:.2f} N·m**.

### Referência: \(P_{{\\mathrm{{base}}}}\\) só a **velocidade alvo** (arrasto+rolamento)

| Grandeza | Valor |
|---|---:||
| \\(\\sum_G w_G\\) | {ratio_sum:.12f} |
| \\(\\sum_G w_G \\sin\\theta(G)\\) | {agg["e_sin"]:.12f} |
| \\(P_{{\\mathrm{{base}}}}\\) a \(v=v_{{\\mathrm{{alvo}}}}\\) | {p_base_at_target:.6f} W |

### Médias ponderadas (50% subida / 50% descida, distribuição CSV)

| Grandeza | Valor |
|---|---:||
| \\(\\sum_G w_G P_{{\\mathrm{{up,tot}}}}\\) (equilíbrio) | {agg["e_up_tot"]:.6f} W |
| \\(\\sum_G w_G P_{{\\mathrm{{down,tot}}}}\\) (equilíbrio) | {agg["e_down_tot"]:.6f} W |
| \\(\\bar P_{{\\mathrm{{tot,mec}}}}\\) | {agg["p_tot_mec_avg"]:.6f} W |
| \\(\\bar P_{{\\mathrm{{motor,mec}}}}\\) | {agg["p_motor_mec_avg"]:.6f} W |

### Resultado: potência elétrica média da bateria

| Métrica | Valor (W) |
|---|---:||
| \\(\\bar P_{{\\mathrm{{batt}}}}\\) (média ponderada; \\(\\eta={p.eta_motor}\\)) | **{p_batt_avg:.4f}** |
| Sensibilidade: mesma simulação com \\(\\eta={eta_min}\\) e \\(\\eta={eta_max}\\) (teto mecânico muda) | {p_batt_band[0]:.2f} – {p_batt_band[1]:.2f} |

**Valor único recomendado para autonomia:** **{p_batt_avg:.2f} W** (com motor limitado a **{p.motor_elec_nominal_max_w:.0f} W** elétricos nominais).

### Sensibilidade do bin ≥30%

Com inclinação representativa **35%** no último bin: \\(\\bar P_{{\\mathrm{{batt}}}} \\approx {agg_g35["p_batt_avg"]:.2f}\\) W; \\( \\bar v \\approx {agg_g35["v_kmh_avg"]:.2f}\\) km/h.

### Tabela por inclinação

`outputs/ebike_power_sao_carlos_table.csv`: inclui `v_kmh_alvo`, `v_kmh_actual`, potências, torque no motor e `motor_mech_saturated` (1 = motor no teto mecânico).

### Limitações

- \\(\\eta\\) constante (sem mapa de eficiência por torque/RPM).
- 100 W humanos constantes.
- Sem regeneração.
- Malha OSM/SRTM ≠ sua rota.
"""

    out_report.write_text(report, encoding="utf-8")

    print(f"Wrote {out_table}")
    print(f"Wrote {out_report}")
    print(f"P_batt_avg: {p_batt_avg:.6f} W")
    print(f"v_kmh_avg: {agg['v_kmh_avg']:.4f} km/h")


if __name__ == "__main__":
    main()
