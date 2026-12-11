"""Cliente Python de APIs públicas abertas (Nominatim, OSRM, Overpass e Open-Meteo) para o QRota.

Constrói rotas reais correlacionadas com clima, UV, qualidade do ar e trânsito em tempo real
para alimentar o motor QAOA/QUBO sem chaves proprietárias.
"""

from __future__ import annotations

import json
import urllib.parse
import urllib.request
from typing import List, Tuple

from .graph_qubo import CandidateRoute
from .realtime_context import (
    USER_AGENT,
    evaluate_osrm_route,
    fetch_realtime_weather,
    infer_traffic_context,
)


def _get_json(url: str, timeout: int = 12) -> dict | list:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def geocode_osm(address: str) -> Tuple[float, float]:
    """Geocodifica um endereço real via Nominatim OpenStreetMap."""
    url = "https://nominatim.openstreetmap.org/search?" + urllib.parse.urlencode(
        {"q": address, "format": "json", "limit": 1}
    )
    items = _get_json(url)
    if not items:
        raise ValueError(f"Endereço não encontrado no OpenStreetMap: {address}")
    return float(items[0]["lat"]), float(items[0]["lon"])


def fetch_live_routes_for_qaoa(
    origin_address: str,
    destination_address: str,
) -> List[CandidateRoute]:
    """Busca rotas reais a pé no OSRM, refúgios no Overpass e clima/ar na Open-Meteo."""
    lat1, lon1 = geocode_osm(origin_address)
    lat2, lon2 = geocode_osm(destination_address)

    osrm_url = (
        f"https://router.project-osrm.org/route/v1/foot/"
        f"{lon1},{lat1};{lon2},{lat2}"
        f"?alternatives=true&overview=full&geometries=geojson&steps=true"
    )
    osrm = _get_json(osrm_url)
    raw_routes = osrm.get("routes", [])
    if not raw_routes:
        raise RuntimeError("Nenhuma rota retornada pela API pública OSRM.")

    mid_lat, mid_lon = (lat1 + lat2) / 2.0, (lon1 + lon2) / 2.0
    ql = (
        f"[out:json][timeout:10];("
        f'node["leisure"~"park|garden"](around:900,{mid_lat},{mid_lon});'
        f'node["amenity"="library"](around:900,{mid_lat},{mid_lon});'
        f'node["highway"~"traffic_signals|bus_stop"](around:900,{mid_lat},{mid_lon});'
        f");out body 30;"
    )
    refuges = []
    hotspots = []
    try:
        ov = _get_json("https://overpass-api.de/api/interpreter?" + urllib.parse.urlencode({"data": ql}))
        for el in ov.get("elements", []):
            lat = el.get("lat")
            lon = el.get("lon")
            if lat is None or lon is None:
                continue
            tags = el.get("tags", {})
            if tags.get("highway") in ("traffic_signals", "bus_stop"):
                hotspots.append({"name": tags.get("name") or "Cruzamento", "lat": float(lat), "lon": float(lon)})
            else:
                refuges.append({"name": tags.get("name") or "Área verde", "lat": float(lat), "lon": float(lon)})
    except Exception:
        refuges, hotspots = [], []

    weather = fetch_realtime_weather(mid_lat, mid_lon)
    traffic = infer_traffic_context(weather, hotspot_count=len(hotspots))

    return [
        evaluate_osrm_route(idx, rt, refuges, hotspots, weather, traffic).candidate
        for idx, rt in enumerate(raw_routes)
    ]
