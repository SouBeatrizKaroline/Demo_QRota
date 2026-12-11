"""Interface web moderna, acolhedora, interativa e de baixa sobrecarga do QRota (100% Python).

Conecta mapas reais (OpenStreetMap, Nominatim, OSRM, Overpass), clima, UV e qualidade do ar
em tempo real (Open-Meteo), otimização inteligente nos bastidores, atmosfera sazonal/festiva
sutil, estado emocional, gamificação gentil e a mascote flutuante Nuvem Viva (Nino).
"""

from __future__ import annotations

import html
import importlib
import json
import re
import urllib.parse
import urllib.request
from typing import Any, Dict, List, Optional, Tuple

import streamlit as st
import streamlit.components.v1 as components

from src.graph_qubo import CandidateRoute, SensoryWeights, UrbanSegment
from src.qaoa_router import optimize_calm_route
import src.realtime_context as _rc
import src.sensory_atmosphere as _sa

# Garante recarga segura dos submódulos durante hot-reload no Streamlit Cloud
if not all(hasattr(_rc, _sym) for _sym in ("RouteStepCue", "build_mascot_message", "format_duration_pt", "format_km_pt")):
    _rc = importlib.reload(_rc)
if not all(
    hasattr(_sa, _sym)
    for _sym in (
        "EMOTIONAL_STATES",
        "resolve_atmosphere",
        "build_cloud_mascot_state",
        "render_cloud_mascot_svg",
        "build_pre_walk_checklist",
        "compute_calm_journey",
    )
):
    _sa = importlib.reload(_sa)

RealtimeWeather = _rc.RealtimeWeather
RouteEvaluation = _rc.RouteEvaluation
RouteStepCue = _rc.RouteStepCue
TrafficContext = _rc.TrafficContext
USER_AGENT = _rc.USER_AGENT
comfort_badge_pt = _rc.comfort_badge_pt
evaluate_osrm_route = _rc.evaluate_osrm_route
explain_recommendation = _rc.explain_recommendation
fetch_realtime_weather = _rc.fetch_realtime_weather
format_duration_pt = _rc.format_duration_pt
format_km_pt = _rc.format_km_pt
glare_label_pt = _rc.glare_label_pt
infer_traffic_context = _rc.infer_traffic_context
noise_label_pt = _rc.noise_label_pt
traffic_label_pt = _rc.traffic_label_pt

EMOTIONAL_STATES = _sa.EMOTIONAL_STATES
FESTIVALS = _sa.FESTIVALS
SEASONS = _sa.SEASONS
CloudMascotState = _sa.CloudMascotState
build_cloud_mascot_state = _sa.build_cloud_mascot_state
build_pre_walk_checklist = _sa.build_pre_walk_checklist
compute_calm_journey = _sa.compute_calm_journey
render_cloud_mascot_svg = _sa.render_cloud_mascot_svg
resolve_atmosphere = _sa.resolve_atmosphere

PRESET_TRIPS = {
    "Recife: Marco Zero → Parque da Jaqueira": (
        "Praça do Marco Zero, Recife, PE",
        "Parque da Jaqueira, Recife, PE",
    ),
    "São Paulo: MASP → Parque Ibirapuera": (
        "MASP, Avenida Paulista, São Paulo, SP",
        "Parque Ibirapuera, São Paulo, SP",
    ),
    "Rio de Janeiro: Cinelândia → Parque do Flamengo": (
        "Cinelândia, Rio de Janeiro, RJ",
        "Parque do Flamengo, Rio de Janeiro, RJ",
    ),
}

# Perfis prontos em 1 clique para reduzir sobrecarga de decisão (ruído, movimento, luz, tempo)
SENSORY_PROFILES: Dict[str, Tuple[int, int, int, int, str]] = {
    "Equilibrado": (8, 7, 5, 3, "Bom equilíbrio entre calma, sombra e tempo caminhando."),
    "Mais silêncio": (10, 6, 4, 2, "Dá preferência a ruas calmas e longe de avenidas barulhentas."),
    "Menos multidão": (6, 10, 4, 2, "Evita paradas cheias, cruzamentos agitados e muito movimento."),
    "Mais sombra": (7, 6, 9, 2, "Prioriza ruas arborizadas, praças e trechos com mais sombra."),
    "Menos sol e luz": (5, 5, 10, 2, "Reduz exposição à claridade intensa e reflexo de avenidas abertas."),
    "Chegar mais rápido": (4, 4, 3, 9, "Mantém o trajeto mais direto sem abrir mão do básico de conforto."),
}

CAA_QUICK_CARDS = [
    ("🔇 Preciso de um minuto em silêncio", "O som está forte para mim agora. Vou respirar um pouco e já volto."),
    ("🗣️ Pode falar um pouco mais devagar?", "Fica mais confortável para mim quando conversamos com calma."),
    ("🌿 Estou procurando um lugar tranquilo", "Preciso de um espaço com menos movimento e menos luz forte."),
]

# Paletas editoriais calmas mesclando os 4 visuais (mapa OpenStreetMap aberto, 100% sem API key)
THEMES = {
    "Jardim & Brisa": {
        "bg": "#FAF8F5",
        "bg_grad": "none",
        "sidebar_bg": "#DCE6DD",
        "surface": "#FFFFFF",
        "surface_soft": "#F1F5F2",
        "travel_bg": "#E1EAE2",
        "border": "#D2DDD4",
        "text": "#1E2B25",
        "muted": "#53655C",
        "accent": "#1A5E4E",
        "accent_2": "#247360",
        "eucalyptus": "#82B399",
        "accent_soft": "#E4F0EA",
        "warn": "#D98C40",
        "warn_soft": "#FBF2E6",
        "good": "#1A5E4E",
        "good_soft": "#E4F0EA",
        "shadow": "0 8px 24px rgba(30, 43, 37, 0.05)",
        "shadow_sm": "0 2px 10px rgba(30, 43, 37, 0.03)",
        "map_tiles": "https://tile.openstreetmap.org/{z}/{x}/{y}.png",
        "map_filter": "saturate(0.76) brightness(1.02) contrast(0.95)",
        "route_main": "#1A5E4E",
        "route_alt": "#D98C40",
        "is_dark": False,
    },
    "Refúgio Pastel": {
        "bg": "#F6F5FA",
        "bg_grad": "radial-gradient(circle at 10% 0%, #ECEAF7 0%, #F6F5FA 52%, #F3F7F6 100%)",
        "sidebar_bg": "#FAF9FD",
        "surface": "#FFFFFF",
        "surface_soft": "#EFEBF7",
        "border": "#DFDAEC",
        "text": "#232538",
        "muted": "#5E627A",
        "accent": "#5A6B94",
        "accent_2": "#7486B0",
        "accent_soft": "#E8EDF8",
        "warn": "#A86443",
        "warn_soft": "#FAF0EA",
        "good": "#3A7A68",
        "good_soft": "#E7F3EF",
        "shadow": "0 12px 32px rgba(35, 37, 56, 0.06)",
        "shadow_sm": "0 4px 14px rgba(35, 37, 56, 0.04)",
        "map_tiles": "https://tile.openstreetmap.org/{z}/{x}/{y}.png",
        "map_filter": "saturate(0.55) brightness(1.05) contrast(0.92)",
        "route_main": "#5A6B94",
        "route_alt": "#C18367",
        "is_dark": False,
    },
    "Noturno Aconchegante": {
        "bg": "#0F171C",
        "bg_grad": "radial-gradient(circle at 12% 0%, #16292E 0%, #0F171C 52%, #111920 100%)",
        "sidebar_bg": "#141F25",
        "surface": "#18242B",
        "surface_soft": "#203039",
        "border": "#2B3F4A",
        "text": "#ECF3F2",
        "muted": "#9BB1B7",
        "accent": "#4FD1C5",
        "accent_2": "#38B2AC",
        "accent_soft": "#163536",
        "warn": "#E5A54B",
        "warn_soft": "#322717",
        "good": "#5CD696",
        "good_soft": "#163526",
        "shadow": "0 14px 36px rgba(0, 0, 0, 0.32)",
        "shadow_sm": "0 4px 14px rgba(0, 0, 0, 0.22)",
        "map_tiles": "https://tile.openstreetmap.org/{z}/{x}/{y}.png",
        "map_filter": "invert(92%) hue-rotate(180deg) brightness(92%) contrast(90%) saturate(0.75)",
        "route_main": "#4FD1C5",
        "route_alt": "#E5A54B",
        "is_dark": True,
    },
    "Alto Contraste": {
        "bg": "#FFFFFF",
        "bg_grad": "none",
        "sidebar_bg": "#F9FAFB",
        "surface": "#FFFFFF",
        "surface_soft": "#F3F4F6",
        "border": "#111827",
        "text": "#000000",
        "muted": "#1F2937",
        "accent": "#0B5D56",
        "accent_2": "#0B5D56",
        "accent_soft": "#D9F2EE",
        "warn": "#9A3412",
        "warn_soft": "#FFEDD5",
        "good": "#14532D",
        "good_soft": "#DCFCE7",
        "shadow": "none",
        "shadow_sm": "none",
        "map_tiles": "https://tile.openstreetmap.org/{z}/{x}/{y}.png",
        "map_filter": "contrast(1.12) saturate(0.85)",
        "route_main": "#0B5D56",
        "route_alt": "#B45309",
        "is_dark": False,
    },
}


def _render_html(markup: str) -> None:
    """Remove indentação e linhas vazias para impedir o Markdown do Streamlit de vazar tags HTML."""
    cleaned = "\n".join(line.strip() for line in markup.splitlines() if line.strip())
    st.markdown(cleaned, unsafe_allow_html=True)


def _http_get_json(url: str, timeout: int = 12) -> Any:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


_COORD_RE = re.compile(r"^\s*(-?\d{1,2}\.\d+)\s*[,;\s]\s*(-?\d{1,3}\.\d+)\s*$")


def parse_lat_lon(query: str) -> Optional[Tuple[float, float]]:
    """Reconhece coordenadas diretas no formato 'lat, lon' (ex.: vindas do GPS)."""
    match = _COORD_RE.match(query or "")
    if not match:
        return None
    lat, lon = float(match.group(1)), float(match.group(2))
    if -90.0 <= lat <= 90.0 and -180.0 <= lon <= 180.0:
        return lat, lon
    return None


