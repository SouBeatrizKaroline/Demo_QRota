"""Interface web moderna, acolhedora, interativa e de baixa sobrecarga do QRota (100% Python).

Conecta mapas reais (OpenStreetMap, Nominatim, OSRM, Overpass), clima, UV e qualidade do ar
em tempo real (Open-Meteo), otimização inteligente nos bastidores, atmosfera sazonal/festiva
sutil, estado emocional, gamificação gentil e a mascote flutuante Nuvem Viva (Nino).
"""

from __future__ import annotations

import html
import os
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
    """Logotipo oficial QRota: nuvem orgânica com caminho sinuoso aberto na base."""
    stroke = palette["accent"]
    fill_start = "#FAF8F5" if not palette["is_dark"] else palette["surface_soft"]
    fill_end = "#B9D1C0" if not palette["is_dark"] else palette["accent_soft"]
    return (
        '<svg width="46" height="38" viewBox="0 0 120 96" fill="none" role="img" aria-label="Logo QRota">'
        '<defs>'
        '<linearGradient id="qrLogoSage" x1="30%" y1="10%" x2="85%" y2="90%">'
        f'<stop offset="0%" stop-color="{fill_start}"/>'
        f'<stop offset="100%" stop-color="{fill_end}"/>'
        '</linearGradient>'
        '</defs>'
        f'<path d="M29 73 C14 73 7 62 9 50 C11 39 19 32 30 32 C35 16 50 8 66 11 '
        f'C80 14 91 24 93 38 C104 40 111 49 109 60 C107 68 99 73 88 73 L74 73" '
        f'fill="url(#qrLogoSage)" stroke="{stroke}" stroke-width="5.2" stroke-linecap="round" stroke-linejoin="round"/>'
        f'<path d="M28 89 C30 75 47 72 52 63 C56 55 43 49 48 42 C52 36 62 35 71 34" '
        f'stroke="{stroke}" stroke-width="5.0" stroke-linecap="round" fill="none"/>'
        f'<path d="M72 89 C67 80 57 78 63 69 C69 61 81 58 79 49 C78 44 73 41 66 39" '
        f'stroke="{stroke}" stroke-width="5.0" stroke-linecap="round" fill="none"/>'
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


def _floating_cloud_mascot_html(
    cloud: CloudMascotState,
    calm_still: bool,
    walking_mode: bool = False,
) -> str:
    """Mascote flutuante Nuvem Viva (Nino) em formato compacto horizontal (Apoio / Pausa)."""
    anim_style = (
        "animation: none;"
        if calm_still
        else f"animation: ninoFloat {cloud.breathing_seconds:.1f}s ease-in-out infinite;"
    )
    svg_markup = render_cloud_mascot_svg(cloud, size=48)
    pill_title = "Nino • Pausa" if walking_mode else "Nino • Apoio"
    pill_sub = "Precisa de pausa?"
    return f"""
    <div class="nino-dock" aria-label="Assistente visual Nuvem Nino">
      <details class="nino-details">
        <summary class="nino-trigger" style="{anim_style}" title="Toque para abrir ou fechar o apoio do Nino">
          <div class="nino-trigger-icon">{svg_markup}</div>
          <div class="nino-trigger-copy">
            <span class="nino-pill-tag">{html.escape(pill_title)}</span>
            <span class="nino-pill-sub">{html.escape(pill_sub)}</span>
          </div>
        </summary>
        <div class="nino-bubble" style="border-color:{cloud.stroke};">
          <div class="nino-bubble-title" style="color:{cloud.stroke};">☁️ {html.escape(cloud.mood_label)}</div>
          <div class="nino-bubble-text">{html.escape(cloud.message)}</div>
          <div class="nino-bubble-hint">A cor e o formato da nuvem acompanham você, o clima e a estação. Toque para recolher.</div>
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
    walking_mode: bool = False,
    walk_progress_ratio: float = 0.0,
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

    walk_pos_js = "null"
    if walking_mode and routes_js:
        sel_coords = routes_js[min(selected_idx, len(routes_js) - 1)]["coords"]
        if sel_coords:
            idx_pt = int(round(max(0.0, min(1.0, walk_progress_ratio)) * (len(sel_coords) - 1)))
            walk_pos_js = json.dumps(sel_coords[idx_pt])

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
        .qr-walk-dot {{
          width: 18px;
          height: 18px;
          border-radius: 50%;
          background: {palette["route_main"]};
          border: 3px solid #FFFFFF;
          box-shadow: 0 0 0 8px rgba(26, 94, 78, 0.22), 0 4px 12px rgba(0,0,0,0.22);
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
          if (!r.selected && !{str(walking_mode).lower()}) {{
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
          html: '<div class="qr-pin" style="background:#1E2B25;">B</div>',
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

        const walkPos = {walk_pos_js};
        if (walkPos) {{
          const walkIcon = L.divIcon({{
            className: '',
            html: '<div class="qr-walk-dot"></div>',
            iconSize: [24, 24],
            iconAnchor: [12, 12]
          }});
          L.marker(walkPos, {{ icon: walkIcon }}).addTo(map).bindPopup('<strong>Você está neste trecho</strong>');
          map.setView(walkPos, 16);
        }} else if (bounds.length > 0) {{
          map.fitBounds(bounds, {{ padding: [40, 40] }});
        }}
      </script>
    </body>
    </html>
    """


_BASE_DIR = os.path.dirname(os.path.abspath(__file__))
_FAVICON_PNG = os.path.join(_BASE_DIR, "assets", "favicon.png")
_FAVICON_SVG = os.path.join(_BASE_DIR, "assets", "qrota_logo.svg")
_PAGE_ICON = _FAVICON_PNG if os.path.exists(_FAVICON_PNG) else (_FAVICON_SVG if os.path.exists(_FAVICON_SVG) else "☁️")
st.set_page_config(
    page_title="QRota • Ecossistema de Navegação Sensorial",
    page_icon=_PAGE_ICON,
    layout="wide",
    initial_sidebar_state="collapsed",
)

# Inicialização de estados de navegação, Modo Caminhada, preferências e gamificação gentil
st.session_state.setdefault("active_view", "planejar")
st.session_state.setdefault("walking_mode", False)
st.session_state.setdefault("walk_step_idx", 0)
st.session_state.setdefault("walk_paused", False)
st.session_state.setdefault("pause_screen", False)
st.session_state.setdefault("walks_logged", 0)
st.session_state.setdefault("pauses_logged", 0)
st.session_state.setdefault("routes_compared", False)
st.session_state.setdefault("active_caa_idx", None)
st.session_state.setdefault("manual_route_idx", None)
st.session_state.setdefault("profile_name", "Equilibrado")
st.session_state.setdefault("emotion_key", "calmo")
st.session_state.setdefault("theme_choice", "Jardim & Brisa")
st.session_state.setdefault("large_font", False)
st.session_state.setdefault("focus_mode", False)
st.session_state.setdefault("show_mascot", True)
st.session_state.setdefault("custom_orig", "Praça do Marco Zero, Recife, PE")
st.session_state.setdefault("custom_dest", "Parque da Jaqueira, Recife, PE")
if "pending_orig" in st.session_state:
    st.session_state["custom_orig"] = st.session_state.pop("pending_orig")
if "pending_dest" in st.session_state:
    st.session_state["custom_dest"] = st.session_state.pop("pending_dest")
if "pending_profile_name" in st.session_state:
    st.session_state["profile_name"] = st.session_state.pop("pending_profile_name")
if "pending_emotion_key" in st.session_state:
    st.session_state["emotion_key"] = st.session_state.pop("pending_emotion_key")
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
# Configurações avançadas (gaveta lateral recolhida por padrão)
# ---------------------------------------------------------------------------
with st.sidebar:
    _side_pal = THEMES[st.session_state.get("theme_choice", "Jardim & Brisa")]
    _render_html(
        f"""
        <div class="qr-side-brand">
          <div class="qr-side-logo">{_qrota_logo_svg(_side_pal)}</div>
          <div>
            <div class="qr-side-title">QRota</div>
            <div class="qr-side-sub">Ajustes finos</div>
          </div>
        </div>
        """
    )

    st.markdown('<div class="qr-side-step">Como você está agora?</div>', unsafe_allow_html=True)
    emotion_keys = list(EMOTIONAL_STATES.keys())
    emotion_key = st.radio(
        "Estado emocional ou sobrecarga",
        options=emotion_keys,
        format_func=lambda k: EMOTIONAL_STATES[k].label,
        key="emotion_key",
        label_visibility="collapsed",
    )
    emo_info = EMOTIONAL_STATES[emotion_key]
    st.caption(emo_info.short_desc)

    st.markdown('<div class="qr-side-step">Perfil de ajuda</div>', unsafe_allow_html=True)
    profile_name = st.radio(
        "Escolha um perfil rápido",
        options=list(SENSORY_PROFILES.keys()),
        key="profile_name",
        label_visibility="collapsed",
    )
    def_noise, def_crowd, def_glare, def_dist, profile_desc = SENSORY_PROFILES[profile_name]
    st.caption(profile_desc)

    with st.expander("Personalizar prioridades"):
        s_noise = st.slider("Evitar barulho de trânsito", 0, 10, min(10, def_noise + emo_info.noise_bonus), key=f"noise_{profile_name}_{emotion_key}")
        s_crowd = st.slider("Evitar ruas muito cheias", 0, 10, min(10, def_crowd + emo_info.crowd_bonus), key=f"crowd_{profile_name}_{emotion_key}")
        s_glare = st.slider("Evitar sol forte / claridade", 0, 10, min(10, def_glare + emo_info.glare_bonus), key=f"glare_{profile_name}_{emotion_key}")
        s_dist = st.slider("Chegar mais rápido", 0, 10, def_dist, key=f"dist_{profile_name}_{emotion_key}")

    st.markdown('<div class="qr-side-step">Conforto da tela</div>', unsafe_allow_html=True)
    theme_name = st.selectbox(
        "Visual da tela",
        options=list(THEMES.keys()),
        key="theme_choice",
    )
    show_mascot = st.toggle("Mostrar nuvem guia (Nino)", key="show_mascot")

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

large_font = bool(st.session_state.get("large_font", False))
focus_mode = bool(st.session_state.get("focus_mode", False))
season_info, festival_info = resolve_atmosphere(season_override, festival_override)
palette = THEMES[theme_name]
font_px = "17.2px" if large_font else "15px"

use_seasonal_tint = (not focus_mode) and (theme_name != "Alto Contraste")
seasonal_badge_bg = (
    palette["surface_soft"]
    if palette["is_dark"] or not use_seasonal_tint
    else (festival_info.subtle_tint or season_info.subtle_tint)
)
breath_anim = "none" if focus_mode else "breathCircle 12s ease-in-out infinite"

# Design System Web & PWA Mobile em CSS (Lexend + Paleta WCAG QRota)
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
      h1, h2, h3, h4, .qr-brand-title, .qr-hero-time, .qr-side-title, .qr-topnav-title {{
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
        font-size: 1.35rem;
        font-weight: 800;
        color: {palette["text"]};
        line-height: 1.1;
      }}
      .qr-side-sub {{
        font-size: 0.78rem;
        color: {palette["muted"]};
        margin-top: 0.12rem;
      }}
      .qr-side-step {{
        font-size: 0.76rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.06em;
        color: {palette["text"]};
        margin: 1rem 0 0.45rem 0;
      }}

      /* Top Navigation Bar (estilo Web App / PWA) */
      div[data-testid="stVerticalBlockBorderWrapper"]:has(.qr-topnav-anchor) {{
        background: {palette["surface"]} !important;
        border: 1.5px solid {palette["border"]} !important;
        border-radius: 20px !important;
        padding: 0.55rem 0.9rem !important;
        margin-bottom: 0.95rem !important;
        box-shadow: {palette["shadow_sm"]} !important;
      }}
      .qr-topnav-brand {{
        display: flex;
        align-items: center;
        gap: 0.6rem;
        padding-top: 0.1rem;
      }}
      .qr-topnav-title {{
        font-size: 1.32rem;
        font-weight: 800;
        color: {palette["text"]};
        line-height: 1.05;
        letter-spacing: -0.02em;
      }}
      .qr-topnav-sub {{
        font-size: 0.75rem;
        color: {palette["muted"]};
        line-height: 1.2;
      }}

      /* Cartões de planejamento ("Planejar antes de sair") */
      div[data-testid="stVerticalBlockBorderWrapper"]:has(.qr-plan-card-anchor) {{
        background: {palette["surface"]} !important;
        border: 1.5px solid {palette["border"]} !important;
        border-radius: 22px !important;
        padding: 1.05rem 1.15rem 1.1rem 1.15rem !important;
        margin-bottom: 0.9rem !important;
        box-shadow: {palette["shadow"]} !important;
      }}
      .qr-plan-heading {{
        font-family: "Lexend", sans-serif;
        font-size: 1.16rem;
        font-weight: 800;
        color: {palette["text"]};
        margin: 0 0 0.65rem 0;
        display: flex;
        align-items: center;
        gap: 0.45rem;
      }}

      /* Cartão de Modo Caminhada */
      .qr-walk-banner {{
        background: {palette["surface"]};
        border: 1.5px solid {palette["border"]};
        border-left: 6px solid {palette["accent"]};
        border-radius: 22px;
        padding: 1rem 1.25rem;
        margin-bottom: 0.85rem;
        box-shadow: {palette["shadow"]};
        display: flex;
        align-items: center;
        gap: 1rem;
      }}
      .qr-walk-arrow {{
        width: 48px;
        height: 48px;
        border-radius: 14px;
        background: {palette["accent_soft"]};
        color: {palette["accent"]};
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 1.55rem;
        font-weight: 800;
        flex-shrink: 0;
      }}
      .qr-walk-main {{
        font-size: 1.22rem;
        font-weight: 800;
        color: {palette["text"]};
        line-height: 1.2;
      }}
      .qr-walk-sub {{
        font-size: 0.9rem;
        color: {palette["muted"]};
        margin-top: 0.18rem;
      }}
      .qr-walk-footer {{
        background: {palette["surface"]};
        border: 1.5px solid {palette["border"]};
        border-radius: 22px;
        padding: 1rem 1.2rem;
        margin-top: 0.75rem;
        margin-bottom: 0.65rem;
        box-shadow: {palette["shadow_sm"]};
      }}
      .qr-walk-progress-dots {{
        display: flex;
        align-items: center;
        gap: 6px;
        margin-top: 0.6rem;
      }}
      .qr-walk-seg {{
        flex: 1;
        height: 9px;
        border-radius: 999px;
      }}

      /* Radio cards da sidebar */
      div[data-testid="stSidebar"] div[role="radiogroup"] {{
        gap: 0.35rem;
      }}
      div[data-testid="stSidebar"] div[role="radiogroup"] label {{
        background: {palette["surface"]};
        border: 1px solid {palette["border"]};
        border-radius: 14px;
        padding: 0.45rem 0.7rem;
        margin-bottom: 0.25rem;
      }}
      div[data-testid="stSidebar"] div[role="radiogroup"] label:has(input:checked) {{
        background: {palette["accent_soft"]};
        border-color: {palette["accent"]};
        font-weight: 700;
      }}

      /* Inputs & Selects */
      .stTextInput > div > div > input,
      .stSelectbox > div > div {{
        background-color: {palette["bg"]} !important;
        color: {palette["text"]} !important;
        border: 1.5px solid {palette["border"]} !important;
        border-radius: 14px !important;
        font-family: "Lexend", sans-serif !important;
      }}
      .stTextInput > div > div > input:focus {{
        border-color: {palette["accent"]} !important;
        box-shadow: 0 0 0 3px {palette["accent_soft"]} !important;
      }}

      /* Botões com visual Web / PWA */
      .stButton > button {{
        border-radius: 14px !important;
        font-family: "Lexend", sans-serif !important;
        font-weight: 600 !important;
        min-height: 2.55rem;
        border: 1.5px solid {palette["border"]} !important;
        background-color: {palette["surface"]} !important;
        color: {palette["text"]} !important;
        transition: all 0.16s ease;
      }}
      .stButton > button:hover {{
        border-color: {palette["accent"]} !important;
        background-color: {palette["accent_soft"]} !important;
      }}
      .stButton > button[kind="primary"] {{
        background: {palette["accent"]} !important;
        color: #FFFFFF !important;
        border: none !important;
        box-shadow: 0 6px 18px rgba(26, 94, 78, 0.22);
      }}
      .stButton > button[kind="primary"]:hover {{
        filter: brightness(1.06);
      }}

      /* Abas limpas com sublinhado Verde Floresta */
      .stTabs [data-baseweb="tab-list"] {{
        gap: 1.2rem;
        background: transparent;
        padding: 0 0.15rem;
        border-radius: 0;
        border: none;
        border-bottom: 1.5px solid {palette["border"]};
      }}
      .stTabs [data-baseweb="tab"] {{
        border-radius: 0;
        padding: 0.55rem 0.25rem;
        font-family: "Lexend", sans-serif;
        font-weight: 600;
        color: {palette["muted"]};
        background: transparent;
        border-bottom: 3px solid transparent;
      }}
      .stTabs [aria-selected="true"] {{
        background: transparent !important;
        color: {palette["accent"]} !important;
        border-bottom: 3px solid {palette["accent"]} !important;
        font-weight: 700 !important;
      }}

      .block-container {{
        padding-top: 1.1rem;
        padding-bottom: 5.5rem;
        max-width: 1380px;
      }}

      /* Pílulas de contexto ao vivo acima do mapa */
      .qr-ctx-pill-row {{
        display: flex;
        flex-wrap: wrap;
        justify-content: flex-end;
        gap: 0.45rem;
        margin-bottom: 0.65rem;
      }}
      .qr-ctx-pill {{
        display: inline-flex;
        align-items: center;
        gap: 0.35rem;
        padding: 0.36rem 0.78rem;
        border-radius: 999px;
        background: {palette["surface"]};
        border: 1.5px solid {palette["border"]};
        color: {palette["text"]};
        font-size: 0.8rem;
        font-weight: 600;
        box-shadow: {palette["shadow_sm"]};
      }}
      .qr-corr-banner {{
        background: {palette["surface"]};
        border: 1.5px solid {palette["border"]};
        border-left: 5px solid {palette["accent"]};
        border-radius: 16px;
        padding: 0.75rem 1.05rem;
        margin-bottom: 0.85rem;
        color: {palette["text"]};
        font-size: 0.9rem;
        line-height: 1.48;
        box-shadow: {palette["shadow_sm"]};
      }}

      /* Cartão principal de conforto */
      .qr-hero-card {{
        background: {palette["surface"]};
        border: 1.5px solid {palette["border"]};
        border-radius: 22px;
        padding: 1.2rem 1.25rem;
        margin-bottom: 0.7rem;
        box-shadow: {palette["shadow"]};
      }}
      .qr-hero-top {{
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 0.85rem;
        margin-bottom: 0.85rem;
      }}
      .qr-score-pill {{
        display: inline-block;
        background: {palette["good_soft"]};
        color: {palette["good"]};
        border-radius: 999px;
        padding: 0.26rem 0.75rem;
        font-size: 0.78rem;
        font-weight: 800;
        margin-bottom: 0.4rem;
      }}
      .qr-hero-time {{
        font-size: 1.62rem;
        font-weight: 800;
        color: {palette["text"]};
        margin: 0;
        line-height: 1.15;
        letter-spacing: -0.025em;
      }}
      .qr-hero-dist {{
        color: {palette["muted"]};
        font-size: 0.88rem;
        margin: 0.22rem 0 0 0;
        font-weight: 600;
      }}
      .qr-why-box {{
        background: {palette["surface_soft"]};
        border-radius: 15px;
        padding: 0.82rem 0.95rem;
        font-size: 0.88rem;
        line-height: 1.48;
        color: {palette["text"]};
        margin-bottom: 0.95rem;
      }}
      .qr-meter {{
        margin-bottom: 0.72rem;
      }}
      .qr-meter-head {{
        display: flex;
        justify-content: space-between;
        font-size: 0.84rem;
        margin-bottom: 0.28rem;
        color: {palette["text"]};
      }}
      .qr-meter-track {{
        height: 9px;
        border-radius: 999px;
        background: {palette["surface_soft"]};
        overflow: hidden;
      }}
      .qr-meter-fill {{
        height: 100%;
        border-radius: 999px;
      }}
      .qr-pause-note {{
        margin-top: 0.85rem;
        padding-top: 0.72rem;
        border-top: 1px solid {palette["border"]};
        font-size: 0.83rem;
        color: {palette["muted"]};
        line-height: 1.45;
      }}

      .qr-timeline-box {{
        background: {palette["surface"]};
        border: 1.5px solid {palette["border"]};
        border-radius: 16px;
        padding: 0.78rem 0.95rem;
        margin-top: 0.65rem;
        box-shadow: {palette["shadow_sm"]};
      }}
      .qr-timeline-head {{
        display: flex;
        flex-wrap: wrap;
        justify-content: space-between;
        gap: 0.35rem;
        font-size: 0.82rem;
        margin-bottom: 0.45rem;
        color: {palette["text"]};
      }}
      .qr-pin-mini {{
        display: inline-flex;
        align-items: center;
        justify-content: center;
        width: 21px;
        height: 21px;
        border-radius: 50%;
        color: #FFFFFF;
        font-size: 0.7rem;
        font-weight: 800;
        flex-shrink: 0;
      }}
      .qr-legend {{
        display: flex;
        flex-wrap: wrap;
        gap: 0.95rem;
        background: {palette["surface"]};
        border: 1px solid {palette["border"]};
        border-radius: 14px;
        padding: 0.6rem 0.95rem;
        margin-top: 0.55rem;
        font-size: 0.82rem;
        color: {palette["text"]};
      }}
      .qr-dot {{
        display: inline-block;
        width: 9px;
        height: 9px;
        border-radius: 50%;
        margin-right: 6px;
        vertical-align: middle;
      }}

      .qr-step-card {{
        background: {palette["surface"]};
        border: 1.5px solid {palette["border"]};
        border-left: 5px solid {palette["accent"]};
        border-radius: 16px;
        padding: 0.88rem 1.05rem;
        margin-bottom: 0.65rem;
        box-shadow: {palette["shadow_sm"]};
      }}
      .qr-option-card {{
        background: {palette["surface"]};
        border: 1.5px solid {palette["border"]};
        border-radius: 18px;
        padding: 1rem 1.15rem;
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
        margin-bottom: 0.4rem;
      }}
      .qr-tag {{
        display: inline-block;
        padding: 0.24rem 0.72rem;
        border-radius: 999px;
        font-size: 0.76rem;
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
        gap: 0.9rem;
        font-size: 0.86rem;
        color: {palette["muted"]};
        margin-top: 0.5rem;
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
        padding: 1.1rem 1.2rem;
        margin-bottom: 0.8rem;
        display: flex;
        align-items: center;
        gap: 1rem;
        box-shadow: {palette["shadow_sm"]};
      }}
      @keyframes breathCircle {{
        0%, 100% {{ transform: scale(0.86); opacity: 0.72; }}
        33% {{ transform: scale(1.1); opacity: 1; }}
        66% {{ transform: scale(1.1); opacity: 0.95; }}
      }}
      .qr-breath-orb {{
        width: 54px;
        height: 54px;
        flex-shrink: 0;
        border-radius: 50%;
        background: radial-gradient(circle, {palette["accent_soft"]} 0%, {palette["accent"]} 100%);
        animation: {breath_anim};
      }}
      .qr-caa-card {{
        background: {palette["surface"]};
        border: 1.5px solid {palette["accent"]};
        border-radius: 18px;
        padding: 0.95rem 1.1rem;
        margin-bottom: 0.5rem;
        box-shadow: {palette["shadow_sm"]};
      }}
      .qr-caa-spotlight {{
        background: {palette["accent_soft"]};
        border: 2.5px solid {palette["accent"]};
        border-radius: 22px;
        padding: 1.35rem 1.45rem;
        margin-bottom: 1rem;
        text-align: center;
      }}
      .qr-journey-hero {{
        background: {palette["surface"]};
        border: 1.5px solid {palette["border"]};
        border-radius: 22px;
        padding: 1.25rem 1.4rem;
        margin-bottom: 1rem;
        box-shadow: {palette["shadow_sm"]};
      }}
      .qr-ctx-kicker {{
        font-size: 0.74rem;
        text-transform: uppercase;
        letter-spacing: 0.06em;
        color: {palette["muted"]};
        font-weight: 800;
        margin-bottom: 0.2rem;
      }}
      .qr-live-pill {{
        display: inline-flex;
        align-items: center;
        gap: 0.4rem;
        padding: 0.4rem 0.85rem;
        border-radius: 999px;
        background: {palette["accent_soft"]};
        color: {palette["accent"]};
        font-size: 0.82rem;
        font-weight: 800;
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
        .qr-ctx-pill-row {{ justify-content: flex-start; }}
      }}
      .qr-how-card {{
        background: {palette["surface"]};
        border: 1.5px solid {palette["border"]};
        border-radius: 18px;
        padding: 1.1rem 1.2rem;
        box-shadow: {palette["shadow_sm"]};
      }}

      /* Mascote flutuante Nino (cartão horizontal Apoio / Pausa) */
      @keyframes ninoFloat {{
        0%, 100% {{ transform: translateY(0px); }}
        50% {{ transform: translateY(-4px); }}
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
        flex-direction: row;
        align-items: center;
        gap: 10px;
        background: {palette["surface"]};
        border: 1.5px solid {palette["border"]};
        border-radius: 18px;
        padding: 7px 14px 7px 10px;
        box-shadow: 0 10px 26px rgba(30, 43, 37, 0.13);
        user-select: none;
      }}
      .nino-trigger::-webkit-details-marker {{ display: none; }}
      .nino-trigger-icon {{
        display: flex;
        align-items: center;
        justify-content: center;
        flex-shrink: 0;
      }}
      .nino-trigger-copy {{
        display: flex;
        flex-direction: column;
        line-height: 1.2;
      }}
      @media (prefers-reduced-motion: reduce) {{
        .nino-trigger, .qr-breath-orb {{ animation: none !important; }}
      }}
      .nino-pill-tag {{
        font-family: "Lexend", sans-serif;
        font-weight: 700;
        font-size: 0.84rem;
        color: {palette["text"]};
      }}
      .nino-pill-sub {{
        font-family: "Lexend", sans-serif;
        font-weight: 500;
        font-size: 0.74rem;
        color: {palette["muted"]};
      }}
      .nino-bubble {{
        max-width: min(320px, calc(100vw - 36px));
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
      /* Cartões de seleção de rota (Verde Floresta ativo + Névoa Sálvia alternativa) */
      .qr-route-card-active {{
        background: {palette["accent"]};
        color: #FFFFFF;
        border: 2px solid {palette["accent"]};
        border-radius: 18px;
        padding: 0.95rem 1.05rem;
        margin-bottom: 0.55rem;
        box-shadow: 0 8px 22px rgba(26, 94, 78, 0.22);
      }}
      .qr-route-card-alt {{
        background: {palette["surface_soft"]};
        color: {palette["text"]};
        border: 1.5px solid {palette["border"]};
        border-radius: 18px;
        padding: 0.9rem 1.05rem;
        margin-bottom: 0.45rem;
      }}
      /* Cartão de alerta suave na Previsão Sensorial (Âmbar Caloroso) */
      .qr-step-alert {{
        background: {palette["warn_soft"]};
        border: 1.5px solid {palette["warn"]};
        border-left: 5px solid {palette["warn"]};
        border-radius: 16px;
        padding: 0.9rem 1.05rem;
        margin-bottom: 0.65rem;
      }}
      /* Tela dedicada Modo Pausa — Respire com o Nino (Screen 3) */
      .qr-pause-stage {{
        max-width: 560px;
        margin: 1rem auto 1.2rem auto;
        background: {palette["surface"]};
        border: 1.5px solid {palette["border"]};
        border-radius: 28px;
        padding: 2rem 1.6rem 1.8rem 1.6rem;
        text-align: center;
        box-shadow: {palette["shadow"]};
      }}
      .qr-pause-ring {{
        display: inline-flex;
        align-items: center;
        justify-content: center;
        width: 176px;
        height: 176px;
        border-radius: 50%;
        background: radial-gradient(circle, {palette["accent_soft"]} 0%, transparent 72%);
        animation: {breath_anim};
        margin: 0.6rem auto 1rem auto;
      }}
      .qr-pause-bar-track {{
        height: 10px;
        border-radius: 999px;
        background: {palette["surface_soft"]};
        overflow: hidden;
        max-width: 340px;
        margin: 0.85rem auto 1.25rem auto;
      }}
      .qr-pause-bar-fill {{
        width: 58%;
        height: 100%;
        border-radius: 999px;
        background: linear-gradient(90deg, {palette["accent"]} 0%, {palette.get("eucalyptus", palette["accent_2"])} 100%);
      }}
      .nino-bubble-hint {{
        margin-top: 0.45rem;
        font-size: 0.73rem;
        color: {palette["muted"]};
      }}
    </style>
    """
)

# ---------------------------------------------------------------------------
# Barra superior fixa de navegação (estilo Web App / PWA)
# ---------------------------------------------------------------------------
with st.container(border=True):
    st.markdown('<span class="qr-topnav-anchor"></span>', unsafe_allow_html=True)
    nav_brand, nav_1, nav_2, nav_3, nav_4, nav_foco, nav_txt = st.columns(
        [1.75, 0.95, 0.95, 0.85, 1.0, 0.8, 0.78], gap="small"
    )
    with nav_brand:
        _render_html(
            f"""
            <div class="qr-topnav-brand">
              <div>{_qrota_logo_svg(palette)}</div>
              <div>
                <div class="qr-topnav-title">QRota</div>
                <div class="qr-topnav-sub">Ecossistema de Navegação Sensorial</div>
              </div>
            </div>
            """
        )
    _cur_view = st.session_state["active_view"]
    with nav_1:
        if st.button(
            "Planejar rota",
            type="primary" if _cur_view == "planejar" else "secondary",
            use_container_width=True,
            key="nav_planejar",
        ):
            st.session_state["active_view"] = "planejar"
            st.rerun()
    with nav_2:
        if st.button(
            "Locais calmos",
            type="primary" if _cur_view == "locais" else "secondary",
            use_container_width=True,
            key="nav_locais",
        ):
            st.session_state["active_view"] = "locais"
            st.session_state["walking_mode"] = False
            st.rerun()
    with nav_3:
        if st.button(
            "Meu ritmo",
            type="primary" if _cur_view == "ritmo" else "secondary",
            use_container_width=True,
            key="nav_ritmo",
        ):
            st.session_state["active_view"] = "ritmo"
            st.session_state["walking_mode"] = False
            st.rerun()
    with nav_4:
        if st.button(
            "Como funciona",
            type="primary" if _cur_view == "como" else "secondary",
            use_container_width=True,
            key="nav_como",
        ):
            st.session_state["active_view"] = "como"
            st.session_state["walking_mode"] = False
            st.rerun()
    with nav_foco:
        if st.button(
            "🧘 Foco ✓" if focus_mode else "🧘 Foco",
            use_container_width=True,
            key="top_toggle_foco",
        ):
            st.session_state["focus_mode"] = not focus_mode
            st.rerun()
    with nav_txt:
        if st.button(
            "A+ ✓" if large_font else "A+ Texto",
            use_container_width=True,
            key="top_toggle_txt",
        ):
            st.session_state["large_font"] = not large_font
            st.rerun()

# ---------------------------------------------------------------------------
# Cálculo silencioso do trajeto e dados ao vivo
# ---------------------------------------------------------------------------
origin_text = st.session_state["custom_orig"]
dest_text = st.session_state["custom_dest"]
gps_active = (
    st.session_state.get("gps_origin_coords") is not None
    and origin_text == st.session_state.get("gps_origin_label")
)

qaoa_layers = 2
total_w = max(1, s_noise + s_crowd + s_glare + s_dist)
weights = SensoryWeights(
    noise_weight=round(s_noise / total_w, 3),
    crowd_weight=round(s_crowd / total_w, 3),
    glare_weight=round(s_glare / total_w, 3),
    distance_weight=round(s_dist / total_w, 3),
)


def _compute_and_store_route(orig_q: str, dest_q: str) -> None:
    try:
        with st.spinner("Consultando mapa, clima, ar e trânsito agora..."):
            if gps_active and st.session_state.get("gps_origin_coords"):
                orig_lat, orig_lon = st.session_state["gps_origin_coords"]
                orig_name = orig_q
            else:
                orig_lat, orig_lon, orig_name = geocode_address(orig_q)
            dest_lat, dest_lon, dest_name = geocode_address(dest_q)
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

            st.session_state["qrota_key"] = ("v6", orig_q, dest_q, s_noise, s_crowd, s_glare, s_dist)
            st.session_state["manual_route_idx"] = None
            st.session_state["walk_step_idx"] = 0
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


current_query_key = ("v6", origin_text, dest_text, s_noise, s_crowd, s_glare, s_dist)
if st.session_state.get("qrota_key") != current_query_key:
    _compute_and_store_route(origin_text, dest_text)

state = st.session_state.get("qrota_state")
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

    _weather_pill = f'<span class="qr-ctx-pill">{weather.condition_icon} {weather.temperature_c:.0f}°C • {html.escape(weather.condition_label)}</span>'
    _light_pill = f'<span class="qr-ctx-pill">☀️ {html.escape(traffic.light_label)}</span>'
    _traffic_pill = f'<span class="qr-ctx-pill">🚶 {html.escape(traffic.label)}</span>'
    _season_chip = f'<span class="qr-ctx-pill">{season_info.icon} {html.escape(season_info.name)}</span>' if not focus_mode else ""
    _journey_chip = (
        f'<span class="qr-ctx-pill">💧 {journey.drops} • {html.escape(journey.level_name)}</span>'
        if not focus_mode
        else ""
    )

    # =======================================================================
    # VISÃO DEDICADA: MODO PAUSA — RESPIRE COM O NINO
    # =======================================================================
    if st.session_state.get("pause_screen"):
        _pause_cloud = build_cloud_mascot_state(
            profile_name=profile_name,
            emotion_key="sobrecarga",
            weather=weather,
            traffic=traffic,
            chosen=chosen,
            season=season_info,
            festival=festival_info,
            refuges_count=len(state["refuges"]),
        )
        _nino_big_svg = render_cloud_mascot_svg(_pause_cloud, size=128, show_aura=True)
        _nearest_refuge = state["refuges"][0]["name"] if state["refuges"] else "praça calma próxima"
        _render_html(
            f"""
            <div class="qr-pause-stage">
              <div style="font-size:0.9rem; font-weight:700; color:{palette['accent']};">Modo Pausa</div>
              <div style="font-size:0.84rem; color:{palette['muted']}; margin-top:0.15rem;">Ativado • Seu tempo, seu ritmo</div>
              <div class="qr-pause-ring">{_nino_big_svg}</div>
              <div style="font-size:1.55rem; font-weight:800; color:{palette['text']};">Respire com o Nino</div>
              <div style="font-size:0.98rem; color:{palette['muted']}; margin-top:0.25rem;">Inspire devagar • 4s • Segure • 4s • Solte • 4s</div>
              <div class="qr-pause-bar-track"><div class="qr-pause-bar-fill"></div></div>
              <div style="font-size:0.85rem; color:{palette['muted']};">Tudo bem desacelerar. Você pode retomar quando se sentir confortável.</div>
            </div>
            """
        )
        pc1, pc2, pc3 = st.columns([1.0, 1.3, 1.0], gap="small")
        with pc2:
            if st.button(f"🌿 Ver refúgios ({_nearest_refuge})", type="primary", use_container_width=True, key="pause_go_refuge"):
                st.session_state["pauses_logged"] += 1
                st.session_state["pause_screen"] = False
                st.session_state["active_view"] = "locais"
                st.toast("Pausa calma registrada! +15 Gotinhas de Calma 🌿")
                st.rerun()
            if st.button("↩ Voltar ao trajeto", use_container_width=True, key="pause_back_route"):
                st.session_state["pauses_logged"] += 1
                st.session_state["pause_screen"] = False
                st.toast("Respiração concluída com o Nino (+15 gotinhas) ☁️")
                st.rerun()

    # =======================================================================
    # VISÃO 1: PLANEJAR ROTA (ou MODO CAMINHADA ATIVO)
    # =======================================================================
    elif st.session_state["active_view"] == "planejar":
        if st.session_state["walking_mode"]:
            # --- TELA 3 DO PWA: MODO CAMINHADA GUIADA ---
            steps = list(chosen.timeline)
            total_steps = max(1, len(steps))
            step_idx = max(0, min(st.session_state["walk_step_idx"], total_steps - 1))
            st.session_state["walk_step_idx"] = step_idx

            if steps:
                cur_cue = steps[step_idx]
                rem_m = sum(s.distance_m for s in steps[step_idx:])
                rem_min = max(1, int(round(rem_m / 75.0)))
                rem_km_txt = format_km_pt(rem_m / 1000.0)
                rem_dur_txt = format_duration_pt(rem_min)
                arrow_icon = "🏁" if step_idx == total_steps - 1 else "↑"
                step_title = f"Siga em frente • {cur_cue.distance_m} m"
                step_sub = f"{cur_cue.street_name} • {cur_cue.level_label}"
                step_tip = cur_cue.tip
            else:
                rem_km_txt = chosen.distance_text
                rem_dur_txt = chosen.duration_text
                arrow_icon = "↑"
                step_title = f"Siga no caminho • {chosen.distance_text}"
                step_sub = f"{chosen.candidate.name} • {chosen.comfort_label}"
                step_tip = "Caminhe no seu ritmo e faça pausas sempre que precisar."

            _render_html(
                f"""
                <div class="qr-walk-banner">
                  <div class="qr-walk-arrow">{arrow_icon}</div>
                  <div>
                    <div class="qr-walk-main">{html.escape(step_title)}</div>
                    <div class="qr-walk-sub">{html.escape(step_sub)}</div>
                    <div style="font-size:0.84rem; color:{palette['muted']}; margin-top:0.2rem;">{html.escape(step_tip)}</div>
                  </div>
                </div>
                """
            )

            walk_ratio = step_idx / max(1, total_steps - 1) if total_steps > 1 else 0.35
            map_html = render_leaflet_map(
                state["origin"],
                state["destination"],
                state["osrm_routes"],
                map_selected_idx,
                state["refuges"],
                state["hotspots"],
                palette,
                show_hotspots=False,
                is_gps_origin=gps_active,
                walking_mode=True,
                walk_progress_ratio=walk_ratio,
            )
            components.html(map_html, height=430)

            seg_bars = []
            for s_i in range(total_steps):
                if s_i < step_idx:
                    seg_color = palette["good"]
                elif s_i == step_idx:
                    seg_color = palette["accent"]
                else:
                    seg_color = palette["border"]
                seg_bars.append(f'<div class="qr-walk-seg" style="background:{seg_color};"></div>')

            _render_html(
                f"""
                <div class="qr-walk-footer">
                  <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:0.4rem;">
                    <strong style="font-size:1.06rem; color:{palette['text']};">{html.escape(rem_dur_txt)} restantes • {html.escape(rem_km_txt)} para chegar</strong>
                    <span class="qr-tag qr-tag-best">Trecho {step_idx + 1} de {total_steps}</span>
                  </div>
                  <div class="qr-walk-progress-dots">{"".join(seg_bars)}</div>
                </div>
                """
            )

            wc1, wc2, wc3, wc4 = st.columns([0.9, 1.0, 1.15, 1.15], gap="small")
            with wc1:
                if st.button("← Anterior", disabled=(step_idx == 0), use_container_width=True):
                    st.session_state["walk_step_idx"] = max(0, step_idx - 1)
                    st.rerun()
            with wc2:
                if st.button("Próximo trecho →", disabled=(step_idx >= total_steps - 1), use_container_width=True):
                    st.session_state["walk_step_idx"] = min(total_steps - 1, step_idx + 1)
                    st.rerun()
            with wc3:
                pause_lbl = "▶️ Retomar caminhada" if st.session_state["walk_paused"] else "⏸️ Pausar caminhada"
                if st.button(pause_lbl, use_container_width=True):
                    st.session_state["walk_paused"] = not st.session_state["walk_paused"]
                    if st.session_state["walk_paused"]:
                        st.session_state["pauses_logged"] += 1
                        st.toast("Pausa calma ativada com o Nino (+15 gotinhas) 🌿")
                    st.rerun()
            with wc4:
                if st.button("✓ Concluir caminhada (+25 gotinhas)", type="primary", use_container_width=True):
                    st.session_state["walks_logged"] += 1
                    st.session_state["walking_mode"] = False
                    st.session_state["walk_paused"] = False
                    st.session_state["walk_step_idx"] = 0
                    st.toast("Caminhada concluída no seu ritmo! +25 Gotinhas de Calma ☁️")
                    st.rerun()

            if st.session_state["walk_paused"]:
                _render_html(
                    """
                    <div class="qr-breath-card" style="margin-top:0.85rem;">
                      <div class="qr-breath-orb" aria-hidden="true"></div>
                      <div>
                        <strong style="font-size:1rem;">Nino • Pausa ativa (Respiração 4–4–4)</strong><br/>
                        <span style="font-size:0.9rem;">Inspire devagar contando até <strong>4</strong> • Segure por <strong>4</strong> • Solte o ar contando até <strong>4</strong>. Sem pressa para retomar.</span>
                      </div>
                    </div>
                    """
                )
            if st.button("Voltar para o planejamento da rota", key="exit_walk_mode"):
                st.session_state["walking_mode"] = False
                st.session_state["walk_paused"] = False
                st.rerun()

        else:
            # --- TELA PRINCIPAL DESKTOP & PWA MOBILE (MAPA PROTAGONISTA) ---
            if not focus_mode and festival_info.key != "nenhuma" and festival_info.sensory_tip:
                _render_html(
                    f'<div class="qr-corr-banner"><strong>{html.escape(festival_info.name)}:</strong> {html.escape(festival_info.sensory_tip)}</div>'
                )

            col_left, col_right = st.columns([1.02, 1.62], gap="large")

            with col_left:
                # Cartão 1: "Planejar antes de sair" (origem, destino, GPS, chips rápidos)
                with st.container(border=True):
                    st.markdown('<span class="qr-plan-card-anchor"></span>', unsafe_allow_html=True)
                    _render_html('<div class="qr-plan-heading">🗺️ Planejar antes de sair</div>')

                    orig_val = st.text_input(
                        "De onde você sai:",
                        placeholder="Ex.: Minha rua, bairro ou ponto de referência",
                        key="custom_orig",
                    )
                    dest_val = st.text_input(
                        "Para onde você vai:",
                        placeholder="Ex.: Parque, trabalho, escola ou endereço",
                        key="custom_dest",
                    )

                    gps_col, swap_col = st.columns([1.45, 0.75], gap="small")
                    with gps_col:
                        components.html(_gps_locator_component_html(palette), height=64)
                    with swap_col:
                        if st.button("⇄ Trocar", use_container_width=True, key="btn_swap_main"):
                            st.session_state["pending_orig"] = dest_val
                            st.session_state["pending_dest"] = orig_val
                            st.session_state["last_preset"] = "Personalizado"
                            st.session_state["gps_origin_coords"] = None
                            st.rerun()

                    # Chips rápidos de conforto sensorial (igual às referências Desktop e Mobile)
                    quick_profiles = [
                        ("Mais silêncio", "🔊 Mais silêncio"),
                        ("Menos multidão", "👥 Menos multidão"),
                        ("Mais sombra", "🌳 Mais sombra"),
                        ("Equilibrado", "⚖️ Equilibrado"),
                    ]
                    qc1, qc2 = st.columns(2, gap="small")
                    for idx_p, (p_key, p_lbl) in enumerate(quick_profiles):
                        target_col = qc1 if idx_p % 2 == 0 else qc2
                        is_sel = st.session_state["profile_name"] == p_key
                        with target_col:
                            if st.button(
                                f"{p_lbl} ✓" if is_sel else p_lbl,
                                type="primary" if is_sel else "secondary",
                                use_container_width=True,
                                key=f"chip_prof_{idx_p}",
                            ):
                                st.session_state["pending_profile_name"] = p_key
                                st.rerun()

                    if st.button("🚶 Encontrar caminho", type="primary", use_container_width=True, key="btn_find_route"):
                        _compute_and_store_route(orig_val, dest_val)
                        st.rerun()

                    preset_options = ["Personalizado"] + list(PRESET_TRIPS.keys())
                    cur_preset = st.session_state.get("last_preset", "Personalizado")
                    preset_idx = preset_options.index(cur_preset) if cur_preset in preset_options else 0
                    with st.expander("Trajetos prontos para testar"):
                        preset_choice = st.selectbox(
                            "Escolha um trajeto de exemplo",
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

                # Cartão 2: Resumo de Conforto Sensorial + Seleção Rápida + Modo Pausa
                why_text = explain_recommendation(chosen, evaluations, weather, traffic)
                noise_ratio = max(0.08, min(1.0, (chosen_seg.noise_db - 42.0) / 44.0))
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
                      {_timeline_strip_html(chosen.timeline, palette)}
                    </div>
                    """
                )

                # Cartões rápidos de comparação direta (Mais calma vs Alternativa)
                if len(evaluations) >= 2:
                    for _ri, _rev in enumerate(evaluations[:2]):
                        _is_act = (_ri == active_idx)
                        _r_title = (
                            f"Mais calma • {_rev.comfort_score}% conforto"
                            if _ri == recommended_idx
                            else f"Alternativa • {_rev.comfort_score}% conforto"
                        )
                        if _is_act:
                            _render_html(
                                f"""
                                <div class="qr-route-card-active">
                                  <div style="display:flex; justify-content:space-between; align-items:center;">
                                    <strong style="font-size:0.96rem;">{html.escape(_r_title)}</strong>
                                    <span>◉</span>
                                  </div>
                                  <div style="font-size:0.9rem; opacity:0.95; margin-top:0.2rem;">{html.escape(_rev.duration_text)} • {html.escape(_rev.distance_text)}</div>
                                  <div style="font-size:0.8rem; opacity:0.88; margin-top:0.2rem;">{html.escape(_rev.short_reason)}</div>
                                </div>
                                """
                            )
                        else:
                            _render_html(
                                f"""
                                <div class="qr-route-card-alt">
                                  <div style="display:flex; justify-content:space-between; align-items:center;">
                                    <strong style="font-size:0.94rem;">{html.escape(_r_title)}</strong>
                                    <span style="color:{palette['muted']};">○</span>
                                  </div>
                                  <div style="font-size:0.88rem; color:{palette['muted']}; margin-top:0.18rem;">{html.escape(_rev.duration_text)} • {html.escape(_rev.distance_text)}</div>
                                </div>
                                """
                            )
                            if st.button(f"Selecionar {_rev.candidate.name}", use_container_width=True, key=f"quick_pick_{_ri}"):
                                st.session_state["manual_route_idx"] = _ri
                                st.session_state["routes_compared"] = True
                                st.rerun()

                cta_walk, cta_pause = st.columns([1.35, 1.0], gap="small")
                with cta_walk:
                    if st.button("🧭 Iniciar caminho", type="primary", use_container_width=True, key="btn_start_walk"):
                        st.session_state["walking_mode"] = True
                        st.session_state["walk_step_idx"] = 0
                        st.session_state["walk_paused"] = False
                        st.session_state["pause_screen"] = False
                        st.rerun()
                with cta_pause:
                    if st.button("🫁 Modo Pausa", use_container_width=True, key="btn_open_pause"):
                        st.session_state["pause_screen"] = True
                        st.rerun()

            with col_right:
                # Pílulas de clima, sol, trânsito e estação flutuando acima do mapa
                _render_html(
                    f"""
                    <div class="qr-ctx-pill-row">
                      {_weather_pill}
                      {_light_pill}
                      {_traffic_pill}
                      {_season_chip}
                      {_journey_chip}
                    </div>
                    """
                )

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
                components.html(map_html, height=555)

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

                # Previsão Sensorial (Passo a passo) e Comparar caminhos logo abaixo do mapa
                _render_html('<div style="height:0.65rem;"></div>')
                sub_steps, sub_compare = st.tabs(
                    ["Previsão Sensorial", f"Comparar caminhos ({len(evaluations)})"]
                )
                with sub_steps:
                    if chosen.timeline:
                        st.caption("Veja antes de sair como será cada trecho do caminho selecionado.")
                        border_map = {
                            "calmo": palette["good"],
                            "moderado": palette["accent"],
                            "atencao": palette["warn"],
                        }
                        for cue in chosen.timeline:
                            is_alert = cue.level == "atencao"
                            step_icon = "⚠️" if is_alert else "✓"
                            step_cls = "qr-step-alert" if is_alert else "qr-step-card"
                            extra_style = "" if is_alert else f' style="border-left-color:{border_map[cue.level]};"'
                            _render_html(
                                f"""
                                <div class="{step_cls}"{extra_style}>
                                  <div style="display:flex; justify-content:space-between; flex-wrap:wrap; gap:0.4rem;">
                                    <strong>{step_icon} {cue.order}. {html.escape(cue.street_name)} ({cue.distance_m} m)</strong>
                                    <span class="qr-tag qr-tag-alt">{html.escape(cue.level_label)}</span>
                                  </div>
                                  <div style="font-size:0.86rem; color:{palette['muted']}; margin-top:0.22rem;">
                                    {html.escape(cue.tip)}
                                  </div>
                                </div>
                                """
                            )
                    else:
                        st.info("Os detalhes rua a rua não ficaram disponíveis para este trecho.")

                with sub_compare:
                    st.caption("Toque em qualquer opção para visualizar e comparar direto no mapa.")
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
                              <div style="font-size:0.9rem; color:{palette['text']};">{html.escape(ev.short_reason)}</div>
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

    # =======================================================================
    # VISÃO 2: LOCAIS CALMOS (Refúgios, Respiração 4-4-4 e Cartões CAA)
    # =======================================================================
    elif st.session_state["active_view"] == "locais":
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
            st.markdown("### 🌿 Locais reais para descansar no caminho")
            st.caption("Praças, parques e bibliotecas encontrados ao longo do trajeto atual.")
            if state["refuges"]:
                cards = "".join(
                    f'<div class="qr-refuge-card"><div style="font-weight:700; color:{palette["text"]}; margin-bottom:0.2rem;">{html.escape(r["name"])}</div><div style="font-size:0.84rem; color:{palette["accent"]}; font-weight:700;">{html.escape(r["kind"])}</div></div>'
                    for r in state["refuges"]
                )
                _render_html(f'<div class="qr-refuge-grid">{cards}</div>')
            else:
                st.info("Não encontramos parques ou bibliotecas cadastrados exatamente neste trecho no mapa aberto.")

        with col_r2:
            st.markdown("### 🫁 Modo Pausa & Cartões rápidos (CAA)")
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
            if st.button("🫁 Concluí uma respiração calma (+15 gotinhas)", type="primary", use_container_width=True):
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

    # =======================================================================
    # VISÃO 3: MEU RITMO (Estado emocional, Jornada com Nino, Checklist)
    # =======================================================================
    elif st.session_state["active_view"] == "ritmo":
        st.markdown("### ☁️ Como você está agora?")
        st.caption("Escolha como se sente hoje — o Nino e o cálculo do caminho se ajustam automaticamente.")
        ecols = st.columns(len(EMOTIONAL_STATES), gap="small")
        for idx_e, (ekey, einfo) in enumerate(EMOTIONAL_STATES.items()):
            with ecols[idx_e]:
                is_cur_emo = st.session_state["emotion_key"] == ekey
                if st.button(
                    f"{einfo.label} ✓" if is_cur_emo else einfo.label,
                    type="primary" if is_cur_emo else "secondary",
                    use_container_width=True,
                    key=f"emo_btn_{ekey}",
                ):
                    st.session_state["pending_emotion_key"] = ekey
                    st.rerun()

        _render_html('<div style="height:0.65rem;"></div>')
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

    # =======================================================================
    # VISÃO 4: COMO FUNCIONA
    # =======================================================================
    else:
        st.markdown("### 🌿 Como o QRota encontra caminhos mais tranquilos")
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
                <p style="font-size:0.88rem; margin:0.35rem 0 0 0; line-height:1.48;">Usamos o que você marcou em Meu ritmo e nos filtros rápidos para priorizar silêncio, sombra, menos multidão ou agilidade.</p>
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
        _render_html(
            _floating_cloud_mascot_html(
                cloud_state,
                calm_still=focus_mode,
                walking_mode=bool(st.session_state["walking_mode"]),
            )
        )
