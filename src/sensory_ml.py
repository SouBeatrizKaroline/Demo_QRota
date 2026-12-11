"""Motor de Machine Learning e IA Adaptativa do QRota (100% NumPy/SciPy, sem API paga).

Componentes reais de ML:
1. Regressão Ridge (L2) com adaptação online: prevê conforto sensorial e probabilidade de
   sobrecarga (calibração logística) usando variáveis da rota + relatos ao vivo + locais
   marcados pelo usuário.
2. K-Means espacial em NumPy: agrupa refúgios, alertas e relatos em "Bolsões de Calma" e
   "Zonas de Atenção" ao longo do corredor.
3. Adaptação de pesos sensoriais: aprende com os motivos dos espaços marcados pelo usuário
   para sugerir ajustes gentis de prioridade.
4. Coach de IA contextual: gera explicação clara e de baixa carga cognitiva.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np

from .open_apis_br import HolidayContext

# Base de treinamento inicial (vetores sensoriais urbanos calibrados por literatura acústica/urbana)
# Features: [noise_norm, crowd_norm, glare_norm, major_road_norm, refuge_ratio, hotspot_density, holiday_peak]
_PRIOR_X = np.array(
    [
        [0.12, 0.14, 0.18, 0.05, 0.90, 0.08, 0.0],  # Parque arborizado, silencioso -> conforto ~93
        [0.18, 0.20, 0.22, 0.12, 0.80, 0.14, 0.0],  # Rua residencial calma -> conforto ~86
        [0.25, 0.28, 0.30, 0.20, 0.65, 0.22, -0.1],  # Feriado tranquilo -> conforto ~80
        [0.36, 0.35, 0.40, 0.32, 0.45, 0.35, 0.0],  # Corredor misto moderado -> conforto ~69
        [0.48, 0.46, 0.52, 0.48, 0.35, 0.45, 0.1],  # Avenida média -> conforto ~58
        [0.62, 0.58, 0.60, 0.64, 0.22, 0.60, 0.2],  # Pico moderado -> conforto ~46
        [0.74, 0.72, 0.68, 0.78, 0.12, 0.76, 0.25],  # Avenida movimentada -> conforto ~34
        [0.86, 0.84, 0.80, 0.88, 0.05, 0.88, 0.3],  # Terminal/centro lotado -> conforto ~22
        [0.95, 0.92, 0.88, 0.95, 0.02, 0.95, 0.35],  # Sobrecarga extrema -> conforto ~14
        [0.30, 0.68, 0.25, 0.45, 0.40, 0.55, 0.15],  # Pouco ruído mas muita gente -> conforto ~56
        [0.78, 0.30, 0.35, 0.72, 0.30, 0.48, 0.0],  # Trânsito barulhento com pouca gente -> conforto ~47
        [0.28, 0.26, 0.86, 0.22, 0.50, 0.20, 0.0],  # Sol intenso sem sombra -> conforto ~64
    ],
    dtype=float,
)
_PRIOR_Y = np.array(
    [93.0, 86.0, 80.0, 69.0, 58.0, 46.0, 34.0, 22.0, 14.0, 56.0, 47.0, 64.0],
    dtype=float,
)

_FEATURE_LABELS = (
    "Som urbano",
    "Movimento de pessoas",
    "Claridade e sol",
    "Vias movimentadas",
    "Presença de áreas verdes",
    "Cruzamentos e paradas",
    "Ritmo do dia",
)


@dataclass(frozen=True)
class MLRoutePrediction:
    """Resultado do preditor Ridge + calibração logística para uma rota."""

    predicted_comfort: int
    overload_risk_pct: int
    confidence_pct: int
    dominant_factor: str
    positive_factor: str
    online_samples_used: int
    factor_impacts: Dict[str, float]


@dataclass(frozen=True)
class SensoryZoneCluster:
    """Micro-zona descoberta por K-Means espacial ao longo do corredor."""

    kind: str  # "calma" ou "atencao"
    center_lat: float
    center_lon: float
    point_count: int
    label: str


@dataclass(frozen=True)
class AIRouteInsight:
    """Resumo interpretável de IA para exibir no painel do QRota."""

    headline: str
    risk_badge: str
    risk_tone: str  # "good", "warn"
    explanation: str
    personalized_note: str
    zones_summary: str


def _extract_route_features(
    evaluation: Any,
    holiday_ctx: Optional[HolidayContext] = None,
    live_checkins: Optional[Dict[str, Dict[str, Any]]] = None,
) -> np.ndarray:
    seg = evaluation.candidate.segments[0]
    noise_norm = float(np.clip((seg.noise_db - 42.0) / 44.0, 0.0, 1.0))
    crowd_norm = float(np.clip(seg.crowd_index, 0.0, 1.0))
    glare_norm = float(np.clip(seg.glare_index, 0.0, 1.0))
    major_norm = float(np.clip(getattr(evaluation, "major_road_pct", 30) / 100.0, 0.0, 1.0))
    refuge_ratio = float(np.clip(getattr(evaluation, "nearby_refuges", 0) / 5.0, 0.0, 1.0))
    hotspot_density = float(np.clip(getattr(evaluation, "nearby_hotspots", 0) / 10.0, 0.0, 1.0))
    hol_mod = float(holiday_ctx.crowd_modifier) if holiday_ctx else 0.0

    # Ajuste leve usando média de relatos comunitários ao vivo ativos (se existirem)
    if live_checkins:
        ov_count = sum(1 for v in live_checkins.values() if v.get("status_tone") == "sobrecarga")
        calm_count = sum(1 for v in live_checkins.values() if v.get("status_tone") == "calmo")
        net = (ov_count - calm_count) / max(1, len(live_checkins))
        crowd_norm = float(np.clip(crowd_norm + 0.08 * net, 0.0, 1.0))
        noise_norm = float(np.clip(noise_norm + 0.06 * net, 0.0, 1.0))

    return np.array(
        [noise_norm, crowd_norm, glare_norm, major_norm, refuge_ratio, hotspot_density, hol_mod],
        dtype=float,
    )


class SensoryMLPredictor:
    """Regressão Ridge L2 com adaptação online sobre histórico pessoal e check-ins ao vivo."""

    def __init__(self, l2_alpha: float = 1.2) -> None:
        self.l2_alpha = float(l2_alpha)
        self.weights: np.ndarray = np.zeros(_PRIOR_X.shape[1], dtype=float)
        self.bias: float = 70.0
        self.online_samples_used: int = 0
        self._fit(_PRIOR_X, _PRIOR_Y)

    def _fit(
        self,
        X: np.ndarray,
        y: np.ndarray,
        sample_weights: Optional[np.ndarray] = None,
    ) -> None:
        n_samples, n_features = X.shape
        X_aug = np.hstack([X, np.ones((n_samples, 1), dtype=float)])
        if sample_weights is not None:
            W = np.diag(np.asarray(sample_weights, dtype=float))
            XtW = X_aug.T @ W
        else:
            XtW = X_aug.T
        reg = np.eye(n_features + 1, dtype=float) * self.l2_alpha
        reg[-1, -1] = 0.0  # não regularizar o intercepto (bias)
        A = XtW @ X_aug + reg
        b = XtW @ y
        params = np.linalg.solve(A, b)
        self.weights = params[:-1]
        self.bias = float(params[-1])

    def adapt_online(
        self,
        marked_places: Sequence[Dict[str, Any]] = (),
        live_checkins: Optional[Dict[str, Dict[str, Any]]] = None,
    ) -> int:
        """Atualiza o modelo Ridge com exemplos derivados dos locais marcados e relatos ao vivo."""
        extra_x: List[np.ndarray] = []
        extra_y: List[float] = []
        extra_w: List[float] = []

        for mp in marked_places or ():
            reasons_txt = " ".join(str(r).lower() for r in (mp.get("reasons") or []))
            is_ov = mp.get("kind") == "sobrecarga"
            vec = np.array(
                [
                    0.82 if ("barulho" in reasons_txt or "sirene" in reasons_txt or is_ov) else 0.18,
                    0.80 if ("multid" in reasons_txt or "chei" in reasons_txt or is_ov) else 0.20,
                    0.78 if ("luz" in reasons_txt or "sol" in reasons_txt) else (0.60 if is_ov else 0.22),
                    0.72 if is_ov else 0.18,
                    0.10 if is_ov else 0.85,
                    0.70 if is_ov else 0.15,
                    0.10 if is_ov else -0.05,
                ],
                dtype=float,
            )
            extra_x.append(vec)
            extra_y.append(24.0 if is_ov else 90.0)
            extra_w.append(1.4)

        for ck in (live_checkins or {}).values():
            is_ov_ck = ck.get("status_tone") == "sobrecarga"
            vec = np.array(
                [
                    0.80 if is_ov_ck else 0.22,
                    0.82 if is_ov_ck else 0.20,
                    0.55 if is_ov_ck else 0.28,
                    0.60 if is_ov_ck else 0.25,
                    0.20 if is_ov_ck else 0.70,
                    0.65 if is_ov_ck else 0.20,
                    0.0,
                ],
                dtype=float,
            )
            extra_x.append(vec)
            extra_y.append(28.0 if is_ov_ck else 86.0)
            extra_w.append(0.9)

        if not extra_x:
            self.online_samples_used = 0
            return 0

        X_all = np.vstack([_PRIOR_X, np.vstack(extra_x)])
        y_all = np.concatenate([_PRIOR_Y, np.array(extra_y, dtype=float)])
        w_all = np.concatenate([np.ones(len(_PRIOR_Y), dtype=float), np.array(extra_w, dtype=float)])
        self._fit(X_all, y_all, sample_weights=w_all)
        self.online_samples_used = len(extra_x)
        return self.online_samples_used

    def predict_route(
        self,
        evaluation: Any,
        holiday_ctx: Optional[HolidayContext] = None,
        live_checkins: Optional[Dict[str, Dict[str, Any]]] = None,
    ) -> MLRoutePrediction:
        x = _extract_route_features(evaluation, holiday_ctx=holiday_ctx, live_checkins=live_checkins)
        raw_pred = float(np.dot(x, self.weights) + self.bias)

        # Penalidade/bônus explícito se a rota cruzar locais pessoais marcados
        if getattr(evaluation, "personal_overloads", ()):
            raw_pred -= 12.0 * len(evaluation.personal_overloads)
        if getattr(evaluation, "personal_helps", ()):
            raw_pred += 5.0 * len(evaluation.personal_helps)

        comfort = int(round(float(np.clip(raw_pred, 8.0, 98.0))))
        # Calibração logística: conforto 55 -> ~50% risco; conforto 85 -> ~8% risco
        logit = (55.0 - raw_pred) / 12.5
        risk_prob = float(1.0 / (1.0 + np.exp(-np.clip(logit, -10.0, 10.0))))
        risk_pct = int(round(risk_prob * 100.0))

        # Atribuição linear (SHAP-like) em relação a um trajeto neutro
        baseline = np.array([0.45, 0.45, 0.45, 0.40, 0.40, 0.40, 0.0], dtype=float)
        contribs = (x - baseline) * self.weights
        impact_map = {
            _FEATURE_LABELS[i]: round(float(contribs[i]), 2)
            for i in range(len(_FEATURE_LABELS))
        }
        dominant_neg = min(impact_map.items(), key=lambda kv: kv[1])[0]
        dominant_pos = max(impact_map.items(), key=lambda kv: kv[1])[0]

        base_conf = 74 + min(18, self.online_samples_used * 3) + (4 if live_checkins else 0)
        return MLRoutePrediction(
            predicted_comfort=comfort,
            overload_risk_pct=risk_pct,
            confidence_pct=min(96, base_conf),
            dominant_factor=dominant_neg,
            positive_factor=dominant_pos,
            online_samples_used=self.online_samples_used,
            factor_impacts=impact_map,
        )


def cluster_sensory_zones(
    refuges: Sequence[Dict[str, Any]],
    hotspots: Sequence[Dict[str, Any]],
    marked_places: Sequence[Dict[str, Any]] = (),
    city_suggestions: Sequence[Dict[str, Any]] = (),
    max_clusters: int = 3,
) -> List[SensoryZoneCluster]:
    """K-Means espacial em NumPy para detectar bolsões de calma e zonas de atenção."""
    pts: List[Tuple[float, float, float]] = []
    for r in refuges or ():
        if r.get("lat") is not None and r.get("lon") is not None:
            pts.append((float(r["lat"]), float(r["lon"]), 1.0))
    for h in hotspots or ():
        if h.get("lat") is not None and h.get("lon") is not None:
            pts.append((float(h["lat"]), float(h["lon"]), -1.0))
    for mp in marked_places or ():
        if mp.get("lat") is not None and mp.get("lon") is not None:
            pts.append((float(mp["lat"]), float(mp["lon"]), -1.5 if mp.get("kind") == "sobrecarga" else 1.5))
    for sg in city_suggestions or ():
        if sg.get("lat") is not None and sg.get("lon") is not None:
            pts.append((float(sg["lat"]), float(sg["lon"]), -1.2 if sg.get("kind") == "sobrecarga" else 1.2))

    if len(pts) < 3:
        return []

    arr = np.array(pts, dtype=float)
    coords = arr[:, :2]
    valences = arr[:, 2]
    k = min(max_clusters, max(2, len(pts) // 4))

    # Inicialização determinística por quantis espaciais (sem aleatoriedade instável)
    order = np.argsort(coords[:, 0] + coords[:, 1])
    init_idx = np.linspace(0, len(pts) - 1, k, dtype=int)
    centroids = coords[order[init_idx]].copy()

    labels = np.zeros(len(pts), dtype=int)
    for _ in range(12):
        dists = np.linalg.norm(coords[:, None, :] - centroids[None, :, :], axis=2)
        new_labels = np.argmin(dists, axis=1)
        if np.array_equal(new_labels, labels):
            break
        labels = new_labels
        for ci in range(k):
            mask = labels == ci
            if np.any(mask):
                centroids[ci] = coords[mask].mean(axis=0)

    zones: List[SensoryZoneCluster] = []
    for ci in range(k):
        mask = labels == ci
        count = int(np.sum(mask))
        if count == 0:
            continue
        mean_val = float(valences[mask].mean())
        kind = "calma" if mean_val >= 0.0 else "atencao"
        lbl = (
            f"Bolsão de calma ({count} pontos tranquilos)"
            if kind == "calma"
            else f"Zona de atenção ({count} pontos de estímulo)"
        )
        zones.append(
            SensoryZoneCluster(
                kind=kind,
                center_lat=float(centroids[ci, 0]),
                center_lon=float(centroids[ci, 1]),
                point_count=count,
                label=lbl,
            )
        )
    return zones


def adapt_user_weights(marked_places: Sequence[Dict[str, Any]]) -> Tuple[Dict[str, int], str]:
    """Aprende preferências sensoriais a partir dos motivos dos locais marcados pelo usuário."""
    bonuses = {"noise": 0, "crowd": 0, "glare": 0}
    if not marked_places:
        return bonuses, ""

    counts = {"noise": 0, "crowd": 0, "glare": 0}
    for mp in marked_places:
        if mp.get("kind") != "sobrecarga":
            continue
        txt = " ".join(str(r).lower() for r in (mp.get("reasons") or []))
        if "barulho" in txt or "buzina" in txt or "sirene" in txt or "som" in txt:
            counts["noise"] += 1
        if "multid" in txt or "fila" in txt or "chei" in txt:
            counts["crowd"] += 1
        if "luz" in txt or "sol" in txt or "claridade" in txt:
            counts["glare"] += 1

    bonuses["noise"] = min(2, counts["noise"])
    bonuses["crowd"] = min(2, counts["crowd"])
    bonuses["glare"] = min(2, counts["glare"])

    top_k, top_v = max(counts.items(), key=lambda kv: kv[1])
    if top_v == 0:
        return bonuses, ""
    names = {
        "noise": "ruído intenso",
        "crowd": "aglomerações",
        "glare": "claridade e luz forte",
    }
    return bonuses, f"A IA aprendeu com seus locais salvos a reforçar proteção contra {names[top_k]}."


def build_ai_route_insight(
    chosen_eval: Any,
    prediction: MLRoutePrediction,
    holiday_ctx: Optional[HolidayContext] = None,
    adapted_hint: str = "",
    zones: Sequence[SensoryZoneCluster] = (),
) -> AIRouteInsight:
    """Traduz a saída do modelo de ML + K-Means + BrasilAPI em orientação humana e calma."""
    if prediction.overload_risk_pct <= 28:
        risk_badge = f"Risco baixo de sobrecarga ({prediction.overload_risk_pct}%)"
        risk_tone = "good"
        headline = "Trajeto com ótimo equilíbrio sensorial agora"
    elif prediction.overload_risk_pct <= 52:
        risk_badge = f"Risco moderado ({prediction.overload_risk_pct}%)"
        risk_tone = "warn"
        headline = "Trajeto viável com pequenos pontos de atenção"
    else:
        risk_badge = f"Atenção sensorial ({prediction.overload_risk_pct}%)"
        risk_tone = "warn"
        headline = "Recomendamos fone ou pausa breve neste trecho"

    parts = [
        f"Nosso modelo de aprendizado de máquina estima {prediction.predicted_comfort}% de conforto "
        f"(confiança de {prediction.confidence_pct}%).",
        f"Principal ponto positivo: {prediction.positive_factor.lower()}; "
        f"principal ponto de atenção: {prediction.dominant_factor.lower()}.",
    ]
    if holiday_ctx and holiday_ctx.is_holiday:
        parts.append(holiday_ctx.crowd_note)

    calm_z = sum(1 for z in zones if z.kind == "calma")
    warn_z = sum(1 for z in zones if z.kind == "atencao")
    zones_summary = ""
    if zones:
        zones_summary = f"Mapeamento inteligente do corredor: {calm_z} bolsão(ões) de calma e {warn_z} zona(s) de atenção."

    return AIRouteInsight(
        headline=headline,
        risk_badge=risk_badge,
        risk_tone=risk_tone,
        explanation=" ".join(parts),
        personalized_note=adapted_hint,
        zones_summary=zones_summary,
    )