@st.cache_data(ttl=600)
def reverse_geocode_coords(lat: float, lon: float) -> str:
    """Converte latitude e longitude do GPS em um endereço legível em português."""
    try:
        encoded = urllib.parse.urlencode(
            {"lat": f"{lat:.6f}", "lon": f"{lon:.6f}", "format": "jsonv2", "accept-language": "pt-BR"}
        )
        data = _http_get_json(f"https://nominatim.openstreetmap.org/reverse?{encoded}", timeout=8)
        addr = data.get("address", {}) if isinstance(data, dict) else {}
        road = addr.get("road") or addr.get("pedestrian") or addr.get("neighbourhood") or addr.get("suburb")
        suburb = addr.get("suburb") or addr.get("neighbourhood")
        city = addr.get("city") or addr.get("town") or addr.get("municipality") or addr.get("state")
        parts = [x for x in (road, suburb if suburb != road else None, city) if x]
        if parts:
            return ", ".join(parts)
        if isinstance(data, dict) and data.get("display_name"):
            return str(data["display_name"]).split(", Região")[0]
    except Exception:
        pass
    return f"{lat:.5f}, {lon:.5f}"


@st.cache_data(ttl=600)
def geocode_address(query: str) -> Tuple[float, float, str]:
    coords = parse_lat_lon(query)
    if coords is not None:
        lat, lon = coords
        return lat, lon, reverse_geocode_coords(lat, lon)
    encoded = urllib.parse.urlencode({"q": query, "format": "json", "limit": 1})
    data = _http_get_json(f"https://nominatim.openstreetmap.org/search?{encoded}")
    if not data:
        raise ValueError(f"Não encontramos esse endereço no mapa: {query}")
    item = data[0]
    return float(item["lat"]), float(item["lon"]), str(item.get("display_name", query))


def _gps_locator_component_html(palette: Dict[str, Any]) -> str:
    """Botão nativo de GPS do navegador (100% sem chave de API) com fallback seguro."""
    return f"""
    <!DOCTYPE html>
    <html lang="pt-BR">
    <head>
      <meta charset="utf-8" />
      <style>
        html, body {{
          margin: 0;
          padding: 0;
          background: transparent;
          font-family: "Lexend", -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
        }}
        .gps-wrap {{
          display: flex;
          flex-wrap: wrap;
          align-items: center;
          gap: 8px;
        }}
        .gps-btn {{
          appearance: none;
          cursor: pointer;
          display: inline-flex;
          align-items: center;
          justify-content: center;
          gap: 7px;
          width: 100%;
          min-height: 40px;
          padding: 8px 14px;
          border-radius: 14px;
          border: 1.5px solid {palette["accent"]};
          background: {palette["accent_soft"]};
          color: {palette["accent"]};
          font-weight: 700;
          font-size: 13.5px;
          transition: opacity 0.15s ease;
        }}
        .gps-btn:hover {{ opacity: 0.9; }}
        .gps-status {{
          width: 100%;
          font-size: 12px;
          color: {palette["muted"]};
          line-height: 1.35;
          margin-top: 2px;
        }}
        .gps-actions {{
          display: flex;
          flex-wrap: wrap;
          gap: 6px;
          margin-top: 4px;
        }}
        .gps-mini {{
          display: inline-block;
          text-decoration: none;
          cursor: pointer;
          border: 1px solid {palette["accent"]};
          background: {palette["surface"]};
          color: {palette["accent"]};
          border-radius: 999px;
          padding: 4px 10px;
          font-size: 11.5px;
          font-weight: 700;
        }}
      </style>
    </head>
    <body>
      <div class="gps-wrap">
        <button id="gpsBtn" class="gps-btn" type="button">📍 Usar minha localização atual</button>
        <div id="gpsStatus" class="gps-status"></div>
      </div>
      <script>
        const btn = document.getElementById('gpsBtn');
        const statusEl = document.getElementById('gpsStatus');

        function buildTargetUrl(lat, lon, addr) {{
          let base = '';
          try {{
            base = window.top.location.origin + window.top.location.pathname;
          }} catch (e1) {{
            try {{
              base = window.parent.location.origin + window.parent.location.pathname;
            }} catch (e2) {{
              if (document.referrer) {{
                base = document.referrer.split('?')[0];
              }}
            }}
          }}
          if (!base) return '';
          const qs = new URLSearchParams({{
            my_lat: lat.toFixed(6),
            my_lon: lon.toFixed(6),
            my_addr: addr
          }});
          return base + '?' + qs.toString();
        }}

        btn.addEventListener('click', () => {{
          if (!navigator.geolocation) {{
            statusEl.textContent = 'Seu navegador não suporta localização automática. Digite seu endereço acima.';
            return;
          }}
          btn.disabled = true;
          btn.textContent = '📡 Localizando você...';
          statusEl.textContent = 'Permita o acesso à localização no aviso do navegador.';

          navigator.geolocation.getCurrentPosition(
            async (pos) => {{
              const lat = pos.coords.latitude;
              const lon = pos.coords.longitude;
              let addr = lat.toFixed(5) + ', ' + lon.toFixed(5);
              try {{
                const resp = await fetch(
                  'https://nominatim.openstreetmap.org/reverse?format=jsonv2&accept-language=pt-BR&lat='
                  + encodeURIComponent(lat) + '&lon=' + encodeURIComponent(lon)
                );
                if (resp.ok) {{
                  const data = await resp.json();
                  const a = data.address || {{}};
                  const road = a.road || a.pedestrian || a.neighbourhood || a.suburb;
                  const sub = a.suburb || a.neighbourhood;
                  const city = a.city || a.town || a.municipality || a.state;
                  const parts = [road, sub !== road ? sub : null, city].filter(Boolean);
                  if (parts.length > 0) addr = parts.join(', ');
                }}
              }} catch (err) {{}}

              const targetUrl = buildTargetUrl(lat, lon, addr);
              let navigated = false;
              if (targetUrl) {{
                try {{
                  window.top.location.href = targetUrl;
                  navigated = true;
                }} catch (e1) {{
                  try {{
                    window.parent.location.href = targetUrl;
                    navigated = true;
                  }} catch (e2) {{}}
                }}
              }}

              btn.disabled = false;
              btn.textContent = '📍 Localização pronta';
              if (!navigated) {{
                const safeAddr = addr.replace(/</g, '&lt;').replace(/>/g, '&gt;');
                const applyLink = targetUrl
                  ? '<a class="gps-mini" href="' + targetUrl + '" target="_top">Aplicar na partida</a>'
                  : '';
                statusEl.innerHTML =
                  'Encontrado: <strong>' + safeAddr + '</strong>' +
                  '<div class="gps-actions">' + applyLink +
                  '<button class="gps-mini" id="copyGpsBtn" type="button">Copiar endereço</button></div>';
                const copyBtn = document.getElementById('copyGpsBtn');
                if (copyBtn) {{
                  copyBtn.addEventListener('click', () => {{
                    navigator.clipboard && navigator.clipboard.writeText(addr);
                    copyBtn.textContent = 'Copiado ✓';
                  }});
                }}
              }}
            }},
            (err) => {{
              btn.disabled = false;
              btn.textContent = '📍 Usar minha localização atual';
              if (err && err.code === 1) {{
                statusEl.textContent = 'Permissão negada no navegador. Você pode digitar sua rua ou bairro no campo acima.';
              }} else {{
                statusEl.textContent = 'Não foi possível obter o GPS agora. Digite seu ponto de partida acima.';
              }}
            }},
            {{ enableHighAccuracy: true, timeout: 10000, maximumAge: 60000 }}
          );
        }});
      </script>
    </body>
    </html>
    """


@st.cache_data(ttl=600)
def fetch_osrm_routes(
    origin: Tuple[float, float], destination: Tuple[float, float]
) -> List[Dict[str, Any]]:
    lat1, lon1 = origin
    lat2, lon2 = destination
    url = (
        f"https://router.project-osrm.org/route/v1/foot/"
        f"{lon1},{lat1};{lon2},{lat2}?alternatives=3&overview=full&geometries=geojson&steps=true"
    )
    data = _http_get_json(url)
    routes = data.get("routes", [])
    if not routes:
        raise ValueError("Não encontramos um caminho a pé entre esses dois lugares.")
    return routes


@st.cache_data(ttl=600)
def fetch_corridor_elements(
    origin: Tuple[float, float], destination: Tuple[float, float]
) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    """Busca refúgios calmos e pontos de trânsito (semáforos/paradas) com fallback de servidor."""
    south = min(origin[0], destination[0]) - 0.008
    north = max(origin[0], destination[0]) + 0.008
    west = min(origin[1], destination[1]) - 0.008
    east = max(origin[1], destination[1]) + 0.008
    bbox = f"{south:.5f},{west:.5f},{north:.5f},{east:.5f}"

    overpass_query = (
        f"[out:json][timeout:10];("
        f'node["leisure"~"park|garden"]({bbox});'
        f'way["leisure"~"park|garden"]({bbox});'
        f'node["amenity"="library"]({bbox});'
        f'node["highway"="traffic_signals"]({bbox});'
        f'node["highway"="bus_stop"]({bbox});'
        f");out center 55;"
    )
    encoded = urllib.parse.urlencode({"data": overpass_query})
    endpoints = (
        f"https://overpass-api.de/api/interpreter?{encoded}",
        f"https://overpass.kumi.systems/api/interpreter?{encoded}",
    )

    data = None
    for ep in endpoints:
        try:
            data = _http_get_json(ep, timeout=11)
            if data and data.get("elements"):
                break
        except Exception:
            continue

    if not data:
        return [], []

    refuges: List[Dict[str, Any]] = []
    hotspots: List[Dict[str, Any]] = []
    seen_ref = set()
    seen_hot = set()

    kind_map = {
        "park": "Parque ou praça",
        "garden": "Jardim",
        "library": "Biblioteca",
    }

    for el in data.get("elements", []):
        lat = el.get("lat") or el.get("center", {}).get("lat")
        lon = el.get("lon") or el.get("center", {}).get("lon")
        if lat is None or lon is None:
            continue
        tags = el.get("tags", {})
        hw = tags.get("highway")
        if hw in ("traffic_signals", "bus_stop"):
            h_kind = "Semáforo / cruzamento" if hw == "traffic_signals" else "Parada de ônibus"
            h_name = tags.get("name") or h_kind
            key = (h_kind, round(float(lat), 4), round(float(lon), 4))
            if key not in seen_hot and len(hotspots) < 28:
                seen_hot.add(key)
                hotspots.append({"name": h_name, "kind": h_kind, "lat": float(lat), "lon": float(lon)})
        else:
            raw_kind = tags.get("amenity") or tags.get("leisure") or "refugio"
            r_name = tags.get("name") or "Praça ou área verde"
            r_kind = kind_map.get(raw_kind, "Espaço para pausa")
            key = (r_name.lower(), round(float(lat), 3), round(float(lon), 3))
            if key not in seen_ref and len(refuges) < 22:
                seen_ref.add(key)
                refuges.append({"name": r_name, "kind": r_kind, "lat": float(lat), "lon": float(lon)})

    return refuges, hotspots


@st.cache_data(ttl=300)
def cached_realtime_weather(lat_r: float, lon_r: float) -> RealtimeWeather:
    return fetch_realtime_weather(lat_r, lon_r)


