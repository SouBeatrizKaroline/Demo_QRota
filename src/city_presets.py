"""Sugestões pré-mapeadas de locais calmos/sobrecarga por cidade e micro check-ins sensoriais ao vivo.

Combina um catálogo inicial curado para as cidades dos trajetos prontos (Recife,
São Paulo e Rio de Janeiro) com relatos comunitários anônimos de 1 toque (lotação,
barulho, temperatura e luz) com decaimento temporal (TTL) para manter a fidedignidade.
"""

from __future__ import annotations

import json
import math
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

_CHECKINS_FILE = Path(__file__).resolve().parent.parent / "data" / "community_checkins.json"

# Opções de 1 toque (baixa carga cognitiva) para o micro check-in estilo Google Maps
CHECKIN_CROWD_OPTIONS: Dict[str, Tuple[str, int]] = {
    "tranquilo": ("Tranquilo / vazio", 6),
    "moderado": ("Movimento moderado", 0),
    "cheio": ("Cheio / lotado", -10),
}

CHECKIN_TRANSIT_CROWD_OPTIONS: Dict[str, Tuple[str, int]] = {
    "tranquilo": ("Assentos livres", 6),
    "moderado": ("Em pé tranquilo", -2),
    "cheio": ("Lotado", -12),
}

CHECKIN_NOISE_OPTIONS: Dict[str, Tuple[str, int]] = {
    "silencioso": ("Silencioso", 6),
    "normal": ("Som normal", 0),
    "barulhento": ("Barulhento", -10),
}

CHECKIN_TEMP_OPTIONS: Dict[str, Tuple[str, int]] = {
    "frio": ("Fresco / frio", 2),
    "agradavel": ("Agradável", 4),
    "quente": ("Quente / abafado", -6),
}

CHECKIN_LIGHT_OPTIONS: Dict[str, Tuple[str, int]] = {
    "suave": ("Luz suave", 3),
    "normal": ("Luz normal", 0),
    "forte": ("Luz forte / ofuscante", -6),
}

