"""Correlação em tempo real de clima, claridade (UV), qualidade do ar, trânsito e contexto urbano.

Integra dados abertos da Open-Meteo (clima, chuva, vento, UV, horário local e qualidade do ar PM2.5/AQI)
com elementos viários reais do OpenStreetMap (OSRM + Overpass) para estimar o conforto sensorial,
gerar a linha do tempo previsível do trajeto e explicar a escolha em linguagem simples e inclusiva.
"""

from __future__ import annotations

from datetime import date

from dataclasses import dataclass
from datetime import datetime
import json
import urllib.parse
import urllib.request
from typing import Any, Dict, List, Optional, Tuple

from .graph_qubo import CandidateRoute, UrbanSegment

USER_AGENT = "QRota-Accessible-Router/2.2 (https://github.com/SouBeatrizKaroline/Demo_QRota)"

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

COMMERCIAL_MARKET_KEYWORDS = (
    "mercado",
    "supermercado",
    "hiper",
    "atacad",
    "feira",
    "shopping",
    "comercio",
    "comercial",
    "galeria",
    "centro",
    "terminal",
    "estacao",
    "estação",
    "bar",
    "restaurante",
    "padaria",
    "loja",
)


def get_seasonal_movement_factor(ref_date: Optional[date] = None) -> Tuple[float, float, str]:
    """Retorna (bonus_multiplicador, bonus_db_comercio, rotulo) conforme epoca movimentada do ano."""
    d = ref_date or date.today()
    m, day = d.month, d.day
    if m == 12 and 1 <= day <= 25:
        return 0.12, 3.5, "movimento de Natal e fim de ano no comércio"
    if m == 11 and 15 <= day <= 30:
        return 0.08, 2.5, "movimento comercial de Black Friday"
    if m == 6 and 15 <= day <= 30:
        return 0.10, 3.0, "movimento de festas juninas"
    if m == 2 and 1 <= day <= 25:
        return 0.12, 3.5, "movimento de Carnaval"
    if (m == 5 and 1 <= day <= 14) or (m == 10 and 1 <= day <= 12):
        return 0.06, 1.8, "movimento comercial de data comemorativa"
    return 0.0, 0.0, ""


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
    """Condições meteorológicas, solares e de qualidade do ar em tempo real."""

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
    us_aqi: int = 32
    pm2_5: float = 8.0
    air_label: str = "Ar bom"


@dataclass(frozen=True)
class TrafficContext:
    """Estado de trânsito urbano correlacionado por horário local, clima, ar e vias."""

    level: str  # "leve" | "moderado" | "intenso"
    label: str
    multiplier: float
    reason: str
    light_label: str
    light_note: str
    correlation_summary: str


@dataclass(frozen=True)
class RouteStepCue:
    """Etapa simplificada e previsível do trajeto para reduzir ansiedade antes de sair."""

    order: int
    street_name: str
    distance_m: int
    level: str  # "calmo" | "moderado" | "atencao"
    level_label: str
    tip: str


@dataclass(frozen=True)
class RouteEvaluation:
    """Avaliação completa e explicável de uma rota candidata."""

    candidate: CandidateRoute
    duration_min: int
    duration_text: str
    distance_km: float
    distance_text: str
    comfort_score: int
    comfort_label: str
    noise_label: str
    traffic_label: str
    glare_label: str
    nearby_refuges: int
    nearby_hotspots: int
    major_road_pct: int
    short_reason: str
    timeline: Tuple[RouteStepCue, ...] = ()
    personal_overloads: Tuple[str, ...] = ()
    personal_helps: Tuple[str, ...] = ()


def format_km_pt(km: float) -> str:
    return f"{km:.2f} km".replace(".", ",")


def format_duration_pt(minutes: int) -> str:
    if minutes < 60:
        return f"{minutes} min"
    hours, rem = divmod(minutes, 60)
    return f"{hours}h {rem:02d} min" if rem else f"{hours}h"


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