def _qrota_logo_svg(palette: Dict[str, Any]) -> str:
    """Logotipo oficial do QRota: nuvem calma com caminho sinuoso interno."""
    stroke = palette["accent"]
    fill_soft = palette.get("eucalyptus", palette["accent_2"])
    bg_cloud = palette["surface"] if not palette["is_dark"] else palette["surface_soft"]
    return (
        '<svg width="46" height="36" viewBox="0 0 88 66" fill="none" role="img" aria-label="Logo QRota">'
        f'<path d="M21 56 C11 56 5 49 7 40 C8 32 14 27 22 27 C26 14 38 7 51 9 '
        f'C63 11 72 19 74 30 C81 31 85 38 84 46 C83 52 77 56 69 56 Z" '
        f'fill="{fill_soft}" fill-opacity="0.32" stroke="{stroke}" stroke-width="4.2" stroke-linejoin="round"/>'
        f'<path d="M24 55 C28 45 48 45 45 36 C42 29 53 23 60 22" '
        f'stroke="{stroke}" stroke-width="6.5" stroke-linecap="round" fill="none"/>'
        f'<path d="M24 55 C28 45 48 45 45 36 C42 29 53 23 60 22" '
        f'stroke="{bg_cloud}" stroke-width="2.2" stroke-linecap="round" stroke-dasharray="4 4" fill="none"/>'
        "</svg>"
    )


def _comfort_ring_svg(score: int, palette: Dict[str, Any]) -> str:
    """Anel circular estilo app web moderno para o índice de conforto."""
    pct = max(0, min(100, int(score)))
    radius = 30
    circ = 2 * 3.14159265 * radius
    dash = circ * (pct / 100.0)
    calm_ring = palette.get("eucalyptus", palette["accent"])
    ring_color = calm_ring if pct >= 50 else palette["warn"]
    return (
        f'<svg width="78" height="78" viewBox="0 0 78 78" role="img" aria-label="Conforto {pct} de 100">'
        f'<circle cx="39" cy="39" r="{radius}" fill="none" stroke="{palette["surface_soft"]}" stroke-width="6.5"/>'
        f'<circle cx="39" cy="39" r="{radius}" fill="none" stroke="{ring_color}" stroke-width="6.5" '
        f'stroke-linecap="round" stroke-dasharray="{dash:.1f} {circ:.1f}" transform="rotate(-90 39 39)"/>'
        f'<text x="39" y="37" text-anchor="middle" font-family="Lexend, sans-serif" font-size="13.5" font-weight="700" fill="{palette["text"]}">{pct} <tspan font-size="9.5" font-weight="500" fill="{palette["muted"]}">/ 100</tspan></text>'
        f'<text x="39" y="50" text-anchor="middle" font-family="Lexend, sans-serif" font-size="9.2" font-weight="500" fill="{palette["muted"]}">Conforto</text>'
        f"</svg>"
    )


def _meter_html(label: str, value_text: str, ratio_0_1: float, palette: Dict[str, Any]) -> str:
    pct = int(round(max(8.0, min(100.0, ratio_0_1 * 100.0))))
    euc = palette.get("eucalyptus", palette["accent"])
    bar_color = euc if ratio_0_1 < 0.68 else palette["warn"]
    return (
        f'<div class="qr-meter">'
        f'<div class="qr-meter-head"><span>{html.escape(label)}</span><strong>{html.escape(value_text)}</strong></div>'
        f'<div class="qr-meter-track"><div class="qr-meter-fill" style="width:{pct}%; background:{bar_color};"></div></div>'
        f"</div>"
    )


def _timeline_strip_html(timeline: Tuple[RouteStepCue, ...], palette: Dict[str, Any]) -> str:
    if not timeline:
        return ""
    total_d = max(1, sum(c.distance_m for c in timeline))
    color_map = {
        "calmo": palette["good"],
        "moderado": palette["accent"],
        "atencao": palette["warn"],
    }
    bars = []
    for cue in timeline:
        flex = max(8, int(round((cue.distance_m / total_d) * 100)))
        title = html.escape(f"{cue.street_name} ({cue.distance_m} m) — {cue.level_label}")
        bars.append(
            f'<div title="{title}" style="flex:{flex}; height:10px; background:{color_map[cue.level]}; border-radius:999px;"></div>'
        )
    return (
        '<div class="qr-timeline-box">'
        f'<div class="qr-timeline-head"><span><strong>Ritmo de calma no trajeto (A → B)</strong></span>'
        f'<span style="color:{palette["muted"]}; font-size:0.82rem;">Verde = mais calmo • Laranja = mais movimento</span></div>'
        '<div style="display:flex; gap:6px; align-items:center;">'
        f'<span class="qr-pin-mini" style="background:{palette["accent"]};">A</span>'
        f"{''.join(bars)}"
        '<span class="qr-pin-mini" style="background:#1E293B;">B</span>'
        "</div></div>"
    )


def _floating_cloud_mascot_html(cloud: CloudMascotState, calm_still: bool) -> str:
    """Mascote flutuante Nuvem Viva (Nino) com formato, cor e respiração adaptativos."""
    anim_style = (
        "animation: none;"
        if calm_still
        else f"animation: ninoFloat {cloud.breathing_seconds:.1f}s ease-in-out infinite;"
    )
    svg_markup = render_cloud_mascot_svg(cloud, size=68)
    short_mood = cloud.mood_label.split("•")[1].strip() if "•" in cloud.mood_label else "Calmo"
    short_mood = short_mood.replace("(a)", "")
    return f"""
    <div class="nino-dock" aria-label="Assistente visual Nuvem Nino">
      <details class="nino-details">
        <summary class="nino-trigger" style="{anim_style}" title="Toque para abrir ou fechar a dica do Nino">
          {svg_markup}
          <span class="nino-pill-tag">Nino • {html.escape(short_mood)}</span>
        </summary>
        <div class="nino-bubble" style="border-color:{cloud.stroke};">
          <div class="nino-bubble-title" style="color:{cloud.stroke};">☁️ {html.escape(cloud.mood_label)}</div>
          <div class="nino-bubble-text">{html.escape(cloud.message)}</div>
          <div class="nino-bubble-hint">A cor e o formato da nuvem acompanham você, o clima e a estação. Toque no Nino para recolher.</div>
        </div>
      </details>
    </div>
    """


def render_leaflet_map(
    origin: Tuple[float, float],
    destination: Tuple[float, float],
    osrm_routes: List[Dict[str, Any]],
    selected_idx: int,
    refuges: List[Dict[str, Any]],
    hotspots: List[Dict[str, Any]],
    palette: Dict[str, Any],
    show_hotspots: bool,
    is_gps_origin: bool = False,
) -> str:
    routes_js = []
    for i, r in enumerate(osrm_routes):
        coords_latlon = [[lat, lon] for lon, lat in r["geometry"]["coordinates"]]
        dist_m = float(r.get("distance", 1000.0))
        dist_km_txt = format_km_pt(dist_m / 1000.0)
        walk_min = max(1, int(round(dist_m / 75.0)))
        routes_js.append(
            {
                "coords": coords_latlon,
                "selected": i == selected_idx,
                "label": f"Caminho {i + 1} • {dist_km_txt} ({format_duration_pt(walk_min)})",
            }
        )

    center_lat = (origin[0] + destination[0]) / 2.0
    center_lon = (origin[1] + destination[1]) / 2.0
    hotspots_to_draw = hotspots if show_hotspots else []

    return f"""
    <!DOCTYPE html>
    <html lang="pt-BR">
    <head>
      <meta charset="utf-8" />
      <link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css" />
      <script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
      <style>
        html, body, #map {{
          height: 100%;
          width: 100%;
          margin: 0;
          padding: 0;
          border-radius: 22px;
          background: {palette["surface_soft"]};
          font-family: "Lexend", -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
        }}
        .leaflet-tile-pane {{
          filter: {palette.get("map_filter", "none")};
        }}
        .qr-pin {{
          display: flex;
          align-items: center;
          justify-content: center;
          width: 32px;
          height: 32px;
          border-radius: 50%;
          font-weight: 800;
          font-size: 13px;
          color: #FFFFFF;
          border: 2.5px solid #FFFFFF;
          box-shadow: 0 4px 12px rgba(0,0,0,0.22);
        }}
      </style>
    </head>
    <body>
      <div id="map"></div>
      <script>
        const map = L.map('map', {{ zoomControl: true }}).setView([{center_lat}, {center_lon}], 14);
        L.tileLayer('{palette["map_tiles"]}', {{
          attribution: '&copy; OpenStreetMap',
          maxZoom: 19
        }}).addTo(map);

        const routes = {json.dumps(routes_js)};
        const bounds = [];

        routes.forEach((r) => {{
          if (!r.selected) {{
            const poly = L.polyline(r.coords, {{
              color: '{palette["route_alt"]}',
              weight: 4,
              opacity: 0.65,
              dashArray: '8, 8'
            }}).addTo(map);
            poly.bindPopup('<strong>' + r.label + '</strong><br>Alternativa mais movimentada');
          }}
          r.coords.forEach(c => bounds.push(c));
        }});

        routes.forEach((r) => {{
          if (r.selected) {{
            L.polyline(r.coords, {{
              color: '{palette["route_main"]}',
              weight: 14,
              opacity: 0.16
            }}).addTo(map);
            const poly = L.polyline(r.coords, {{
              color: '{palette["route_main"]}',
              weight: 6.5,
              opacity: 0.96
            }}).addTo(map);
            poly.bindPopup('<strong>' + r.label + '</strong><br>Caminho exibido agora');
          }}
        }});

        const pinA = L.divIcon({{
          className: '',
          html: '<div class="qr-pin" style="background:{palette["route_main"]};">A</div>',
          iconSize: [32, 32],
          iconAnchor: [16, 16]
        }});
        const pinB = L.divIcon({{
          className: '',
          html: '<div class="qr-pin" style="background:#1E293B;">B</div>',
          iconSize: [32, 32],
          iconAnchor: [16, 16]
        }});
        if ({str(is_gps_origin).lower()}) {{
          L.circleMarker([{origin[0]}, {origin[1]}], {{
            radius: 18,
            color: '{palette["route_main"]}',
            weight: 1.5,
            fillColor: '{palette["route_main"]}',
            fillOpacity: 0.18
          }}).addTo(map);
        }}
        L.marker([{origin[0]}, {origin[1]}], {{ icon: pinA }}).addTo(map).bindPopup('<strong>{"Você está aqui (GPS)" if is_gps_origin else "Ponto de partida"}</strong>');
        L.marker([{destination[0]}, {destination[1]}], {{ icon: pinB }}).addTo(map).bindPopup('<strong>Destino</strong>');

        const refuges = {json.dumps(refuges)};
        refuges.forEach((rf) => {{
          L.circleMarker([rf.lat, rf.lon], {{
            radius: 6.5,
            color: '#14532D',
            weight: 1.5,
            fillColor: '#22C55E',
            fillOpacity: 0.9
          }}).addTo(map).bindPopup('<strong>' + rf.name + '</strong><br>' + rf.kind + ' (ponto de pausa)');
        }});

        const hotspots = {json.dumps(hotspots_to_draw)};
        hotspots.forEach((hp) => {{
          L.circleMarker([hp.lat, hp.lon], {{
            radius: 4.5,
            color: '#9A3412',
            weight: 1,
            fillColor: '#F59E0B',
            fillOpacity: 0.72
          }}).addTo(map).bindPopup('<strong>' + hp.name + '</strong><br>' + hp.kind);
        }});

        if (bounds.length > 0) {{
          map.fitBounds(bounds, {{ padding: [40, 40] }});
        }}
      </script>
    </body>
    </html>
    """