# Catálogo inicial curado para reduzir o "efeito tela em branco" nas cidades dos trajetos prontos
CITY_SENSORY_SUGGESTIONS: List[Dict[str, Any]] = [
    # --- RECIFE ---
    {
        "id": "rec-jaqueira",
        "city": "Recife",
        "name": "Parque da Jaqueira",
        "kind": "ajuda",
        "lat": -8.0369,
        "lon": -34.9046,
        "reasons": ["🌳 Boa sombra / arborizado", "🪑 Bancos para sentar", "🤫 Ambiente silencioso"],
        "peak_hours": "Mais tranquilo de manhã cedo e no início da tarde",
        "tip": "Áreas internas perto das árvores têm menos som de avenida e bons bancos para pausa.",
    },
    {
        "id": "rec-casa-forte",
        "city": "Recife",
        "name": "Praça de Casa Forte",
        "kind": "ajuda",
        "lat": -8.0342,
        "lon": -34.9195,
        "reasons": ["🌳 Boa sombra / arborizado", "📚 Espaço calmo e previsível", "🪑 Bancos para sentar"],
        "peak_hours": "Mais calma em dias úteis fora do fim de tarde",
        "tip": "Jardim projetado por Burle Marx com lagos e áreas sombreadas ideais para desacelerar.",
    },
    {
        "id": "rec-bib-publica",
        "city": "Recife",
        "name": "Biblioteca Pública do Estado de Pernambuco",
        "kind": "ajuda",
        "lat": -8.0537,
        "lon": -34.8832,
        "reasons": ["🤫 Ambiente silencioso", "❄️ Climatizado / fresco", "📚 Espaço calmo e previsível"],
        "peak_hours": "Horário comercial (seg–sex)",
        "tip": "Ótimo refúgio fechado no centro para fugir do calor, da claridade e do barulho urbano.",
    },
    {
        "id": "rec-parque-13-maio",
        "city": "Recife",
        "name": "Parque 13 de Maio (área interna)",
        "kind": "ajuda",
        "lat": -8.0578,
        "lon": -34.8825,
        "reasons": ["🌳 Boa sombra / arborizado", "🪑 Bancos para sentar"],
        "peak_hours": "Mais calmo pela manhã",
        "tip": "Prefira os caminhos centrais afastados da Rua do Hospício para reduzir o ruído de ônibus.",
    },
    {
        "id": "rec-boa-vista",
        "city": "Recife",
        "name": "Av. Conde da Boa Vista (corredor de ônibus)",
        "kind": "sobrecarga",
        "lat": -8.0604,
        "lon": -34.8868,
        "reasons": ["🔊 Barulho forte / trânsito", "👥 Muita gente / aglomeração", "☀️ Luz ou sol muito intenso"],
        "peak_hours": "Pico sensorial: 7h–9h e 16h30–19h",
        "tip": "Trecho com muitos ônibus, buzinas e fluxo comercial intenso; prefira ruas paralelas internas.",
    },
    {
        "id": "rec-ti-joana",
        "city": "Recife",
        "name": "Terminal Integrado Joana Bezerra",
        "kind": "sobrecarga",
        "lat": -8.0736,
        "lon": -34.8950,
        "reasons": ["👥 Muita gente / aglomeração", "🔊 Barulho forte / trânsito", "⏱️ Fila ou espera imprevisível"],
        "peak_hours": "Pico sensorial: 6h30–9h e 17h–19h30",
        "tip": "Alta densidade de pessoas e avisos sonoros; fones abafadores ajudam bastante na travessia.",
    },
    {
        "id": "rec-dantas-barreto",
        "city": "Recife",
        "name": "Av. Dantas Barreto / Entorno do Camelódromo",
        "kind": "sobrecarga",
        "lat": -8.0653,
        "lon": -34.8805,
        "reasons": ["🔊 Barulho forte / trânsito", "👥 Muita gente / aglomeração", "👃 Cheiro forte"],
        "peak_hours": "Pico sensorial: 9h–18h (dias úteis e sábado)",
        "tip": "Comércio de rua muito adensado e estímulos visuais simultâneos.",
    },
    # --- SÃO PAULO ---
    {
        "id": "sp-ibirapuera-japones",
        "city": "São Paulo",
        "name": "Parque Ibirapuera (Pavilhão Japonês / bosques)",
        "kind": "ajuda",
        "lat": -23.5874,
        "lon": -46.6576,
        "reasons": ["🌳 Boa sombra / arborizado", "🪑 Bancos para sentar", "🤫 Ambiente silencioso"],
        "peak_hours": "Mais tranquilo de terça a sexta pela manhã",
        "tip": "Os bosques afastados da marquise oferecem ótimo isolamento acústico natural.",
    },
    {
        "id": "sp-trianon",
        "city": "São Paulo",
        "name": "Parque Tenente Siqueira Campos (Trianon)",
        "kind": "ajuda",
        "lat": -23.5621,
        "lon": -46.6573,
        "reasons": ["🌳 Boa sombra / arborizado", "🪑 Bancos para sentar"],
        "peak_hours": "Manhãs e início da tarde",
        "tip": "Refúgio verde imediato atravessando a Av. Paulista, com copa densa que reduz o ofuscamento.",
    },
    {
        "id": "sp-ims-paulista",
        "city": "São Paulo",
        "name": "IMS Paulista (Biblioteca e áreas internas)",
        "kind": "ajuda",
        "lat": -23.5558,
        "lon": -46.6621,
        "reasons": ["🤫 Ambiente silencioso", "❄️ Climatizado / fresco", "📚 Espaço calmo e previsível"],
        "peak_hours": "Terça a domingo (10h–20h)",
        "tip": "Espaço cultural com iluminação controlada, banheiros acessíveis e ritmo calmo.",
    },
    {
        "id": "sp-paulista-consolacao",
        "city": "São Paulo",
        "name": "Cruzamento Av. Paulista × Consolação",
        "kind": "sobrecarga",
        "lat": -23.5566,
        "lon": -46.6606,
        "reasons": ["🔊 Barulho forte / trânsito", "👥 Muita gente / aglomeração", "🚧 Obra ou sirenes frequentes"],
        "peak_hours": "Pico sensorial: 8h–10h e 17h30–20h",
        "tip": "Fluxo intenso de carros, sirenes e travessia longa; prefira a Alameda Santos como paralela.",
    },
    {
        "id": "sp-estacao-se",
        "city": "São Paulo",
        "name": "Entorno da Estação Sé",
        "kind": "sobrecarga",
        "lat": -23.5503,
        "lon": -46.6339,
        "reasons": ["👥 Muita gente / aglomeração", "🔊 Barulho forte / trânsito", "⏱️ Fila ou espera imprevisível"],
        "peak_hours": "Pico sensorial: 7h–9h30 e 17h–19h30",
        "tip": "Baldeação de altíssimo movimento e eco sonoro forte nas plataformas.",
    },
    # --- RIO DE JANEIRO ---
    {
        "id": "rj-flamengo-jardins",
        "city": "Rio de Janeiro",
        "name": "Parque do Flamengo (trecho arborizado)",
        "kind": "ajuda",
        "lat": -22.9287,
        "lon": -43.1720,
        "reasons": ["🌳 Boa sombra / arborizado", "🪑 Bancos para sentar", "📚 Espaço calmo e previsível"],
        "peak_hours": "Manhãs de dias úteis",
        "tip": "Passeios largos com brisa e sombra; evite ficar colado às pistas expressas.",
    },
    {
        "id": "rj-real-gabinete",
        "city": "Rio de Janeiro",
        "name": "Real Gabinete Português de Leitura / Bibliotecas do Centro",
        "kind": "ajuda",
        "lat": -22.9054,
        "lon": -43.1822,
        "reasons": ["🤫 Ambiente silencioso", "📚 Espaço calmo e previsível", "❄️ Climatizado / fresco"],
        "peak_hours": "Dias úteis em horário comercial",
        "tip": "Ambiente de silêncio preservado a poucos passos do centro movimentado.",
    },
    {
        "id": "rj-campo-santana",
        "city": "Rio de Janeiro",
        "name": "Campo de Santana (trilhas internas)",
        "kind": "ajuda",
        "lat": -22.9069,
        "lon": -43.1886,
        "reasons": ["🌳 Boa sombra / arborizado", "🪑 Bancos para sentar"],
        "peak_hours": "Manhã e começo da tarde",
        "tip": "Área verde ampla que amortece o som da Av. Presidente Vargas.",
    },
    {
        "id": "rj-central-brasil",
        "city": "Rio de Janeiro",
        "name": "Entorno da Central do Brasil / Pres. Vargas",
        "kind": "sobrecarga",
        "lat": -22.9035,
        "lon": -43.1912,
        "reasons": ["👥 Muita gente / aglomeração", "🔊 Barulho forte / trânsito", "⏱️ Fila ou espera imprevisível"],
        "peak_hours": "Pico sensorial: 6h30–9h30 e 16h30–19h30",
        "tip": "Grande fluxo de trens, ônibus e avisos sonoros simultâneos.",
    },
    {
        "id": "rj-uruguaiana",
        "city": "Rio de Janeiro",
        "name": "Rua Uruguaiana / Saara",
        "kind": "sobrecarga",
        "lat": -22.9033,
        "lon": -43.1816,
        "reasons": ["👥 Muita gente / aglomeração", "🔊 Barulho forte / trânsito", "☀️ Luz ou sol muito intenso"],
        "peak_hours": "Pico sensorial: 10h–17h30",
        "tip": "Corredor comercial estreito com som alto de lojas e grande circulação a pé.",
    },
]


