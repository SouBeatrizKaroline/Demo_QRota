"""Correlação em tempo real de clima, claridade (UV), trânsito e contexto urbano para o QRota.

Integra dados abertos da Open-Meteo (clima, chuva, vento, UV e horário local) com
elementos viários reais do OpenStreetMap (OSRM + Overpass) para estimar o conforto
sensorial com maior precisão e explicar o resultado em linguagem simples.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
import json
import urllib.parse
import urllib.request
from typing import Any, Dict, List, Tuple

from .graph_qubo import CandidateRoute, UrbanSegment

USER_AGENT = "QRota-Accessible-Router/2.0 (https://github.com/SouBeatrizKaroline/Demo_QRota)"

WMO_WEATHER_MAP: Dict[int, Tuple[str, str]] = {
    0: ("Céu limpo", "☀️"),
    1: ("Sol com poucas nuvens", "🌤️"),
    2: ("Parcialmente nublado", "⛅"),
    3: ("Nublado", "☁️"),
    45: ("Neblina", "🌫️"),
    48: ("Neblina intensa", "🌫️"),
    51: ("Garoa leve", "🌦️"),
    53: ("Garoa moderada", "🌦️"),
    55: ("Garoa forte", "🌧️"),
    61: ("Chuva leve", "🌦️"),
    63: ("Chuva moderada", "🌧️"),
    65: ("Chuva forte", "🌧️"),
    80: ("Pancadas leves", "🌦️"),
    81: ("Pancadas moderadas", "🌧️"),
    82: ("Pancadas fortes", "⛈️"),
    95: ("Tempestade", "⛈️"),
    96: ("Tempestade com granizo", "⛈️"),
    99: ("Tempestade intensa", "⛈️"),
}

MAJOR_ROAD_KEYWORDS = (
    "avenida",
    "av.",
    "rodovia",
    "br-",
    "pe-",
    "sp-",
    "rj-",
    "expresso",
    "viaduto",
    "marginal",
    "perimetral",
    "tunel",
    "túnel",
    "elevado",
    "estrada",
)


@dataclass(frozen=True)
class RealtimeWeather:
    """Condições meteorológicas e solares em tempo real no corredor da rota."""

    temperature_c: float
    feels_like_c: float
    humidity_pct: int
    precipitation_mm: float
    wind_kmh: float
    cloud_cover_pct: int
    uv_index: float
    is_day: bool
    weather_code: int
    condition_label: str
    condition_icon: str
    local_time_str: str
    local_hour: int
    weekday: int
    is_live: bool


@dataclass(frozen=True)
class TrafficContext:
    """Estado de trânsito urbano correlacionado por horário local, clima e vias."""

    level: str  # "leve" | "moderado" | "intenso"
    label: str
    multiplier: float
    reason: str
    light_label: str
    light_note: str
    correlation_summary: str


@dataclass(frozen=True)
class RouteEvaluation:
    """Avaliação completa e explicável de uma rota candidata."""

    candidate: CandidateRoute
    duration_min: int
    distance_km: float
    comfort_score: int
    comfort_label: str
    noise_label: str
    traffic_label: str
    glare_label: str
    nearby_refuges: int
    nearby_hotspots: int
    major_road_pct: int
    short_reason: str


def _http_get_json(url: str, timeout: int = 10) -> Any:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _describe_wmo(code: int, is_day: bool) -> Tuple[str, str]:
    label, icon = WMO_WEATHER_MAP.get(code, ("Tempo variável", "⛅"))
    if not is_day and code in (0, 1):
        return ("Noite limpa", "🌙")
    if not is_day and code == 2:
        return ("Noite com nuvens", "☁️")
    return label, icon


def fallback_weather() -> RealtimeWeather:
    """Retorna estimativa segura caso a API de clima esteja indisponível."""
    now = datetime.now()
    is_day = 6 <= now.hour < 18
    return RealtimeWeather(
        temperature_c=26.0,
        feels_like_c=27.0,
        humidity_pct=65,
        precipitation_mm=0.0,
        wind_kmh=12.0,
        cloud_cover_pct=35,
        uv_index=5.0 if is_day else 0.0,
        is_day=is_day,
        weather_code=2,
        condition_label="Parcialmente nublado" if is_day else "Noite calma",
        condition_icon="⛅" if is_day else "🌙",
        local_time_str=now.strftime("%H:%M"),
        local_hour=now.hour,
        weekday=now.weekday(),
        is_live=False,
    )


def fetch_realtime_weather(lat: float, lon: float) -> RealtimeWeather:
    """Consulta clima, chuva, vento, nuvens, UV e horário local via Open-Meteo."""
    params = urllib.parse.urlencode(
        {
            "latitude": f"{lat:.5f}",
            "longitude": f"{lon:.5f}",
            "current": (
                "temperature_2m,apparent_temperature,relative_humidity_2m,"
                "is_day,precipitation,weather_code,cloud_cover,wind_speed_10m"
            ),
            "hourly": "uv_index",
            "timezone": "auto",
            "forecast_days": 1,
        }
    )
    url = f"https://api.open-meteo.com/v1/forecast?{params}"
    try:
        data = _http_get_json(url, timeout=10)
        cur = data.get("current", {})
        time_str = str(cur.get("time", ""))
        local_dt = datetime.fromisoformat(time_str) if time_str else datetime.now()
        hour = local_dt.hour

        uv_list = data.get("hourly", {}).get("uv_index", [])
        uv_now = float(uv_list[hour]) if 0 <= hour < len(uv_list) else 0.0

        is_day = bool(int(cur.get("is_day", 1)))
        code = int(cur.get("weather_code", 2))
        label, icon = _describe_wmo(code, is_day)

        return RealtimeWeather(
            temperature_c=round(float(cur.get("temperature_2m", 25.0)), 1),
            feels_like_c=round(float(cur.get("apparent_temperature", 26.0)), 1),
            humidity_pct=int(round(float(cur.get("relative_humidity_2m", 60)))),
            precipitation_mm=round(float(cur.get("precipitation", 0.0)), 1),
            wind_kmh=round(float(cur.get("wind_speed_10m", 10.0)), 1),
            cloud_cover_pct=int(round(float(cur.get("cloud_cover", 30)))),
            uv_index=round(max(0.0, uv_now), 1),
            is_day=is_day,
            weather_code=code,
            condition_label=label,
            condition_icon=icon,
            local_time_str=local_dt.strftime("%H:%M"),
            local_hour=hour,
            weekday=local_dt.weekday(),
            is_live=True,
        )
    except Exception:
        return fallback_weather()


def infer_traffic_context(
    weather: RealtimeWeather,
    hotspot_count: int = 0,
) -> TrafficContext:
    """Correlaciona horário local, dia da semana, chuva e adensamento urbano."""
    hour = weather.local_hour
    is_weekend = weather.weekday >= 5
    is_raining = weather.precipitation_mm >= 0.2 or weather.weather_code in (
        51, 53, 55, 61, 63, 65, 80, 81, 82, 95, 96, 99
    )

    if not is_weekend and (7 <= hour <= 9 or 17 <= hour <= 19):
        base_mult = 1.28
        level = "intenso"
        label = "Trânsito intenso"
        reason = f"Horário de pico ({weather.local_time_str})"
    elif (not is_weekend and 10 <= hour <= 16) or (is_weekend and 10 <= hour <= 18):
        base_mult = 1.05
        level = "moderado"
        label = "Trânsito moderado"
        reason = f"Movimento comercial ({weather.local_time_str})"
    elif 20 <= hour <= 22:
        base_mult = 0.86
        level = "leve"
        label = "Trânsito leve"
        reason = f"Fluxo reduzindo à noite ({weather.local_time_str})"
    else:
        base_mult = 0.72
        level = "leve"
        label = "Trânsito tranquilo"
        reason = f"Horário calmo ({weather.local_time_str})"

    if is_raining:
        base_mult = round(min(1.42, base_mult + 0.16), 2)
        if level == "leve":
            level = "moderado"
            label = "Trânsito mais lento"
        elif level == "moderado":
            level = "intenso"
            label = "Trânsito intenso"
        reason = f"{reason} + chuva aumenta lentidão e buzinas"
    elif hotspot_count >= 12 and level == "moderado":
        base_mult = round(base_mult + 0.08, 2)
        reason = f"{reason} + muitos cruzamentos no entorno"

    if not weather.is_day:
        light_label = "Baixa claridade"
        light_note = "Sem sol direto; atenção apenas a faróis em avenidas."
    elif is_raining or weather.cloud_cover_pct >= 75:
        light_label = "Luz suave"
        light_note = "Céu fechado reduz o ofuscamento visual."
    elif weather.uv_index >= 6.0 or (weather.cloud_cover_pct < 35 and 10 <= hour <= 15):
        light_label = "Sol forte"
        light_note = f"UV {weather.uv_index:.0f} — ruas arborizadas trazem mais alívio."
    else:
        light_label = "Claridade moderada"
        light_note = f"UV {weather.uv_index:.0f} — conforto visual equilibrado."

    effects: List[str] = []
    if is_raining:
        effects.append("a chuva tende a deixar o trânsito mais barulhento nas avenidas")
    elif level == "intenso":
        effects.append("o horário de pico aumenta o ruído e o fluxo em vias grandes")
    elif level == "moderado":
        effects.append("há movimento regular nas avenidas principais")
    else:
        effects.append("o trânsito está mais calmo neste horário")

    if weather.is_day and (weather.uv_index >= 6.0 or weather.feels_like_c >= 30.0):
        effects.append("o calor/sol forte faz áreas verdes e sombra pesarem mais na escolha")
    elif not weather.is_day:
        effects.append("à noite priorizamos ruas previsíveis e com menos faróis intensos")
    elif is_raining:
        effects.append("o céu nublado reduz a claridade forte")

    correlation_summary = (
        f"Como {effects[0]}"
        + (f" e {effects[1]}" if len(effects) > 1 else "")
        + ", ajustamos o peso de cada rua automaticamente."
    )

    return TrafficContext(
        level=level,
        label=label,
        multiplier=base_mult,
        reason=reason,
        light_label=light_label,
        light_note=light_note,
        correlation_summary=correlation_summary,
    )


def noise_label_pt(db: float) -> str:
    if db <= 55.0:
        return f"Silencioso (~{db:.0f} dB)"
    if db <= 66.0:
        return f"Moderado (~{db:.0f} dB)"
    return f"Barulhento (~{db:.0f} dB)"


def traffic_label_pt(crowd_idx: float) -> str:
    if crowd_idx <= 0.34:
        return "Pouco movimento"
    if crowd_idx <= 0.62:
        return "Movimento moderado"
    return "Muito movimento"


def glare_label_pt(glare_idx: float, is_day: bool) -> str:
    if not is_day:
        return "Luz noturna suave" if glare_idx <= 0.45 else "Faróis intensos"
    if glare_idx <= 0.34:
        return "Luz confortável"
    if glare_idx <= 0.62:
        return "Claridade moderada"
    return "Sol forte / ofuscamento"


def comfort_badge_pt(score: int) -> str:
    if score >= 78:
        return "Muito tranquila"
    if score >= 62:
        return "Tranquila"
    if score >= 45:
        return "Moderada"
    return "Mais agitada"


def evaluate_osrm_route(
    idx: int,
    osrm_route: Dict[str, Any],
    refuges: List[Dict[str, Any]],
    hotspots: List[Dict[str, Any]],
    weather: RealtimeWeather,
    traffic: TrafficContext,
) -> RouteEvaluation:
    """Correlaciona geometria OSRM + refúgios + pontos de trânsito + clima em tempo real."""
    distance_m = int(round(float(osrm_route.get("distance", 1000.0))))
    duration_min = max(1, int(round(float(osrm_route.get("duration", distance_m / 1.25)) / 60.0)))
    legs = osrm_route.get("legs", [])
    steps = legs[0].get("steps", []) if legs else []

    major_roads = sum(
        1
        for s in steps
        if any(kw in str(s.get("name", "")).lower() for kw in MAJOR_ROAD_KEYWORDS)
    )
    ratio_major = major_roads / max(len(steps), 1)
    coords = osrm_route.get("geometry", {}).get("coordinates", [])
    sampled = coords[:: max(1, len(coords) // 32)] if coords else []

    nearby_refuges = 0
    for r in refuges:
        if any(abs(lat - r["lat"]) < 0.0030 and abs(lon - r["lon"]) < 0.0030 for lon, lat in sampled):
            nearby_refuges += 1

    nearby_hotspots = 0
    for h in hotspots:
        if any(abs(lat - h["lat"]) < 0.0018 and abs(lon - h["lon"]) < 0.0018 for lon, lat in sampled):
            nearby_hotspots += 1

    has_refuge = nearby_refuges > 0
    hotspot_factor = min(1.0, nearby_hotspots / 8.0)

    wind_penalty = 3.0 if weather.wind_kmh >= 24.0 else (1.5 if weather.wind_kmh >= 16.0 else 0.0)
    rain_noise = 3.5 if weather.precipitation_mm >= 0.2 else 0.0
    base_noise = 46.5 + 26.0 * ratio_major + 9.0 * hotspot_factor + wind_penalty + rain_noise
    noise_db = round(
        max(42.0, min(88.0, base_noise * (0.86 + 0.14 * traffic.multiplier) - (4.5 if has_refuge else 0.0))),
        1,
    )

    raw_crowd = (0.16 + 0.48 * ratio_major + 0.24 * hotspot_factor) * traffic.multiplier
    crowd_index = round(max(0.08, min(0.98, raw_crowd - (0.06 if has_refuge else 0.0))), 2)

    if not weather.is_day:
        glare_index = round(max(0.10, min(0.82, 0.15 + 0.45 * ratio_major + 0.15 * hotspot_factor)), 2)
    else:
        sun_factor = max(0.25, 1.0 - (weather.cloud_cover_pct / 130.0))
        uv_boost = min(0.32, weather.uv_index * 0.035)
        shade_relief = min(0.22, nearby_refuges * 0.06)
        raw_glare = (0.20 + 0.36 * ratio_major) * sun_factor + uv_boost - shade_relief
        glare_index = round(max(0.10, min(0.96, raw_glare)), 2)

    noise_norm = max(0.0, min(1.0, (noise_db - 42.0) / 44.0))
    penalty = 0.42 * noise_norm + 0.34 * crowd_index + 0.24 * glare_index
    bonus = min(0.14, nearby_refuges * 0.04)
    comfort_score = int(round(max(18.0, min(97.0, (1.0 - penalty + bonus) * 100.0))))

    segment = UrbanSegment(
        segment_id=f"SEG-{idx + 1}",
        origin="Ponto de partida",
        destination="Destino",
        distance_m=distance_m,
        noise_db=noise_db,
        crowd_index=crowd_index,
        glare_index=glare_index,
        has_calm_refuge=has_refuge,
    )
    candidate = CandidateRoute(
        route_id=f"R{idx + 1}",
        name=f"Caminho {idx + 1}",
        segments=[segment],
    )

    reasons: List[str] = []
    if ratio_major <= 0.22:
        reasons.append("passa por ruas mais residenciais")
    else:
        reasons.append("cruza trechos de avenidas movimentadas")
    if nearby_refuges > 0:
        plural = "área de pausa" if nearby_refuges == 1 else "áreas de pausa"
        reasons.append(f"tem {nearby_refuges} {plural} por perto")
    if nearby_hotspots >= 5:
        reasons.append(f"passa por {nearby_hotspots} cruzamentos ou paradas agitadas")

    return RouteEvaluation(
        candidate=candidate,
        duration_min=duration_min,
        distance_km=round(distance_m / 1000.0, 2),
        comfort_score=comfort_score,
        comfort_label=comfort_badge_pt(comfort_score),
        noise_label=noise_label_pt(noise_db),
        traffic_label=traffic_label_pt(crowd_index),
        glare_label=glare_label_pt(glare_index, weather.is_day),
        nearby_refuges=nearby_refuges,
        nearby_hotspots=nearby_hotspots,
        major_road_pct=int(round(ratio_major * 100)),
        short_reason=", ".join(reasons).capitalize() + ".",
    )


def explain_recommendation(
    chosen: RouteEvaluation,
    all_evals: List[RouteEvaluation],
    weather: RealtimeWeather,
    traffic: TrafficContext,
) -> str:
    """Gera uma explicação curta, acolhedora e sem jargão de por que a rota foi escolhida."""
    others = [e for e in all_evals if e.candidate.route_id != chosen.candidate.route_id]
    parts: List[str] = []

    if others:
        busiest = min(others, key=lambda e: e.comfort_score)
        diff_score = chosen.comfort_score - busiest.comfort_score
        diff_min = chosen.duration_min - busiest.duration_min
        if diff_score >= 4:
            if diff_min > 0:
                parts.append(
                    f"Entrega mais tranquilidade (+{diff_score} pontos de conforto) "
                    f"levando apenas {diff_min} min a mais."
                )
            else:
                parts.append(
                    f"É ao mesmo tempo mais tranquila (+{diff_score} pontos) e igualmente rápida."
                )
        else:
            parts.append("Tem o melhor equilíbrio entre calma, distância e previsibilidade agora.")
    else:
        parts.append("É o trajeto a pé mais equilibrado encontrado neste momento.")

    if chosen.nearby_refuges > 0:
        word = "ponto de descanso" if chosen.nearby_refuges == 1 else "pontos de descanso"
        parts.append(f"Conta com {chosen.nearby_refuges} {word} próximos caso você queira fazer uma pausa.")

    if weather.is_day and weather.uv_index >= 6.0:
        parts.append("Com o sol forte de agora, priorizamos menor exposição à claridade.")
    elif weather.precipitation_mm >= 0.2:
        parts.append("Com chuva no momento, evitamos vias onde o trânsito gera mais ruído.")
    elif traffic.level == "intenso":
        parts.append("No trânsito intenso deste horário, desviamos das avenidas mais carregadas.")

    return " ".join(parts[:3])