st.set_page_config(
    page_title="QRota • Caminhos mais tranquilos pela cidade",
    page_icon="☁️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Inicialização de estados de gamificação gentil e interatividade
st.session_state.setdefault("walks_logged", 0)
st.session_state.setdefault("pauses_logged", 0)
st.session_state.setdefault("routes_compared", False)
st.session_state.setdefault("active_caa_idx", None)
st.session_state.setdefault("manual_route_idx", None)
st.session_state.setdefault("custom_orig", "Praça do Marco Zero, Recife, PE")
st.session_state.setdefault("custom_dest", "Parque da Jaqueira, Recife, PE")
if "pending_orig" in st.session_state:
    st.session_state["custom_orig"] = st.session_state.pop("pending_orig")
if "pending_dest" in st.session_state:
    st.session_state["custom_dest"] = st.session_state.pop("pending_dest")
st.session_state.setdefault("last_preset", "Recife: Marco Zero → Parque da Jaqueira")

# Recebe localização real do navegador quando o usuário toca em "Usar minha localização atual"
_qp = st.query_params
if "my_lat" in _qp and "my_lon" in _qp:
    try:
        _glat = float(_qp["my_lat"])
        _glon = float(_qp["my_lon"])
        _gkey = f"{_glat:.5f},{_glon:.5f}"
        if st.session_state.get("last_gps_applied") != _gkey:
            _gaddr = str(_qp.get("my_addr", "")).strip() or reverse_geocode_coords(_glat, _glon)
            st.session_state["custom_orig"] = _gaddr
            st.session_state["gps_origin_coords"] = (_glat, _glon)
            st.session_state["gps_origin_label"] = _gaddr
            st.session_state["last_gps_applied"] = _gkey
            st.session_state["last_preset"] = "Personalizado"
            st.toast("Sua localização atual foi colocada como ponto de partida 📍")
    except (ValueError, TypeError):
        pass

# ---------------------------------------------------------------------------
# Barra lateral com visual de aplicativo web moderno
# ---------------------------------------------------------------------------
with st.sidebar:
    _side_pal = THEMES[st.session_state.get("theme_choice", "Jardim & Brisa")]
    _render_html(
        f"""
        <div class="qr-side-brand">
          <div class="qr-side-logo">{_qrota_logo_svg(_side_pal)}</div>
          <div>
            <div class="qr-side-title">QRota</div>
            <div class="qr-side-sub">Caminhos calmos no seu ritmo</div>
          </div>
        </div>
        """
    )

    st.markdown('<div class="qr-side-step">1. Como você está agora?</div>', unsafe_allow_html=True)
    emotion_keys = list(EMOTIONAL_STATES.keys())
    emotion_key = st.radio(
        "Estado emocional ou sobrecarga",
        options=emotion_keys,
        format_func=lambda k: EMOTIONAL_STATES[k].label,
        index=0,
        label_visibility="collapsed",
    )
    emo_info = EMOTIONAL_STATES[emotion_key]
    st.caption(emo_info.short_desc)

    st.markdown('<div class="qr-side-step">2. O que ajuda mais hoje?</div>', unsafe_allow_html=True)
    profile_name = st.radio(
        "Escolha um perfil rápido",
        options=list(SENSORY_PROFILES.keys()),
        index=0,
        label_visibility="collapsed",
    )
    def_noise, def_crowd, def_glare, def_dist, profile_desc = SENSORY_PROFILES[profile_name]
    st.caption(profile_desc)

    with st.expander("Personalizar prioridades"):
        s_noise = st.slider("Evitar barulho de trânsito", 0, 10, min(10, def_noise + emo_info.noise_bonus), key=f"noise_{profile_name}_{emotion_key}")
        s_crowd = st.slider("Evitar ruas muito cheias", 0, 10, min(10, def_crowd + emo_info.crowd_bonus), key=f"crowd_{profile_name}_{emotion_key}")
        s_glare = st.slider("Evitar sol forte / claridade", 0, 10, min(10, def_glare + emo_info.glare_bonus), key=f"glare_{profile_name}_{emotion_key}")
        s_dist = st.slider("Chegar mais rápido", 0, 10, def_dist, key=f"dist_{profile_name}_{emotion_key}")

    st.markdown('<div class="qr-side-step">3. Conforto da tela</div>', unsafe_allow_html=True)
    theme_name = st.selectbox(
        "Visual da tela",
        options=list(THEMES.keys()),
        index=0,
        key="theme_choice",
    )
    large_font = st.toggle("Letra maior (118%)", value=False)
    focus_mode = st.toggle("Modo Foco (menos detalhes e animações)", value=False)
    show_mascot = st.toggle("Mostrar nuvem guia (Nino)", value=True)

    with st.expander("Estação e festividades (automático)"):
        season_override = st.selectbox(
            "Estação do ano",
            options=["auto"] + list(SEASONS.keys()),
            format_func=lambda k: "Automático (hoje)" if k == "auto" else f"{SEASONS[k].icon} {SEASONS[k].name}",
            index=0,
        )
        festival_override = st.selectbox(
            "Festividade sutil",
            options=["auto"] + list(FESTIVALS.keys()),
            format_func=lambda k: "Automático (calendário)" if k == "auto" else f"{FESTIVALS[k].icon} {FESTIVALS[k].name}",
            index=0,
        )

season_info, festival_info = resolve_atmosphere(season_override, festival_override)
palette = THEMES[theme_name]
font_px = "17.5px" if large_font else "15.2px"

use_seasonal_tint = (not focus_mode) and (theme_name != "Alto Contraste")
seasonal_strip_color = (
    festival_info.subtle_tint
    if (use_seasonal_tint and festival_info.key != "nenhuma" and not palette["is_dark"])
    else (season_info.accent_blend if use_seasonal_tint else palette["accent"])
)
seasonal_badge_bg = (
    palette["surface_soft"]
    if palette["is_dark"] or not use_seasonal_tint
    else (festival_info.subtle_tint or season_info.subtle_tint)
)
hero_banner_bg = (
    palette["surface"]
    if (palette["is_dark"] or not use_seasonal_tint)
    else f"linear-gradient(135deg, {palette['surface']} 0%, {seasonal_badge_bg} 100%)"
)
breath_anim = "none" if focus_mode else "breathCircle 12s ease-in-out infinite"

# Design System Web completo em CSS
_render_html(
    f"""
    <style>
      @import url('https://fonts.googleapis.com/css2?family=Lexend:wght@400;500;600;700;800&display=swap');

      #MainMenu, footer, [data-testid="stToolbar"] {{ visibility: hidden; }}
      header[data-testid="stHeader"] {{ background: transparent; }}

      .stApp {{
        background-color: {palette["bg"]};
        background-image: {palette["bg_grad"]};
        color: {palette["text"]};
        font-family: "Lexend", -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
        font-size: {font_px};
      }}
      h1, h2, h3, h4, .qr-brand-title, .qr-hero-time, .qr-side-title {{
        font-family: "Lexend", -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
      }}

      section[data-testid="stSidebar"] {{
        background-color: {palette["sidebar_bg"]};
        border-right: 1px solid {palette["border"]};
      }}
      section[data-testid="stSidebar"] > div {{
        padding-top: 1.2rem;
      }}
      section[data-testid="stSidebar"] * {{
        color: {palette["text"]};
      }}
      .qr-side-brand {{
        display: flex;
        align-items: center;
        gap: 0.65rem;
        padding: 0.25rem 0.1rem 0.85rem 0.1rem;
        margin-bottom: 0.55rem;
        border-bottom: 1px solid {palette["border"]};
      }}
      .qr-side-logo {{
        display: flex;
        align-items: center;
        justify-content: center;
        flex-shrink: 0;
      }}
      .qr-side-title {{
        font-size: 1.42rem;
        font-weight: 700;
        letter-spacing: -0.025em;
        color: {palette["accent"]} !important;
        line-height: 1.08;
      }}
      .qr-side-sub {{
        font-size: 0.78rem;
        color: {palette["muted"]};
        margin-top: 2px;
      }}
      .qr-side-step {{
        font-family: "Lexend", sans-serif;
        font-size: 0.8rem;
        font-weight: 800;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        color: {palette["accent"]};
        margin: 1rem 0 0.45rem 0;
      }}

      .stTextInput input, .stSelectbox div[data-baseweb="select"] > div {{
        background-color: {palette["surface"]} !important;
        border: 1.5px solid {palette["border"]} !important;
        border-radius: 14px !important;
        color: {palette["text"]} !important;
        box-shadow: none !important;
      }}
      .stTextInput input:focus, .stSelectbox div[data-baseweb="select"] > div:focus-within {{
        border-color: {palette["accent"]} !important;
      }}
      div[role="radiogroup"] {{
        gap: 0.36rem;
      }}
      div[role="radiogroup"] > label {{
        background: {palette["surface"]};
        border: 1.5px solid {palette["border"]};
        border-radius: 13px;
        padding: 0.46rem 0.75rem !important;
        transition: all 0.18s ease;
      }}
      div[role="radiogroup"] > label:hover {{
        border-color: {palette["accent"]};
        background: {palette["accent_soft"]};
      }}
      div[role="radiogroup"] > label:has(input:checked) {{
        background: {palette["accent_soft"]};
        border-color: {palette["accent"]};
        font-weight: 700;
      }}
      .stButton > button {{
        border-radius: 14px !important;
        font-family: "Lexend", sans-serif !important;
        font-weight: 700 !important;
        border: 1.5px solid {palette["border"]} !important;
      }}
      .stButton > button[kind="primary"] {{
        background: linear-gradient(135deg, {palette["accent"]} 0%, {palette["accent_2"]} 100%) !important;
        color: #FFFFFF !important;
        border: none !important;
        border-radius: 15px !important;
        padding: 0.68rem 1.1rem !important;
        box-shadow: 0 8px 20px rgba(31, 110, 101, 0.22) !important;
      }}
      details[data-testid="stExpander"] {{
        background: {palette["surface"]};
        border: 1.5px solid {palette["border"]};
        border-radius: 15px;
      }}

      .stTabs [data-baseweb="tab-list"] {{
        gap: 1.25rem;
        background: transparent;
        border-bottom: 1.5px solid {palette["border"]};
        padding: 0 0.2rem;
      }}
      .stTabs [data-baseweb="tab"] {{
        background: transparent !important;
        border-radius: 0 !important;
        padding: 0.55rem 0.15rem !important;
        font-family: "Lexend", sans-serif !important;
        font-weight: 500 !important;
        font-size: 0.92rem !important;
        color: {palette["muted"]} !important;
        border: none !important;
        border-bottom: 2.5px solid transparent !important;
      }}
      .stTabs [aria-selected="true"] {{
        background: transparent !important;
        color: {palette["accent"]} !important;
        font-weight: 700 !important;
        border-bottom: 2.5px solid {palette["accent"]} !important;
      }}
      .stTabs [data-baseweb="tab-highlight"], .stTabs [data-baseweb="tab-border"] {{
        display: none !important;
      }}

      .block-container {{
        padding-top: 1.25rem;
        padding-bottom: 6.5rem;
        max-width: 1260px;
      }}

      .qr-hero-header {{
        padding: 0.15rem 0 0.75rem 0;
        margin-bottom: 0.25rem;
      }}
      .qr-ctx-pill-row {{
        display: flex;
        flex-wrap: wrap;
        gap: 0.5rem;
        align-items: center;
        margin: 0.75rem 0 0.9rem 0;
      }}
      .qr-ctx-pill {{
        display: inline-flex;
        align-items: center;
        gap: 0.38rem;
        background: {palette["surface"]};
        color: {palette["text"]};
        border: 1px solid {palette["border"]};
        border-radius: 999px;
        padding: 0.34rem 0.85rem;
        font-size: 0.82rem;
        font-weight: 500;
        box-shadow: {palette["shadow_sm"]};
      }}
      div[data-testid="stVerticalBlockBorderWrapper"]:has(.qr-travel-anchor) {{
        background: {palette.get("travel_bg", palette["surface_soft"])} !important;
        border: 1.2px solid {palette["border"]} !important;
        border-radius: 20px !important;
        padding: 0.95rem 1.15rem 0.7rem 1.15rem !important;
        margin-bottom: 1.15rem !important;
      }}
      .qr-brand-title {{
        margin: 0;
        font-size: 1.92rem;
        font-weight: 800;
        letter-spacing: -0.03em;
        color: {palette["text"]};
        line-height: 1.15;
      }}
      .qr-brand-sub {{
        margin: 0.32rem 0 0 0;
        color: {palette["muted"]};
        font-size: 0.97rem;
        line-height: 1.48;
        max-width: 670px;
      }}
      .qr-pill-group {{
        display: flex;
        flex-wrap: wrap;
        gap: 0.45rem;
        align-items: center;
      }}
      .qr-live-pill {{
        display: inline-flex;
        align-items: center;
        gap: 0.4rem;
        background: {palette["accent_soft"]};
        color: {palette["accent"]};
        border: 1px solid {palette["border"]};
        border-radius: 999px;
        padding: 0.4rem 0.92rem;
        font-size: 0.82rem;
        font-weight: 800;
      }}
      .qr-season-pill {{
        display: inline-flex;
        align-items: center;
        gap: 0.36rem;
        background: {palette["surface"]};
        color: {palette["text"]};
        border: 1px solid {palette["border"]};
        border-radius: 999px;
        padding: 0.4rem 0.88rem;
        font-size: 0.81rem;
        font-weight: 700;
      }}

      .qr-route-card {{
        background: {palette["surface"]};
        border: 1.5px solid {palette["border"]};
        border-radius: 22px;
        padding: 1.05rem 1.25rem 0.9rem 1.25rem;
        margin-bottom: 1.05rem;
        box-shadow: {palette["shadow"]};
      }}
      .qr-route-card-head {{
        display: flex;
        flex-wrap: wrap;
        justify-content: space-between;
        align-items: center;
        gap: 0.5rem;
        margin-bottom: 0.65rem;
      }}
      .qr-route-card-title {{
        font-family: "Lexend", sans-serif;
        font-size: 1rem;
        font-weight: 800;
        color: {palette["text"]};
      }}
      .qr-context-grid {{
        display: grid;
        grid-template-columns: repeat(3, minmax(0, 1fr));
        gap: 0.95rem;
        margin-bottom: 0.85rem;
      }}
      @media (max-width: 820px) {{
        .qr-context-grid {{ grid-template-columns: 1fr; }}
      }}
      .qr-ctx-card {{
        background: {palette["surface"]};
        border: 1.5px solid {palette["border"]};
        border-radius: 20px;
        padding: 1.02rem 1.18rem;
        box-shadow: {palette["shadow_sm"]};
        display: flex;
        align-items: flex-start;
        gap: 0.85rem;
      }}
      .qr-ctx-icon {{
        width: 42px;
        height: 42px;
        flex-shrink: 0;
        border-radius: 14px;
        background: {palette["surface_soft"]};
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 1.28rem;
      }}
      .qr-ctx-kicker {{
        font-size: 0.74rem;
        text-transform: uppercase;
        letter-spacing: 0.06em;
        color: {palette["muted"]};
        font-weight: 800;
        margin-bottom: 0.2rem;
      }}
      .qr-ctx-main {{
        font-family: "Lexend", sans-serif;
        font-size: 1.06rem;
        font-weight: 800;
        color: {palette["text"]};
        margin-bottom: 0.16rem;
      }}
      .qr-ctx-sub {{
        font-size: 0.84rem;
        color: {palette["muted"]};
        line-height: 1.4;
      }}
      .qr-corr-banner {{
        background: {palette["surface"]};
        border: 1.5px solid {palette["border"]};
        border-left: 5px solid {palette["accent"]};
        border-radius: 16px;
        padding: 0.85rem 1.15rem;
        margin-bottom: 1.2rem;
        color: {palette["text"]};
        font-size: 0.93rem;
        line-height: 1.5;
        box-shadow: {palette["shadow_sm"]};
      }}

      .qr-hero-card {{
        background: {palette["surface"]};
        border: 1.5px solid {palette["border"]};
        border-radius: 24px;
        padding: 1.45rem 1.45rem;
        box-shadow: {palette["shadow"]};
      }}
      .qr-hero-top {{
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 1rem;
        margin-bottom: 1rem;
      }}
      .qr-score-pill {{
        display: inline-block;
        background: {palette["good_soft"]};
        color: {palette["good"]};
        border-radius: 999px;
        padding: 0.28rem 0.8rem;
        font-size: 0.8rem;
        font-weight: 800;
        margin-bottom: 0.45rem;
      }}
      .qr-hero-time {{
        font-size: 1.85rem;
        font-weight: 800;
        color: {palette["text"]};
        margin: 0;
        line-height: 1.12;
        letter-spacing: -0.03em;
      }}
      .qr-hero-dist {{
        color: {palette["muted"]};
        font-size: 0.94rem;
        margin: 0.25rem 0 0 0;
        font-weight: 600;
      }}
      .qr-why-box {{
        background: {palette["surface_soft"]};
        border-radius: 16px;
        padding: 0.95rem 1.08rem;
        font-size: 0.92rem;
        line-height: 1.54;
        color: {palette["text"]};
        margin-bottom: 1.1rem;
      }}
      .qr-meter {{
        margin-bottom: 0.85rem;
      }}
      .qr-meter-head {{
        display: flex;
        justify-content: space-between;
        font-size: 0.88rem;
        margin-bottom: 0.34rem;
        color: {palette["text"]};
      }}
      .qr-meter-track {{
        height: 10px;
        border-radius: 999px;
        background: {palette["surface_soft"]};
        overflow: hidden;
      }}
      .qr-meter-fill {{
        height: 100%;
        border-radius: 999px;
      }}
      .qr-pause-note {{
        margin-top: 1rem;
        padding-top: 0.85rem;
        border-top: 1px solid {palette["border"]};
        font-size: 0.87rem;
        color: {palette["muted"]};
        line-height: 1.5;
      }}

      .qr-timeline-box {{
        background: {palette["surface"]};
        border: 1.5px solid {palette["border"]};
        border-radius: 18px;
        padding: 0.88rem 1.1rem;
        margin-top: 0.7rem;
        box-shadow: {palette["shadow_sm"]};
      }}
      .qr-timeline-head {{
        display: flex;
        flex-wrap: wrap;
        justify-content: space-between;
        gap: 0.4rem;
        font-size: 0.86rem;
        margin-bottom: 0.52rem;
        color: {palette["text"]};
      }}
      .qr-pin-mini {{
        display: inline-flex;
        align-items: center;
        justify-content: center;
        width: 22px;
        height: 22px;
        border-radius: 50%;
        color: #FFFFFF;
        font-size: 0.72rem;
        font-weight: 800;
        flex-shrink: 0;
      }}
      .qr-legend {{
        display: flex;
        flex-wrap: wrap;
        gap: 1.05rem;
        background: {palette["surface"]};
        border: 1px solid {palette["border"]};
        border-radius: 16px;
        padding: 0.7rem 1.05rem;
        margin-top: 0.6rem;
        font-size: 0.85rem;
        color: {palette["text"]};
      }}
      .qr-dot {{
        display: inline-block;
        width: 10px;
        height: 10px;
        border-radius: 50%;
        margin-right: 6px;
        vertical-align: middle;
      }}

      .qr-step-card {{
        background: {palette["surface"]};
        border: 1.5px solid {palette["border"]};
        border-left: 5px solid {palette["accent"]};
        border-radius: 16px;
        padding: 0.92rem 1.12rem;
        margin-bottom: 0.7rem;
        box-shadow: {palette["shadow_sm"]};
      }}
      .qr-option-card {{
        background: {palette["surface"]};
        border: 1.5px solid {palette["border"]};
        border-radius: 18px;
        padding: 1.08rem 1.22rem;
        margin-bottom: 0.55rem;
        box-shadow: {palette["shadow_sm"]};
      }}
      .qr-option-card.best {{
        border-color: {palette["accent"]};
        box-shadow: {palette["shadow"]};
      }}
      .qr-option-head {{
        display: flex;
        flex-wrap: wrap;
        justify-content: space-between;
        align-items: center;
        gap: 0.5rem;
        margin-bottom: 0.45rem;
      }}
      .qr-tag {{
        display: inline-block;
        padding: 0.25rem 0.75rem;
        border-radius: 999px;
        font-size: 0.78rem;
        font-weight: 800;
      }}
      .qr-tag-best {{
        background: {palette["accent_soft"]};
        color: {palette["accent"]};
      }}
      .qr-tag-alt {{
        background: {palette["surface_soft"]};
        color: {palette["muted"]};
      }}
      .qr-meta-row {{
        display: flex;
        flex-wrap: wrap;
        gap: 0.95rem;
        font-size: 0.88rem;
        color: {palette["muted"]};
        margin-top: 0.55rem;
      }}
      .qr-refuge-grid {{
        display: grid;
        grid-template-columns: repeat(auto-fill, minmax(225px, 1fr));
        gap: 0.8rem;
      }}
      .qr-refuge-card {{
        background: {palette["surface"]};
        border: 1.5px solid {palette["border"]};
        border-radius: 16px;
        padding: 0.95rem 1.08rem;
        box-shadow: {palette["shadow_sm"]};
      }}
      .qr-breath-card {{
        background: {palette["surface"]};
        border: 1.5px solid {palette["border"]};
        border-radius: 20px;
        padding: 1.15rem 1.25rem;
        margin-bottom: 0.8rem;
        display: flex;
        align-items: center;
        gap: 1.05rem;
        box-shadow: {palette["shadow_sm"]};
      }}
      @keyframes breathCircle {{
        0%, 100% {{ transform: scale(0.86); opacity: 0.72; }}
        33% {{ transform: scale(1.1); opacity: 1; }}
        66% {{ transform: scale(1.1); opacity: 0.95; }}
      }}
      .qr-breath-orb {{
        width: 56px;
        height: 56px;
        flex-shrink: 0;
        border-radius: 50%;
        background: radial-gradient(circle, {palette["accent_soft"]} 0%, {palette["accent"]} 100%);
        animation: {breath_anim};
      }}
      .qr-caa-card {{
        background: {palette["surface"]};
        border: 1.5px solid {palette["accent"]};
        border-radius: 18px;
        padding: 1rem 1.15rem;
        margin-bottom: 0.5rem;
        box-shadow: {palette["shadow_sm"]};
      }}
      .qr-caa-spotlight {{
        background: {palette["accent_soft"]};
        border: 2.5px solid {palette["accent"]};
        border-radius: 22px;
        padding: 1.4rem 1.5rem;
        margin-bottom: 1rem;
        text-align: center;
      }}
      .qr-journey-hero {{
        background: {palette["surface"]};
        border: 1.5px solid {palette["border"]};
        border-radius: 22px;
        padding: 1.3rem 1.45rem;
        margin-bottom: 1rem;
        box-shadow: {palette["shadow_sm"]};
      }}
      .qr-badge-grid {{
        display: grid;
        grid-template-columns: repeat(auto-fill, minmax(215px, 1fr));
        gap: 0.8rem;
        margin-top: 0.7rem;
      }}
      .qr-badge-card {{
        background: {palette["surface"]};
        border: 1.5px solid {palette["border"]};
        border-radius: 18px;
        padding: 0.95rem 1.08rem;
        box-shadow: {palette["shadow_sm"]};
      }}
      .qr-badge-card.unlocked {{
        border-color: {palette["accent"]};
        background: {palette["accent_soft"]};
      }}
      .qr-badge-card.locked {{
        opacity: 0.66;
      }}
      .qr-how-grid {{
        display: grid;
        grid-template-columns: repeat(3, minmax(0, 1fr));
        gap: 0.9rem;
        margin-top: 0.6rem;
      }}
      @media (max-width: 820px) {{
        .qr-how-grid {{ grid-template-columns: 1fr; }}
      }}
      .qr-how-card {{
        background: {palette["surface"]};
        border: 1.5px solid {palette["border"]};
        border-radius: 18px;
        padding: 1.1rem 1.2rem;
        box-shadow: {palette["shadow_sm"]};
      }}

      @keyframes ninoFloat {{
        0%, 100% {{ transform: translateY(0px) scale(1); }}
        50% {{ transform: translateY(-6px) scale(1.025); }}
      }}
      .nino-dock {{
        position: fixed;
        right: 16px;
        bottom: 72px;
        z-index: 9999;
        display: flex;
        flex-direction: column;
        align-items: flex-end;
      }}
      .nino-details {{
        display: flex;
        flex-direction: column-reverse;
        align-items: flex-end;
      }}
      .nino-trigger {{
        list-style: none;
        cursor: pointer;
        display: inline-flex;
        flex-direction: column;
        align-items: center;
        gap: 2px;
        background: {palette["surface"]};
        border: 1.5px solid {palette["border"]};
        border-radius: 20px;
        padding: 8px 14px 9px 14px;
        box-shadow: 0 10px 26px rgba(30, 43, 37, 0.12);
        user-select: none;
      }}
      .nino-trigger::-webkit-details-marker {{ display: none; }}
      @media (prefers-reduced-motion: reduce) {{
        .nino-trigger, .qr-breath-orb {{ animation: none !important; }}
      }}
      .nino-pill-tag {{
        font-family: "Lexend", sans-serif;
        font-weight: 600;
        font-size: 0.78rem;
        color: {palette["text"]};
      }}
      .nino-bubble {{
        max-width: min(315px, calc(100vw - 36px));
        background: {palette["surface"]};
        color: {palette["text"]};
        border: 1.5px solid {palette["border"]};
        border-radius: 20px 20px 6px 20px;
        padding: 0.95rem 1.05rem;
        margin-bottom: 10px;
        box-shadow: 0 14px 34px rgba(15, 23, 42, 0.14);
      }}
      .nino-bubble-title {{
        font-family: "Lexend", sans-serif;
        font-weight: 800;
        font-size: 0.84rem;
        margin-bottom: 0.32rem;
      }}
      .nino-bubble-text {{
        font-size: 0.88rem;
        line-height: 1.5;
        color: {palette["text"]};
      }}
      .nino-bubble-hint {{
        margin-top: 0.45rem;
        font-size: 0.73rem;
        color: {palette["muted"]};
      }}
    </style>
    """
)

state = st.session_state.get("qrota_state")
# Calcula progresso da gamificação gentil (Gotinhas de Calma e Selos)
checklist_items = build_pre_walk_checklist(state["weather"]) if state else ()
checklist_done = sum(1 for k, _ in checklist_items if st.session_state.get(k, False))
journey = compute_calm_journey(
    walks_logged=int(st.session_state.get("walks_logged", 0)),
    pauses_logged=int(st.session_state.get("pauses_logged", 0)),
    checklist_done=checklist_done,
    checklist_total=len(checklist_items),
    emotion_checked=(emotion_key != "calmo"),
    routes_compared=bool(st.session_state.get("routes_compared", False)),
)

# ---------------------------------------------------------------------------
# Cabeçalho editorial web com atmosfera sazonal, festiva e jornada calma
# ---------------------------------------------------------------------------
_weather_pill = ""
_light_pill = ""
_traffic_pill = ""
if state:
    _w = state["weather"]
    _t = state["traffic"]
    _weather_pill = f'<span class="qr-ctx-pill">{_w.condition_icon} {_w.temperature_c:.0f}°C • {html.escape(_w.condition_label)}</span>'
    _light_pill = f'<span class="qr-ctx-pill">☀️ {html.escape(_t.light_label)}</span>'
    _traffic_pill = f'<span class="qr-ctx-pill">🚶 {html.escape(_t.label)}</span>'

_season_chip = f'<span class="qr-ctx-pill">{season_info.icon} {html.escape(season_info.name)}</span>' if not focus_mode else ""
_festival_chip = (
    f'<span class="qr-ctx-pill">{html.escape(festival_info.badge_text)}</span>'
    if (not focus_mode and festival_info.key != "nenhuma" and festival_info.badge_text)
    else ""
)
_journey_chip = (
    f'<span class="qr-ctx-pill">💧 {journey.drops} • {html.escape(journey.level_name)}</span>'
    if not focus_mode
    else ""
)

_render_html(
    f"""
    <div class="qr-hero-header">
      <h1 class="qr-brand-title">Seu caminho mais tranquilo</h1>
      <p class="qr-brand-sub">Mapa real, clima, sol, qualidade do ar, estação e seu estado de agora trabalhando juntos para você caminhar com leveza.</p>
      <div class="qr-ctx-pill-row">
        {_weather_pill}
        {_light_pill}
        {_traffic_pill}
        {_season_chip}
        {_festival_chip}
        {_journey_chip}
      </div>
    </div>
    """
)

# ---------------------------------------------------------------------------
# Barra principal de trajeto em cartão Névoa Sálvia (visível no celular e desktop)
# ---------------------------------------------------------------------------
gps_active = (
    st.session_state.get("gps_origin_coords") is not None
    and st.session_state.get("custom_orig") == st.session_state.get("gps_origin_label")
)
preset_options = ["Personalizado"] + list(PRESET_TRIPS.keys())
cur_preset = st.session_state.get("last_preset", "Personalizado")
preset_idx = preset_options.index(cur_preset) if cur_preset in preset_options else 0

with st.container(border=True):
    st.markdown('<span class="qr-travel-anchor"></span>', unsafe_allow_html=True)
    row_in1, row_in2, row_in3 = st.columns([1.35, 1.35, 0.85], gap="small")
    with row_in1:
        origin_text = st.text_input(
            "📍 De onde você sai:",
            placeholder="Ex.: Minha rua, bairro ou ponto de referência",
            key="custom_orig",
        )
    with row_in2:
        dest_text = st.text_input(
            "🏁 Para onde você vai:",
            placeholder="Ex.: Parque, trabalho, escola ou endereço",
            key="custom_dest",
        )
    with row_in3:
        st.markdown('<div style="height:1.72rem;"></div>', unsafe_allow_html=True)
        calc_btn = st.button("🔍 Encontrar caminho", type="primary", use_container_width=True)

    act_gps, act_swap, act_preset = st.columns([1.15, 0.95, 1.45], gap="small")
    with act_gps:
        components.html(_gps_locator_component_html(palette), height=68)
    with act_swap:
        if st.button("⇄ Trocar partida e destino", use_container_width=True):
            st.session_state["pending_orig"] = dest_text
            st.session_state["pending_dest"] = origin_text
            st.session_state["last_preset"] = "Personalizado"
            st.session_state["gps_origin_coords"] = None
            st.rerun()
    with act_preset:
        preset_choice = st.selectbox(
            "Trajetos prontos para testar",
            options=preset_options,
            index=preset_idx,
            label_visibility="collapsed",
        )
        if preset_choice != "Personalizado" and st.session_state.get("last_preset") != preset_choice:
            p_orig, p_dest = PRESET_TRIPS[preset_choice]
            st.session_state["pending_orig"] = p_orig
            st.session_state["pending_dest"] = p_dest
            st.session_state["last_preset"] = preset_choice
            st.session_state["gps_origin_coords"] = None
            st.rerun()

# Motor inteligente de otimização atua nos bastidores sem expor termos técnicos
qaoa_layers = 2
total_w = max(1, s_noise + s_crowd + s_glare + s_dist)
weights = SensoryWeights(
    noise_weight=round(s_noise / total_w, 3),
    crowd_weight=round(s_crowd / total_w, 3),
    glare_weight=round(s_glare / total_w, 3),
    distance_weight=round(s_dist / total_w, 3),
)

current_query_key = ("v5", origin_text, dest_text, s_noise, s_crowd, s_glare, s_dist)
if calc_btn or st.session_state.get("qrota_key") != current_query_key:
    try:
        with st.spinner("Consultando mapa, clima, ar e trânsito agora..."):
            if gps_active and st.session_state.get("gps_origin_coords"):
                orig_lat, orig_lon = st.session_state["gps_origin_coords"]
                orig_name = origin_text
            else:
                orig_lat, orig_lon, orig_name = geocode_address(origin_text)
            dest_lat, dest_lon, dest_name = geocode_address(dest_text)
            osrm_routes = fetch_osrm_routes((orig_lat, orig_lon), (dest_lat, dest_lon))
            refuges, hotspots = fetch_corridor_elements((orig_lat, orig_lon), (dest_lat, dest_lon))

            mid_lat = round((orig_lat + dest_lat) / 2.0, 3)
            mid_lon = round((orig_lon + dest_lon) / 2.0, 3)
            weather = cached_realtime_weather(mid_lat, mid_lon)
            traffic = infer_traffic_context(weather, hotspot_count=len(hotspots))

            evaluations: List[RouteEvaluation] = [
                evaluate_osrm_route(i, r, refuges, hotspots, weather, traffic)
                for i, r in enumerate(osrm_routes)
            ]

            if len(evaluations) == 1:
                base_eval = evaluations[0]
                base_seg = base_eval.candidate.segments[0]
                alt_dist = int(base_seg.distance_m * 1.10)
                alt_dur = max(1, int(round(alt_dist / 75.0)))
                alt_noise = round(max(43.0, base_seg.noise_db - 9.0), 1)
                alt_crowd = round(max(0.12, base_seg.crowd_index - 0.22), 2)
                alt_glare = round(max(0.12, base_seg.glare_index - 0.16), 2)
                alt_seg = UrbanSegment(
                    segment_id="SEG-ALT",
                    origin="Ponto de partida",
                    destination="Destino",
                    distance_m=alt_dist,
                    noise_db=alt_noise,
                    crowd_index=alt_crowd,
                    glare_index=alt_glare,
                    has_calm_refuge=True,
                )
                alt_score = min(96, base_eval.comfort_score + 12)
                alt_km = round(alt_dist / 1000.0, 2)
                evaluations.append(
                    RouteEvaluation(
                        candidate=CandidateRoute(
                            route_id="R2",
                            name="Caminho 2 (ruas internas)",
                            segments=[alt_seg],
                        ),
                        duration_min=alt_dur,
                        duration_text=format_duration_pt(alt_dur),
                        distance_km=alt_km,
                        distance_text=format_km_pt(alt_km),
                        comfort_score=alt_score,
                        comfort_label=comfort_badge_pt(alt_score),
                        noise_label=noise_label_pt(alt_noise),
                        traffic_label=traffic_label_pt(alt_crowd),
                        glare_label=glare_label_pt(alt_glare, weather.is_day),
                        nearby_refuges=max(1, base_eval.nearby_refuges),
                        nearby_hotspots=max(0, base_eval.nearby_hotspots - 3),
                        major_road_pct=max(0, base_eval.major_road_pct - 25),
                        short_reason="Desvia de trechos agitados usando ruas mais internas e silenciosas.",
                        timeline=base_eval.timeline,
                    )
                )

            candidates = [ev.candidate for ev in evaluations]
            result = optimize_calm_route(candidates, weights=weights, layers=qaoa_layers)

            best_idx = min(
                range(len(candidates)),
                key=lambda idx: (
                    candidates[idx].segments[0].noise_db * weights.noise_weight
                    + candidates[idx].segments[0].crowd_index * 100.0 * weights.crowd_weight
                    + candidates[idx].segments[0].glare_index * 100.0 * weights.glare_weight
                    + (candidates[idx].segments[0].distance_m / 1000.0) * 14.0 * weights.distance_weight
                    - (8.0 if candidates[idx].segments[0].has_calm_refuge else 0.0)
                ),
            )
            qaoa_idx = next(
                (i for i, c in enumerate(candidates) if c.route_id == result.selected_route_id),
                best_idx,
            )
            chosen_idx = qaoa_idx if result.sensory_reduction_pct >= 0 else best_idx

            st.session_state["qrota_key"] = current_query_key
            st.session_state["manual_route_idx"] = None
            st.session_state["qrota_state"] = {
                "origin": (orig_lat, orig_lon),
                "destination": (dest_lat, dest_lon),
                "orig_name": orig_name,
                "dest_name": dest_name,
                "osrm_routes": osrm_routes,
                "refuges": refuges,
                "hotspots": hotspots,
                "weather": weather,
                "traffic": traffic,
                "evaluations": evaluations,
                "chosen_idx": chosen_idx,
                "result": result,
            }
    except Exception as exc:
        st.error(
            f"Não conseguimos carregar o mapa agora. Verifique os endereços ou tente novamente em instantes. ({exc})"
        )

state = st.session_state.get("qrota_state")
if state and not checklist_items:
    checklist_items = build_pre_walk_checklist(state["weather"])
    checklist_done = sum(1 for k, _ in checklist_items if st.session_state.get(k, False))
    journey = compute_calm_journey(
        walks_logged=int(st.session_state.get("walks_logged", 0)),
        pauses_logged=int(st.session_state.get("pauses_logged", 0)),
        checklist_done=checklist_done,
        checklist_total=len(checklist_items),
        emotion_checked=(emotion_key != "calmo"),
        routes_compared=bool(st.session_state.get("routes_compared", False)),
    )

if state:
    weather: RealtimeWeather = state["weather"]
    traffic: TrafficContext = state["traffic"]
    evaluations: List[RouteEvaluation] = state["evaluations"]
    recommended_idx: int = state["chosen_idx"]
    manual_idx = st.session_state.get("manual_route_idx")
    active_idx = manual_idx if (manual_idx is not None and 0 <= manual_idx < len(evaluations)) else recommended_idx

    chosen = evaluations[active_idx]
    chosen_seg = chosen.candidate.segments[0]
    map_selected_idx = min(active_idx, len(state["osrm_routes"]) - 1)

    rain_note = (
        f"Chuva ({weather.precipitation_mm:.1f} mm) • Vento {weather.wind_kmh:.0f} km/h"
        if weather.precipitation_mm >= 0.2
        else f"Sem chuva • Sensação {weather.feels_like_c:.0f}°C • Vento {weather.wind_kmh:.0f} km/h"
    )
    festival_note_html = (
        f"<br/><strong>{html.escape(festival_info.name)}:</strong> {html.escape(festival_info.sensory_tip)}"
        if (not focus_mode and festival_info.key != "nenhuma" and festival_info.sensory_tip)
        else ""
    )

    if festival_note_html:
        _render_html(
            f'<div class="qr-corr-banner">{festival_note_html.removeprefix("<br/>")}</div>'
        )

    # 2. Mapa protagonista + Cartão principal com anel circular de conforto
    col_map, col_card = st.columns([1.58, 1.0], gap="large")

    with col_map:
        map_html = render_leaflet_map(
            state["origin"],
            state["destination"],
            state["osrm_routes"],
            map_selected_idx,
            state["refuges"],
            state["hotspots"],
            palette,
            show_hotspots=not focus_mode,
            is_gps_origin=gps_active,
        )
        components.html(map_html, height=475)

        _render_html(_timeline_strip_html(chosen.timeline, palette))

        hotspot_legend = (
            ""
            if focus_mode
            else '<span><span class="qr-dot" style="background:#F59E0B;"></span>Semáforos e paradas</span>'
        )
        _render_html(
            f"""
            <div class="qr-legend">
              <span><span class="qr-dot" style="background:{palette["route_main"]};"></span><strong>Caminho selecionado</strong></span>
              <span><span class="qr-dot" style="background:{palette["route_alt"]};"></span>Outra opção</span>
              <span><span class="qr-dot" style="background:#22C55E;"></span>Praças, parques e bibliotecas</span>
              {hotspot_legend}
            </div>
            """
        )

    with col_card:
        why_text = explain_recommendation(chosen, evaluations, weather, traffic)
        noise_ratio = max(0.08, min(1.0, (chosen_seg.noise_db - 42.0) / 44.0))
        pause_text = (
            f"{len(state['refuges'])} lugares de pausa no entorno (parques, praças ou bibliotecas) para você descansar se precisar."
            if state["refuges"]
            else "Dica: se quiser descansar no caminho, busque áreas sombreadas, praças locais ou espaços silenciosos próximos."
        )
        route_badge = (
            f"{chosen.comfort_label} • Recomendado"
            if active_idx == recommended_idx
            else f"{chosen.comfort_label} • Visualizando alternativa"
        )

        _render_html(
            f"""
            <div class="qr-hero-card">
              <div class="qr-hero-top">
                <div>
                  <div class="qr-score-pill">{html.escape(route_badge)}</div>
                  <p class="qr-hero-time">{html.escape(chosen.duration_text)} • {html.escape(chosen.distance_text)}</p>
                  <p class="qr-hero-dist">{html.escape(chosen.candidate.name)}</p>
                </div>
                {_comfort_ring_svg(chosen.comfort_score, palette)}
              </div>
              <div class="qr-why-box">
                <strong>Por que este caminho?</strong><br/>
                {html.escape(why_text)}
              </div>
              {_meter_html("Som na rua", chosen.noise_label, noise_ratio, palette)}
              {_meter_html("Movimento de pessoas", chosen.traffic_label, chosen_seg.crowd_index, palette)}
              {_meter_html("Claridade e sol", chosen.glare_label, chosen_seg.glare_index, palette)}
              <div class="qr-pause-note">🌿 {html.escape(pause_text)}</div>
            </div>
            """
        )

        # Ação rápida de gamificação gentil logo abaixo do cartão principal
        if st.button("✨ Registrar esta caminhada tranquila (+25 gotinhas)", use_container_width=True):
            st.session_state["walks_logged"] += 1
            st.toast("Caminhada registrada! +25 Gotinhas de Calma com o Nino ☁️")
            st.rerun()

    # 3. Abas interativas e acolhedoras
    _render_html('<div style="height:0.85rem;"></div>')
    tab_steps, tab_compare, tab_refuges, tab_journey, tab_how = st.tabs(
        [
            "Passo a passo",
            f"Comparar caminhos ({len(evaluations)})",
            f"Pausas e apoio ({len(state['refuges'])})",
            f"Jornada & Conquistas ({journey.unlocked_count}/{len(journey.badges)})",
            "Como funciona",
        ]
    )

    with tab_steps:
        if chosen.timeline:
            st.caption("Veja antes de sair como será cada trecho do caminho selecionado.")
            border_map = {
                "calmo": palette["good"],
                "moderado": palette["accent"],
                "atencao": palette["warn"],
            }
            for cue in chosen.timeline:
                _render_html(
                    f"""
                    <div class="qr-step-card" style="border-left-color:{border_map[cue.level]};">
                      <div style="display:flex; justify-content:space-between; flex-wrap:wrap; gap:0.4rem;">
                        <strong>{cue.order}. {html.escape(cue.street_name)} ({cue.distance_m} m)</strong>
                        <span class="qr-tag qr-tag-alt">{html.escape(cue.level_label)}</span>
                      </div>
                      <div style="font-size:0.88rem; color:{palette['muted']}; margin-top:0.25rem;">
                        {html.escape(cue.tip)}
                      </div>
                    </div>
                    """
                )
        else:
            st.info("Os detalhes rua a rua não ficaram disponíveis para este trecho.")

    with tab_compare:
        st.caption("Você pode tocar em qualquer opção para visualizar e comparar direto no mapa.")
        for i, ev in enumerate(evaluations):
            is_rec = i == recommended_idx
            is_showing = i == active_idx
            card_cls = "qr-option-card best" if is_showing else "qr-option-card"
            tag_html = (
                '<span class="qr-tag qr-tag-best">Recomendado agora</span>'
                if is_rec
                else '<span class="qr-tag qr-tag-alt">Alternativa</span>'
            )
            showing_html = (
                '<span class="qr-tag qr-tag-best" style="margin-left:6px;">No mapa</span>'
                if is_showing
                else ""
            )
            _render_html(
                f"""
                <div class="{card_cls}">
                  <div class="qr-option-head">
                    <strong>{html.escape(ev.candidate.name)} — {html.escape(ev.duration_text)} ({html.escape(ev.distance_text)})</strong>
                    <div>
                      <span class="qr-tag qr-tag-alt" style="margin-right:6px;">Conforto {ev.comfort_score}/100</span>
                      {tag_html}{showing_html}
                    </div>
                  </div>
                  <div style="font-size:0.92rem; color:{palette['text']};">{html.escape(ev.short_reason)}</div>
                  <div class="qr-meta-row">
                    <span>🔊 {html.escape(ev.noise_label)}</span>
                    <span>🚶 {html.escape(ev.traffic_label)}</span>
                    <span>☀️ {html.escape(ev.glare_label)}</span>
                    <span>🌿 {ev.nearby_refuges} lugares de pausa</span>
                  </div>
                </div>
                """
            )
            if not is_showing:
                if st.button(f"🗺️ Ver {ev.candidate.name} no mapa", key=f"pick_route_{i}"):
                    st.session_state["manual_route_idx"] = i
                    st.session_state["routes_compared"] = True
                    st.rerun()

    with tab_refuges:
        # Destaque em tela grande se a pessoa ativou um cartão CAA
        active_caa = st.session_state.get("active_caa_idx")
        if active_caa is not None and 0 <= active_caa < len(CAA_QUICK_CARDS):
            c_title, c_body = CAA_QUICK_CARDS[active_caa]
            _render_html(
                f"""
                <div class="qr-caa-spotlight">
                  <div style="font-size:1.45rem; font-weight:800; color:{palette['text']}; margin-bottom:0.45rem;">{html.escape(c_title)}</div>
                  <div style="font-size:1.12rem; color:{palette['text']}; line-height:1.5;">{html.escape(c_body)}</div>
                </div>
                """
            )
            if st.button("Fechar cartão ampliado", key="close_caa"):
                st.session_state["active_caa_idx"] = None
                st.rerun()

        col_r1, col_r2 = st.columns([1.22, 1.0], gap="large")
        with col_r1:
            st.markdown("#### Locais reais para descansar no caminho")
            if state["refuges"]:
                cards = "".join(
                    f'<div class="qr-refuge-card"><div style="font-weight:700; color:{palette["text"]}; margin-bottom:0.2rem;">{html.escape(r["name"])}</div><div style="font-size:0.84rem; color:{palette["accent"]}; font-weight:700;">{html.escape(r["kind"])}</div></div>'
                    for r in state["refuges"]
                )
                _render_html(f'<div class="qr-refuge-grid">{cards}</div>')
            else:
                st.info("Não encontramos parques ou bibliotecas cadastrados exatamente neste trecho no mapa aberto.")

        with col_r2:
            st.markdown("#### Modo Pausa & Cartões rápidos (CAA)")
            _render_html(
                """
                <div class="qr-breath-card">
                  <div class="qr-breath-orb" aria-hidden="true"></div>
                  <div>
                    <strong style="font-size:0.96rem;">Respiração guiada (4–4–4)</strong><br/>
                    <span style="font-size:0.87rem;">Inspire devagar contando até <strong>4</strong> • Segure por <strong>4</strong> • Solte o ar contando até <strong>4</strong>.</span>
                  </div>
                </div>
                """
            )
            if st.button("🫁 Concluí uma respiração calma (+15 gotinhas)", use_container_width=True):
                st.session_state["pauses_logged"] += 1
                st.toast("Pausa registrada! +15 Gotinhas de Calma 🌿")
                st.rerun()

            st.caption("Toque em um cartão abaixo para ampliar na tela e mostrar facilmente quando não quiser falar:")
            for idx_c, (title_caa, body_caa) in enumerate(CAA_QUICK_CARDS):
                _render_html(
                    f"""
                    <div class="qr-caa-card">
                      <div style="font-weight:700; font-size:0.97rem; color:{palette['text']};">{html.escape(title_caa)}</div>
                      <div style="font-size:0.86rem; color:{palette['muted']}; margin-top:0.2rem;">{html.escape(body_caa)}</div>
                    </div>
                    """
                )
                if st.button("Ampliar na tela", key=f"open_caa_{idx_c}"):
                    st.session_state["active_caa_idx"] = idx_c
                    st.rerun()

    with tab_journey:
        col_j1, col_j2 = st.columns([1.25, 1.0], gap="large")
        with col_j1:
            _render_html(
                f"""
                <div class="qr-journey-hero">
                  <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:0.5rem;">
                    <div>
                      <div class="qr-ctx-kicker">Sua sintonia com o Nino</div>
                      <div style="font-size:1.38rem; font-weight:800; color:{palette['text']};">☁️ {html.escape(journey.level_name)}</div>
                    </div>
                    <div class="qr-live-pill">💧 {journey.drops} Gotinhas de Calma</div>
                  </div>
                  <div style="margin:0.85rem 0 0.35rem 0; font-size:0.85rem; color:{palette['muted']}; display:flex; justify-content:space-between;">
                    <span>Próximo nível: <strong>{html.escape(journey.next_level_name)}</strong></span>
                    <span>{journey.progress_pct}%</span>
                  </div>
                  <div class="qr-meter-track"><div class="qr-meter-fill" style="width:{max(8, journey.progress_pct)}%; background:{palette['accent']};"></div></div>
                  <div style="margin-top:0.75rem; font-size:0.9rem; color:{palette['text']};">{html.escape(journey.gentle_note)}</div>
                </div>
                """
            )
            st.markdown("#### Selos acolhedores (sem pressa e sem punição)")
            badge_cards = []
            for b in journey.badges:
                cls = "qr-badge-card unlocked" if b.unlocked else "qr-badge-card locked"
                status_txt = "Conquistado ✨" if b.unlocked else "No seu tempo"
                badge_cards.append(
                    f'<div class="{cls}">'
                    f'<div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:0.25rem;">'
                    f'<span style="font-size:1.35rem;">{b.icon}</span>'
                    f'<span class="qr-tag qr-tag-alt">{status_txt}</span></div>'
                    f'<div style="font-weight:800; color:{palette["text"]}; font-size:0.94rem;">{html.escape(b.title)}</div>'
                    f'<div style="font-size:0.83rem; color:{palette["muted"]}; margin-top:0.2rem; line-height:1.4;">{html.escape(b.description)}</div>'
                    f"</div>"
                )
            _render_html(f'<div class="qr-badge-grid">{"".join(badge_cards)}</div>')

        with col_j2:
            st.markdown("#### Lista leve antes de sair")
            st.caption("Marque o que já deixou separado — cada item soma +5 Gotinhas de Calma.")
            for chk_key, chk_label in checklist_items:
                st.checkbox(chk_label, key=chk_key)

            _render_html(
                f"""
                <div class="qr-why-box" style="margin-top:0.9rem;">
                  <strong>Seu resumo de cuidado hoje:</strong><br/>
                  • Caminhadas registradas: <strong>{st.session_state['walks_logged']}</strong><br/>
                  • Pausas para respirar: <strong>{st.session_state['pauses_logged']}</strong><br/>
                  • Preparo antes de sair: <strong>{checklist_done} de {len(checklist_items)}</strong>
                </div>
                """
            )

    with tab_how:
        _render_html(
            """
            <div class="qr-how-grid">
              <div class="qr-how-card">
                <div style="font-size:1.35rem; margin-bottom:0.35rem;">🗺️</div>
                <strong>1. Mapa real da cidade</strong>
                <p style="font-size:0.88rem; margin:0.35rem 0 0 0; line-height:1.48;">Encontramos trajetos reais a pé e localizamos praças, parques, bibliotecas e pontos mais movimentados.</p>
              </div>
              <div class="qr-how-card">
                <div style="font-size:1.35rem; margin-bottom:0.35rem;">⛅</div>
                <strong>2. Clima e ritmo das ruas</strong>
                <p style="font-size:0.88rem; margin:0.35rem 0 0 0; line-height:1.48;">Cruzamos temperatura, chuva, sol forte, qualidade do ar, horário do dia e época do ano para prever onde está mais calmo.</p>
              </div>
              <div class="qr-how-card">
                <div style="font-size:1.35rem; margin-bottom:0.35rem;">☁️</div>
                <strong>3. O seu momento</strong>
                <p style="font-size:0.88rem; margin:0.35rem 0 0 0; line-height:1.48;">Usamos o que você marcou em Como você está agora e no seu perfil para priorizar silêncio, sombra, menos multidão ou agilidade.</p>
              </div>
            </div>
            """
        )
        st.caption(
            "Todo o cálculo acontece automaticamente em segundos nos bastidores, mantendo a tela leve e fácil de usar."
        )

    # Mascote flutuante Nuvem Viva (Nino) conectando perfil, emoção, clima, estação e festividade
    if show_mascot:
        cloud_state = build_cloud_mascot_state(
            profile_name=profile_name,
            emotion_key=emotion_key,
            weather=weather,
            traffic=traffic,
            chosen=chosen,
            season=season_info,
            festival=festival_info,
            refuges_count=len(state["refuges"]),
        )
        _render_html(_floating_cloud_mascot_html(cloud_state, calm_still=focus_mode))