def _haversine_km(a: Tuple[float, float], b: Tuple[float, float]) -> float:
    r = 6371.0
    lat1, lon1 = math.radians(a[0]), math.radians(a[1])
    lat2, lon2 = math.radians(b[0]), math.radians(b[1])
    dlat = lat2 - lat1
    dlon = lon2 - lon1
    h = math.sin(dlat / 2.0) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2.0) ** 2
    return 2.0 * r * math.asin(min(1.0, math.sqrt(h)))


def list_supported_cities() -> List[str]:
    seen: List[str] = []
    for item in CITY_SENSORY_SUGGESTIONS:
        c = str(item["city"])
        if c not in seen:
            seen.append(c)
    return seen


def detect_nearest_city(point: Tuple[float, float], max_km: float = 35.0) -> Optional[str]:
    """Detecta a cidade curada mais próxima de uma coordenada (ou None se fora do raio)."""
    best_city: Optional[str] = None
    best_dist = float("inf")
    for item in CITY_SENSORY_SUGGESTIONS:
        d = _haversine_km(point, (float(item["lat"]), float(item["lon"])))
        if d < best_dist:
            best_dist = d
            best_city = str(item["city"])
    return best_city if best_dist <= max_km else None


def get_city_suggestions(
    origin: Optional[Tuple[float, float]] = None,
    city_filter: Optional[str] = None,
    kind_filter: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """Retorna sugestões pré-mapeadas filtradas por cidade (ou detectada pela origem) e tipo."""
    target_city = city_filter
    if not target_city and origin is not None:
        target_city = detect_nearest_city(origin)

    results: List[Dict[str, Any]] = []
    for item in CITY_SENSORY_SUGGESTIONS:
        if target_city and target_city != "Todas" and item["city"] != target_city:
            continue
        if kind_filter in ("ajuda", "sobrecarga") and item["kind"] != kind_filter:
            continue
        results.append(dict(item))
    return results


# ---------------------------------------------------------------------------
# Micro check-ins sensoriais comunitários anônimos (com decaimento temporal)
# ---------------------------------------------------------------------------

def _load_raw_checkins(storage_path: Optional[Path] = None) -> List[Dict[str, Any]]:
    path = storage_path or _CHECKINS_FILE
    if not path.exists():
        return []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else []
    except Exception:
        return []


def _save_raw_checkins(items: List[Dict[str, Any]], storage_path: Optional[Path] = None) -> None:
    path = storage_path or _CHECKINS_FILE
    path.parent.mkdir(parents=True, exist_ok=True)
    # Mantém apenas os 400 relatos mais recentes para arquivo leve
    trimmed = items[:400]
    path.write_text(json.dumps(trimmed, ensure_ascii=False, indent=2), encoding="utf-8")


def record_sensory_checkin(
    place_id: str,
    place_name: str,
    crowd: str,
    noise: str,
    temp: str,
    light: Optional[str] = None,
    transport_mode: str = "caminhada",
    lat: Optional[float] = None,
    lon: Optional[float] = None,
    storage_path: Optional[Path] = None,
    now: Optional[datetime] = None,
) -> Dict[str, Any]:
    """Salva um micro check-in sensorial anônimo (estilo Google Maps) com timestamp UTC."""
    ts = now or datetime.now(timezone.utc)
    entry: Dict[str, Any] = {
        "id": uuid.uuid4().hex[:10],
        "place_id": str(place_id).strip()[:80],
        "place_name": str(place_name).strip()[:120],
        "crowd": crowd if crowd in CHECKIN_CROWD_OPTIONS else "moderado",
        "noise": noise if noise in CHECKIN_NOISE_OPTIONS else "normal",
        "temp": temp if temp in CHECKIN_TEMP_OPTIONS else "agradavel",
        "light": light if (light in CHECKIN_LIGHT_OPTIONS) else "",
        "transport_mode": str(transport_mode or "caminhada"),
        "created_at": ts.isoformat(),
    }
    if lat is not None and lon is not None:
        entry["lat"] = float(lat)
        entry["lon"] = float(lon)

    items = _load_raw_checkins(storage_path=storage_path)
    items.insert(0, entry)
    _save_raw_checkins(items, storage_path=storage_path)
    return entry


def _format_freshness_pt(age_minutes: float) -> str:
    mins = int(round(max(0.0, age_minutes)))
    if mins <= 1:
        return "agora"
    if mins < 60:
        return f"há {mins} min"
    hours = mins // 60
    rem = mins % 60
    if rem == 0:
        return f"há {hours}h"
    return f"há {hours}h {rem}min"


def summarize_place_checkins(
    place_id: str,
    storage_path: Optional[Path] = None,
    now: Optional[datetime] = None,
    ttl_minutes: int = 180,
) -> Optional[Dict[str, Any]]:
    """Agrega relatos recentes (até ttl_minutes) com maior peso para os últimos 60 min."""
    ref_now = now or datetime.now(timezone.utc)
    cutoff = ref_now - timedelta(minutes=ttl_minutes)
    items = _load_raw_checkins(storage_path=storage_path)

    recent: List[Tuple[Dict[str, Any], float, float]] = []
    for it in items:
        if it.get("place_id") != place_id:
            continue
        try:
            ts = datetime.fromisoformat(str(it.get("created_at", "")))
            if ts.tzinfo is None:
                ts = ts.replace(tzinfo=timezone.utc)
        except Exception:
            continue
        if ts < cutoff:
            continue
        age_min = max(0.0, (ref_now - ts).total_seconds() / 60.0)
        # Peso 1.0 até 60 min, decaimento linear até 0.25 em ttl_minutes
        if age_min <= 60.0:
            weight = 1.0
        else:
            frac = min(1.0, (age_min - 60.0) / max(1.0, float(ttl_minutes - 60)))
            weight = max(0.25, 1.0 - 0.75 * frac)
        recent.append((it, age_min, weight))

    if not recent:
        return None

    def _weighted_mode(field: str, allowed: Dict[str, Tuple[str, int]]) -> str:
        scores: Dict[str, float] = {}
        for it, _, w in recent:
            val = str(it.get(field, ""))
            if val in allowed:
                scores[val] = scores.get(val, 0.0) + w
        if not scores:
            return next(iter(allowed.keys()))
        return max(scores.items(), key=lambda kv: kv[1])[0]

    is_transit = any(it.get("transport_mode") == "onibus" for it, _, _ in recent)
    crowd_map = CHECKIN_TRANSIT_CROWD_OPTIONS if is_transit else CHECKIN_CROWD_OPTIONS
    top_crowd = _weighted_mode("crowd", crowd_map)
    top_noise = _weighted_mode("noise", CHECKIN_NOISE_OPTIONS)
    top_temp = _weighted_mode("temp", CHECKIN_TEMP_OPTIONS)
    has_light = any(it.get("light") in CHECKIN_LIGHT_OPTIONS for it, _, _ in recent)
    top_light = _weighted_mode("light", CHECKIN_LIGHT_OPTIONS) if has_light else ""

    # Calcula delta de conforto ponderado pela recência
    total_w = sum(w for _, _, w in recent) or 1.0
    weighted_delta = 0.0
    for it, _, w in recent:
        d = (
            crowd_map.get(str(it.get("crowd")), ("", 0))[1]
            + CHECKIN_NOISE_OPTIONS.get(str(it.get("noise")), ("", 0))[1]
            + CHECKIN_TEMP_OPTIONS.get(str(it.get("temp")), ("", 0))[1]
            + CHECKIN_LIGHT_OPTIONS.get(str(it.get("light")), ("", 0))[1]
        )
        weighted_delta += d * w
    comfort_delta = int(round(max(-18.0, min(10.0, weighted_delta / total_w))))

    newest_age = min(age for _, age, _ in recent)
    count = len(recent)
    freshness = _format_freshness_pt(newest_age)
    count_lbl = "1 relato" if count == 1 else f"{count} relatos"

    chips = [
        crowd_map[top_crowd][0],
        CHECKIN_NOISE_OPTIONS[top_noise][0],
        CHECKIN_TEMP_OPTIONS[top_temp][0],
    ]
    if top_light:
        chips.append(CHECKIN_LIGHT_OPTIONS[top_light][0])

    if comfort_delta <= -8:
        status_tone = "sobrecarga"
        status_label = "Estímulo alto agora"
    elif comfort_delta >= 4:
        status_tone = "calmo"
        status_label = "Tranquilo agora"
    else:
        status_tone = "moderado"
        status_label = "Moderado agora"

    return {
        "place_id": place_id,
        "count": count,
        "count_label": count_lbl,
        "freshness": freshness,
        "status_tone": status_tone,
        "status_label": status_label,
        "chips": chips,
        "comfort_delta": comfort_delta,
        "summary_line": f"{status_label} • {' • '.join(chips[:3])} ({count_lbl}, {freshness})",
    }


def get_all_live_checkins(
    storage_path: Optional[Path] = None,
    now: Optional[datetime] = None,
    ttl_minutes: int = 180,
) -> Dict[str, Dict[str, Any]]:
    """Retorna um mapa {place_id: resumo_ao_vivo} para todos os locais com relatos válidos."""
    items = _load_raw_checkins(storage_path=storage_path)
    place_ids = sorted({str(it.get("place_id", "")) for it in items if it.get("place_id")})
    out: Dict[str, Dict[str, Any]] = {}
    for pid in place_ids:
        summary = summarize_place_checkins(pid, storage_path=storage_path, now=now, ttl_minutes=ttl_minutes)
        if summary:
            out[pid] = summary
    return out