def _air_quality_label(us_aqi: int) -> str:
    if us_aqi <= 50:
        return "Ar bom"
    if us_aqi <= 100:
        return "Ar moderado"
    return "Ar carregado"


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
        us_aqi=35,
        pm2_5=9.0,
        air_label="Ar bom",
    )


def fetch_realtime_air_quality(lat: float, lon: float) -> Tuple[int, float, str]:
    """Consulta qualidade do ar (US AQI e PM2.5) via Open-Meteo Air Quality."""
    params = urllib.parse.urlencode(
        {
            "latitude": f"{lat:.5f}",
            "longitude": f"{lon:.5f}",
            "current": "us_aqi,pm2_5",
            "timezone": "auto",
        }
    )
    url = f"https://air-quality-api.open-meteo.com/v1/air-quality?{params}"
    try:
        data = _http_get_json(url, timeout=8)
        cur = data.get("current", {})
        aqi = int(round(float(cur.get("us_aqi", 35))))
        pm25 = round(float(cur.get("pm2_5", 9.0)), 1)
        return aqi, pm25, _air_quality_label(aqi)
    except Exception:
        return 35, 9.0, "Ar bom"


def fetch_realtime_weather(lat: float, lon: float) -> RealtimeWeather:
    """Consulta clima, chuva, vento, nuvens, UV, horário local e qualidade do ar via Open-Meteo."""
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
        us_aqi, pm2_5, air_label = fetch_realtime_air_quality(lat, lon)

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
            us_aqi=us_aqi,
            pm2_5=pm2_5,
            air_label=air_label,
        )
    except Exception:
        return fallback_weather()


