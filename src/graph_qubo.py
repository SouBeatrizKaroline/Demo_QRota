"""Modelos de grafo urbano sensorial e formulacao QUBO para roteamento calmo."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Tuple

import numpy as np


@dataclass(frozen=True)
class UrbanSegment:
    """Trecho urbano entre dois pontos com metricas sensoriais objetivas."""

    segment_id: str
    origin: str
    destination: str
    distance_m: int
    noise_db: float
    crowd_index: float
    glare_index: float
    has_calm_refuge: bool


@dataclass(frozen=True)
class SensoryWeights:
    """Preferencias operacionais de conforto sensorial do usuario (sem dados clinicos)."""

    noise_weight: float = 0.45
    crowd_weight: float = 0.35
    glare_weight: float = 0.20
    distance_weight: float = 0.15
    refuge_bonus: float = 0.25


@dataclass(frozen=True)
class CandidateRoute:
    """Rota completa composta por trechos urbanos entre origem e destino."""

    route_id: str
    name: str
    segments: List[UrbanSegment]


def compute_segment_sensory_cost(
    segment: UrbanSegment,
    weights: SensoryWeights,
    distance_scale_m: float = 1000.0,
) -> float:
    """Calcula custo sensorial normalizado de um trecho urbano na mesma escala 0..1."""
    noise_norm = max(0.0, min(1.0, (segment.noise_db - 40.0) / 50.0))
    dist_norm = segment.distance_m / max(distance_scale_m, 1.0)
    refuge_discount = weights.refuge_bonus if segment.has_calm_refuge else 0.0

    cost = (
        weights.noise_weight * noise_norm
        + weights.crowd_weight * segment.crowd_index
        + weights.glare_weight * segment.glare_index
        + weights.distance_weight * dist_norm
        - refuge_discount
    )
    return round(max(0.05, cost), 4)


def compute_route_metrics(
    route: CandidateRoute,
    weights: SensoryWeights,
    distance_scale_m: float = 1000.0,
) -> Dict[str, float]:
    """Agrega distancia total, ruido medio, aglomeracao media e custo sensorial."""
    total_distance = sum(s.distance_m for s in route.segments)
    avg_noise = sum(s.noise_db for s in route.segments) / max(len(route.segments), 1)
    avg_crowd = sum(s.crowd_index for s in route.segments) / max(len(route.segments), 1)
    sensory_cost = sum(
        compute_segment_sensory_cost(s, weights, distance_scale_m=distance_scale_m)
        for s in route.segments
    )
    refuges = sum(1 for s in route.segments if s.has_calm_refuge)
    return {
        "distance_m": float(total_distance),
        "avg_noise_db": round(avg_noise, 1),
        "avg_crowd_pct": round(avg_crowd * 100.0, 1),
        "sensory_cost": round(sensory_cost, 4),
        "calm_refuges": float(refuges),
    }


def build_route_selection_qubo(
    routes: List[CandidateRoute],
    weights: SensoryWeights,
    selection_penalty: float = 10.0,
) -> Tuple[np.ndarray, List[Dict[str, float]]]:
    """Constroi matriz QUBO para escolher exatamente uma rota de menor custo sensorial."""
    n = len(routes)
    q_matrix = np.zeros((n, n), dtype=float)
    metrics_list: List[Dict[str, float]] = []

    max_route_dist = max(
        (float(sum(s.distance_m for s in r.segments)) for r in routes),
        default=1000.0,
    )
    distance_scale = max(max_route_dist, 1000.0)

    for i, route in enumerate(routes):
        m = compute_route_metrics(route, weights, distance_scale_m=distance_scale)
        metrics_list.append(m)
        q_matrix[i, i] = m["sensory_cost"] - selection_penalty
        for j in range(i + 1, n):
            q_matrix[i, j] = 2.0 * selection_penalty

    return q_matrix, metrics_list


def get_urban_commute_routes() -> List[CandidateRoute]:
    """Retorna 4 rotas reais ilustrativas entre Estacao Central e Polo de Trabalho."""
    return [
        CandidateRoute(
            route_id="R1",
            name="Avenida Principal (Mais Curta)",
            segments=[
                UrbanSegment("S1", "Estacao", "Av. Central", 420, 82.0, 0.90, 0.85, False),
                UrbanSegment("S2", "Av. Central", "Polo Trabalho", 380, 79.0, 0.85, 0.80, False),
            ],
        ),
        CandidateRoute(
            route_id="R2",
            name="Corredor Comercial Coberto",
            segments=[
                UrbanSegment("S3", "Estacao", "Galeria Sul", 480, 71.0, 0.72, 0.65, False),
                UrbanSegment("S4", "Galeria Sul", "Polo Trabalho", 440, 66.0, 0.60, 0.55, True),
            ],
        ),
        CandidateRoute(
            route_id="R3",
            name="Rota Parque e Rua Arborizada (QRota Calma)",
            segments=[
                UrbanSegment("S5", "Estacao", "Parque Linear", 510, 48.0, 0.22, 0.18, True),
                UrbanSegment("S6", "Parque Linear", "Alameda Silenciosa", 490, 46.0, 0.18, 0.15, True),
            ],
        ),
        CandidateRoute(
            route_id="R4",
            name="Via Alternativa Mista",
            segments=[
                UrbanSegment("S7", "Estacao", "Praca Norte", 560, 56.0, 0.38, 0.35, True),
                UrbanSegment("S8", "Praca Norte", "Polo Trabalho", 520, 62.0, 0.50, 0.45, False),
            ],
        ),
    ]