def infer_traffic_context(
    weather: RealtimeWeather,
    hotspot_count: int = 0,
) -> TrafficContext:
    """Correlaciona horário local, dia da semana, chuva, qualidade do ar e adensamento urbano."""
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
        reason = f"Movimento do dia ({weather.local_time_str})"
    elif 20 <= hour <= 22:
        base_mult = 0.86
        level = "leve"
        label = "Trânsito leve"
        reason = f"Movimento diminuindo ({weather.local_time_str})"
    else:
        base_mult = 0.72
        level = "leve"
        label = "Trânsito tranquilo"
        reason = f"Horário mais calmo ({weather.local_time_str})"

    if is_raining:
        base_mult = round(min(1.42, base_mult + 0.16), 2)
        if level == "leve":
            level = "moderado"
            label = "Trânsito mais lento"
        elif level == "moderado":
            level = "intenso"
            label = "Trânsito intenso"
        reason = f"{reason} • chuva gera mais lentidão e buzinas"
    elif hotspot_count >= 12 and level == "moderado":
        base_mult = round(base_mult + 0.08, 2)
        reason = f"{reason} • vários cruzamentos na área"

    seas_mult, _, seas_label = get_seasonal_movement_factor()
    if seas_mult > 0.0 and 8 <= hour <= 21:
        base_mult = round(min(1.52, base_mult + seas_mult), 2)
        reason = f"{reason} • {seas_label}"

    if weather.us_aqi > 75:
        base_mult = round(min(1.55, base_mult + 0.07), 2)
        reason = f"{reason} • {weather.air_label} (AQI {weather.us_aqi})"
    else:
        reason = f"{reason} • {weather.air_label}"

    if not weather.is_day:
        light_label = "Luz noturna"
        light_note = "Sem sol direto. Vale atenção apenas aos faróis nas avenidas."
    elif is_raining or weather.cloud_cover_pct >= 75:
        light_label = "Luz suave"
        light_note = "Céu nublado deixa a visão mais descansada."
    elif weather.uv_index >= 6.0 or (weather.cloud_cover_pct < 35 and 10 <= hour <= 15):
        light_label = "Sol forte"
        light_note = f"UV {weather.uv_index:.0f} — ruas com árvores e sombra ajudam bastante."
    else:
        light_label = "Claridade confortável"
        light_note = f"UV {weather.uv_index:.0f} — luz agradável para caminhar."

    effects: List[str] = []
    if is_raining:
        effects.append("a chuva costuma deixar as avenidas mais barulhentas")
    elif level == "intenso":
        effects.append("este é um horário com mais carros e barulho nas vias grandes")
    elif level == "moderado":
        effects.append("há movimento comum nas avenidas principais")
    else:
        effects.append("as ruas estão mais calmas neste horário")

    if weather.is_day and (weather.uv_index >= 6.0 or weather.feels_like_c >= 30.0):
        effects.append("o sol forte faz ruas com sombra valerem mais pontos")
    elif not weather.is_day:
        effects.append("à noite damos preferência a trechos previsíveis e com menos faróis")
    elif is_raining:
        effects.append("o céu fechado já alivia a claridade")

    correlation_summary = (
        f"Como {effects[0]}"
        + (f" e {effects[1]}" if len(effects) > 1 else "")
        + ", ajustamos a escolha do caminho automaticamente para você."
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


def build_route_timeline(
    osrm_route: Dict[str, Any],
    traffic: TrafficContext,
) -> Tuple[RouteStepCue, ...]:
    """Agrupa as etapas do OSRM em passos previsíveis com nível de calma por trecho."""
    legs = osrm_route.get("legs", [])
    steps = legs[0].get("steps", []) if legs else []
    merged: List[Dict[str, Any]] = []

    for s in steps:
        raw_name = str(s.get("name", "")).strip()
        dist = int(round(float(s.get("distance", 0.0))))
        if dist < 25 and raw_name == "":
            continue
        street = raw_name or "Trecho de ligação"
        if merged and merged[-1]["street"].lower() == street.lower():
            merged[-1]["dist"] += dist
        else:
            merged.append({"street": street, "dist": max(15, dist)})

    cues: List[RouteStepCue] = []
    for idx, item in enumerate(merged[:8], start=1):
        name_l = item["street"].lower()
        is_major = any(kw in name_l for kw in MAJOR_ROAD_KEYWORDS)
        if is_major and traffic.level == "intenso":
            lvl, lbl = "atencao", "Trecho mais movimentado"
            tip = "Via maior em horário cheio. Se usar fone ou abafador, este é um bom momento."
        elif is_major:
            lvl, lbl = "moderado", "Movimento moderado"
            tip = "Trecho de avenida. Atravesse com calma pela faixa e siga para ruas menores."
        else:
            lvl, lbl = "calmo", "Trecho mais calmo"
            tip = "Rua de fluxo menor, mais confortável para ir no seu ritmo."
        cues.append(
            RouteStepCue(
                order=idx,
                street_name=item["street"],
                distance_m=item["dist"],
                level=lvl,
                level_label=lbl,
                tip=tip,
            )
        )
    return tuple(cues)


def noise_label_pt(db: float) -> str:
    if db <= 55.0:
        return f"Calmo (~{db:.0f} dB)"
    if db <= 66.0:
        return f"Moderado (~{db:.0f} dB)"
    return f"Mais barulhento (~{db:.0f} dB)"


def traffic_label_pt(crowd_idx: float) -> str:
    if crowd_idx <= 0.34:
        return "Pouco movimento"
    if crowd_idx <= 0.62:
        return "Movimento moderado"
    return "Bastante movimento"


def glare_label_pt(glare_idx: float, is_day: bool) -> str:
    if not is_day:
        return "Luz suave à noite" if glare_idx <= 0.45 else "Atenção a faróis"
    if glare_idx <= 0.34:
        return "Luz confortável"
    if glare_idx <= 0.62:
        return "Claridade moderada"
    return "Sol forte"


def comfort_badge_pt(score: int) -> str:
    if score >= 78:
        return "Bem tranquilo"
    if score >= 62:
        return "Tranquilo"
    if score >= 45:
        return "Conforto médio"
    return "Mais agitado"



# Modos de locomoção suportados: (rótulo, perfil OSRM, metros/min, descrição curta, dica sensorial)
TRANSPORT_MODES: Dict[str, Tuple[str, str, float, str, str]] = {
    "caminhada": (
        "🚶 Caminhada",
        "foot",
        75.0,
        "A pé (~4,5 km/h)",
        "Prioriza calçadas tranquilas, sombra e lugares para pausa.",
    ),
    "corrida": (
        "🏃 Corrida",
        "foot",
        150.0,
        "Correndo (~9 km/h)",
        "Ritmo ativo ao ar livre com menos cruzamentos e ar mais leve.",
    ),
    "bicicleta": (
        "🚲 Bicicleta",
        "bike",
        250.0,
        "De bicicleta (~15 km/h)",
        "Prefere vias mais fluidas, menos trânsito pesado e trechos arborizados.",
    ),
    "transporte_publico": (
        "🚌 Ônibus / Metrô",
        "driving",
        300.0,
        "Transporte público (inclui espera)",
        "Estimativa com tempo de embarque; leve fone ou abafador para paradas e estações.",
    ),
    "carro": (
        "🚗 Carro",
        "driving",
        480.0,
        "De carro (trânsito urbano)",
        "Evita corredores mais travados, buzinas e sobrecarga visual em cruzamentos.",
    ),
    "moto": (
        "🏍️ Moto",
        "driving",
        560.0,
        "De moto (trânsito urbano)",
        "Trajeto ágil priorizando fluidez e menos tempo parado em avenidas barulhentas.",
    ),
}


def evaluate_osrm_route(
    idx: int,
    osrm_route: Dict[str, Any],
    refuges: List[Dict[str, Any]],
    hotspots: List[Dict[str, Any]],
    weather: RealtimeWeather,
    traffic: TrafficContext,
    transport_mode: str = "caminhada",
    marked_places: Optional[List[Dict[str, Any]]] = None,
) -> RouteEvaluation:
    """Correlaciona geometria OSRM + refúgios + pontos de trânsito + espaços marcados + clima/ar."""
    distance_m = int(round(float(osrm_route.get("distance", 1000.0))))
    mode_cfg = TRANSPORT_MODES.get(transport_mode, TRANSPORT_MODES["caminhada"])
    speed_m_per_min = mode_cfg[2]
    raw_dur_sec = float(osrm_route.get("duration", 0.0))
    osrm_min = max(1, int(round(raw_dur_sec / 60.0))) if raw_dur_sec > 0 else max(1, int(round(distance_m / speed_m_per_min)))

    if transport_mode == "caminhada":
        realistic_min = max(1, int(round(distance_m / 75.0)))
        duration_min = realistic_min if (distance_m / max(osrm_min, 1)) > 100.0 else osrm_min
    elif transport_mode == "transporte_publico":
        # Tempo de deslocamento + média de 6 min de espera/embarque
        duration_min = max(5, int(round((distance_m / speed_m_per_min) * (0.9 + 0.15 * traffic.multiplier))) + 6)
    elif transport_mode in ("carro", "moto"):
        base_m = max(2, int(round((distance_m / speed_m_per_min) * (0.88 + 0.18 * traffic.multiplier))))
        duration_min = base_m
    else:
        duration_min = max(1, int(round(distance_m / speed_m_per_min)))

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
        if any(abs(lat - r["lat"]) < 0.0035 and abs(lon - r["lon"]) < 0.0035 for lon, lat in sampled):
            nearby_refuges += 1

    nearby_hotspots = 0
    for h in hotspots:
        if any(abs(lat - h["lat"]) < 0.0018 and abs(lon - h["lon"]) < 0.0018 for lon, lat in sampled):
            nearby_hotspots += 1

    personal_overloads: List[str] = []
    personal_helps: List[str] = []
    ov_noise_add = 0.0
    ov_crowd_add = 0.0
    ov_glare_add = 0.0
    ov_score_penalty = 0.0
    help_score_bonus = 0.0

    for mp in (marked_places or []):
        mp_lat = mp.get("lat")
        mp_lon = mp.get("lon")
        if mp_lat is None or mp_lon is None:
            continue
        try:
            f_lat, f_lon = float(mp_lat), float(mp_lon)
        except (TypeError, ValueError):
            continue
        # ~300 m ao redor do trajeto amostrado
        if any(abs(lat - f_lat) < 0.0028 and abs(lon - f_lon) < 0.0028 for lon, lat in sampled):
            mp_name = str(mp.get("name") or "Espaço marcado").strip()
            if mp.get("kind") == "sobrecarga":
                personal_overloads.append(mp_name)
                reasons_low = " ".join(str(x).lower() for x in (mp.get("reasons") or []))
                ov_noise_add += 6.5 if any(k in reasons_low for k in ("barulho", "obra", "sirene")) else 4.5
                ov_crowd_add += 0.16 if any(k in reasons_low for k in ("gente", "aglomera", "fila")) else 0.12
                ov_glare_add += 0.16 if any(k in reasons_low for k in ("luz", "sol")) else 0.08
                ov_score_penalty += 12.0
            else:
                personal_helps.append(mp_name)
                nearby_refuges += 1
                help_score_bonus += 5.0

    commercial_steps = sum(
        1
        for s in steps
        if any(kw in str(s.get("name", "")).lower() for kw in COMMERCIAL_MARKET_KEYWORDS)
    )
    nearby_commerce = sum(
        1
        for h in hotspots
        if any(kw in f"{h.get('name', '')} {h.get('kind', '')}".lower() for kw in COMMERCIAL_MARKET_KEYWORDS)
        and any(abs(lat - h["lat"]) < 0.0022 and abs(lon - h["lon"]) < 0.0022 for lon, lat in sampled)
    )
    commerce_factor = min(1.0, (commercial_steps / max(len(steps), 1)) * 1.4 + nearby_commerce * 0.18)
    is_business_hours = 8 <= weather.local_hour <= 21
    _, seas_db, seas_label = get_seasonal_movement_factor()

    has_refuge = nearby_refuges > 0
    hotspot_factor = min(1.0, nearby_hotspots / 8.0)

    wind_penalty = 3.0 if weather.wind_kmh >= 24.0 else (1.5 if weather.wind_kmh >= 16.0 else 0.0)
    rain_noise = 3.5 if weather.precipitation_mm >= 0.2 else 0.0
    commerce_noise = (5.5 * commerce_factor + (seas_db * (0.4 + 0.6 * commerce_factor))) if is_business_hours else 1.2 * commerce_factor
    car_flow_noise = 4.0 * ratio_major * max(0.0, traffic.multiplier - 0.95)
    mode_acoustic_adj = -2.5 if transport_mode == "carro" else (1.8 if transport_mode == "transporte_publico" else 0.0)

    base_noise = 46.5 + 26.0 * ratio_major + 9.0 * hotspot_factor + wind_penalty + rain_noise + commerce_noise + car_flow_noise + mode_acoustic_adj
    noise_db = round(
        max(42.0, min(92.0, base_noise * (0.86 + 0.14 * traffic.multiplier) - (4.5 if has_refuge else 0.0) + min(18.0, ov_noise_add))),
        1,
    )

    aqi_bump = 0.06 if (weather.us_aqi > 75 and ratio_major > 0.25) else 0.0
    commerce_crowd_add = (0.18 * commerce_factor) if is_business_hours else (0.05 * commerce_factor)
    raw_crowd = (0.16 + 0.48 * ratio_major + 0.24 * hotspot_factor + aqi_bump + commerce_crowd_add) * traffic.multiplier
    crowd_index = round(max(0.08, min(0.98, raw_crowd - (0.06 if has_refuge else 0.0) + min(0.36, ov_crowd_add))), 2)

    if not weather.is_day:
        glare_index = round(max(0.10, min(92.0 / 100.0, 0.15 + 0.45 * ratio_major + 0.15 * hotspot_factor + min(0.28, ov_glare_add))), 2)
    else:
        sun_factor = max(0.25, 1.0 - (weather.cloud_cover_pct / 130.0))
        uv_boost = min(0.32, weather.uv_index * 0.035)
        shade_relief = min(0.22, nearby_refuges * 0.06)
        raw_glare = (0.20 + 0.36 * ratio_major) * sun_factor + uv_boost - shade_relief + min(0.28, ov_glare_add)
        glare_index = round(max(0.10, min(0.96, raw_glare)), 2)

    noise_norm = max(0.0, min(1.0, (noise_db - 42.0) / 44.0))
    penalty = 0.42 * noise_norm + 0.34 * crowd_index + 0.24 * glare_index
    bonus = min(0.14, nearby_refuges * 0.04)
    raw_score = (1.0 - penalty + bonus) * 100.0 - min(28.0, ov_score_penalty) + min(10.0, help_score_bonus)
    comfort_score = int(round(max(12.0, min(97.0, raw_score))))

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
        reasons.append("cruza alguns trechos de avenidas")
    if nearby_refuges > 0:
        plural = "lugar de pausa" if nearby_refuges == 1 else "lugares de pausa"
        reasons.append(f"tem {nearby_refuges} {plural} por perto")
    if commerce_factor >= 0.25 and is_business_hours:
        reasons.append("cruza área de comércio ou mercado mais movimentada")
    if seas_label and is_business_hours and (commerce_factor >= 0.2 or ratio_major >= 0.35):
        reasons.append(f"considera {seas_label}")
    if nearby_hotspots >= 5:
        reasons.append(f"passa por {nearby_hotspots} cruzamentos ou paradas")
    if personal_overloads:
        reasons.append(f"passa perto de espaço marcado como sobrecarga ({personal_overloads[0]})")
    if personal_helps:
        reasons.append(f"passa perto do seu espaço de apoio ({personal_helps[0]})")

    dist_km = round(distance_m / 1000.0, 2)
    return RouteEvaluation(
        candidate=candidate,
        duration_min=duration_min,
        duration_text=format_duration_pt(duration_min),
        distance_km=dist_km,
        distance_text=format_km_pt(dist_km),
        comfort_score=comfort_score,
        comfort_label=comfort_badge_pt(comfort_score),
        noise_label=noise_label_pt(noise_db),
        traffic_label=traffic_label_pt(crowd_index),
        glare_label=glare_label_pt(glare_index, weather.is_day),
        nearby_refuges=nearby_refuges,
        nearby_hotspots=nearby_hotspots,
        major_road_pct=int(round(ratio_major * 100)),
        short_reason=", ".join(reasons).capitalize() + ".",
        timeline=build_route_timeline(osrm_route, traffic),
        personal_overloads=tuple(personal_overloads),
        personal_helps=tuple(personal_helps),
    )


def explain_recommendation(
    chosen: RouteEvaluation,
    all_evals: List[RouteEvaluation],
    weather: RealtimeWeather,
    traffic: TrafficContext,
    transport_mode: str = "caminhada",
) -> str:
    """Gera uma explicação curta, acolhedora e inclusiva de por que a rota foi escolhida."""
    others = [e for e in all_evals if e.candidate.route_id != chosen.candidate.route_id]
    parts: List[str] = []

    if others:
        busiest = min(others, key=lambda e: e.comfort_score)
        diff_score = chosen.comfort_score - busiest.comfort_score
        diff_min = chosen.duration_min - busiest.duration_min
        if diff_score >= 4:
            if diff_min > 0:
                parts.append(
                    f"Este caminho traz mais tranquilidade (+{diff_score} pontos de conforto) "
                    f"levando cerca de {diff_min} min a mais."
                )
            else:
                parts.append(
                    f"É mais tranquilo (+{diff_score} pontos de conforto) sem exigir uma volta longa."
                )
        else:
            parts.append("É a opção mais equilibrada entre calma, distância e previsibilidade agora.")
    else:
        parts.append("É o trajeto mais equilibrado encontrado neste momento.")

    if chosen.personal_overloads:
        parts.insert(0, f"Atenção: este trajeto passa perto de {chosen.personal_overloads[0]}, marcado por você como sobrecarga.")
    else:
        avoided_ov = [name for e in others for name in getattr(e, "personal_overloads", ())]
        if avoided_ov:
            parts.insert(0, f"Evitamos {avoided_ov[0]}, marcado por você como sobrecarga.")
    if chosen.personal_helps:
        parts.append(f"Passa perto do seu espaço de apoio: {chosen.personal_helps[0]}.")

    if chosen.nearby_refuges > 0:
        word = "lugar para descansar" if chosen.nearby_refuges == 1 else "lugares para descansar"
        parts.append(f"Você terá {chosen.nearby_refuges} {word} por perto, se precisar.")

    if weather.is_day and weather.uv_index >= 6.0:
        parts.append("Como o sol está forte, demos preferência a trechos menos expostos.")
    elif weather.precipitation_mm >= 0.2:
        parts.append("Com chuva agora, evitamos vias onde o trânsito fica mais barulhento.")
    elif traffic.level == "intenso":
        parts.append("Neste horário de pico, fugimos das avenidas mais carregadas.")

    if transport_mode == "transporte_publico":
        parts.append("No ônibus ou metrô, fones com redução de ruído ajudam nas paradas e estações.")
    elif transport_mode == "corrida":
        parts.append("Para corrida, leve água e prefira os trechos mais sombreados.")
    elif transport_mode == "bicicleta":
        parts.append("De bicicleta, fique atento aos cruzamentos sinalizados no mapa.")
    return " ".join(parts[:3])


def build_mascot_message(
    chosen: RouteEvaluation,
    weather: RealtimeWeather,
    traffic: TrafficContext,
    refuges_count: int,
) -> str:
    """Cria a fala acolhedora da mascote Lumi conforme as condições reais do momento."""
    if weather.precipitation_mm >= 0.2:
        return (
            f"Oi! Eu sou a Lumi 🌿 Está chovendo agora ({weather.temperature_c:.0f}°C). "
            f"Escolhi o {chosen.candidate.name} para evitar avenidas barulhentas. Vá sem pressa!"
        )
    if weather.is_day and weather.uv_index >= 6.0:
        return (
            f"Oi! Eu sou a Lumi 🌿 O sol está forte hoje (UV {weather.uv_index:.0f}). "
            f"Priorizei um caminho mais suave para seus olhos. Leve água e vá no seu ritmo!"
        )
    if traffic.level == "intenso":
        return (
            f"Oi! Eu sou a Lumi 🌿 O trânsito está intenso agora ({weather.local_time_str}). "
            f"O {chosen.candidate.name} desvia das vias mais agitadas. Se precisar, abra a aba Pausas!"
        )
    if refuges_count > 0:
        return (
            f"Oi! Eu sou a Lumi 🌿 Separei o {chosen.candidate.name} ({chosen.duration_text}) "
            f"com {refuges_count} pontos de descanso por perto. Bom caminho!"
        )
    return (
        f"Oi! Eu sou a Lumi 🌿 O {chosen.candidate.name} ({chosen.duration_text}) é o mais equilibrado agora. "
        f"Você pode conferir cada rua antes de sair na aba Passo a passo!"
    )
