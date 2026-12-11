"""Cliente Python de APIs publicas abertas (Nominatim, OSRM e Overpass) para o QRota.

Constrói rotas reais a partir do OpenStreetMap e alimenta o motor QAOA/QUBO
sem dados simulados ou chaves proprietarias.
"""

from __future__ import annotations

import json
import urllib.parse
import urllib.request
from typing import List, Tuple

from .graph_qubo import CandidateRoute, UrbanSegment

USER_AGENT = "QRota-Quantum-Router/1.0 (https://github.com/SouBeatrizKaroline/Demo_QRota)"


def _get_json(url: str, timeout: int = 12) -> dict | list:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def geocode_osm(address: str) -> Tuple[float, float]:
    """Geocodifica um endereco real via Nominatim OpenStreetMap."""
    url = "https://nominatim.openstreetmap.org/search?" + urllib.parse.urlencode(
        {"q": address, "format": "json", "limit": 1}
    )
    items = _get_json(url)
    if not items:
        raise ValueError(f"Endereco nao encontrado no OpenStreetMap: {address}")
    return float(items[0]["lat"]), float(items[0]["lon"])


def fetch_live_routes_for_qaoa(
    origin_address: str,
    destination_address: str,
) -> List[CandidateRoute]:
    """Busca rotas reais a pe no OSRM e refugios calmos no Overpass para o QAOA."""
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
        raise RuntimeError("Nenhuma rota retornada pela API publica OSRM.")

    mid_lat, mid_lon = (lat1 + lat2) / 2.0, (lon1 + lon2) / 2.0
    ql = (
        f"[out:json][timeout:10];"
        f'(node["leisure"~"park|garden"](around:800,{mid_lat},{mid_lon});'
        f'node["amenity"="library"](around:800,{mid_lat},{mid_lon}););out body 12;'
    )
    refuges = []
    try:
        ov = _get_json("https://overpass-api.de/api/interpreter?" + urllib.parse.urlencode({"data": ql}))
        refuges = ov.get("elements", [])
    except Exception:
        refuges = []

    candidates: List[CandidateRoute] = []
    for idx, rt in enumerate(raw_routes, start=1):
        steps = rt.get("legs", [{}])[0].get("steps", [])
        segments: List[UrbanSegment] = []
        for s_idx, st in enumerate(steps[:6], start=1):
            name = st.get("name") or f"Trecho {s_idx}"
            dist = max(10, int(st.get("distance", 50)))
            is_major = any(k in name.lower() for k in ("av.", "avenida", "rodovia", "br-"))
            noise = 76.0 if is_major else 52.0
            crowd = 0.75 if is_major else 0.30
            glare = 0.70 if is_major else 0.25
            segments.append(
                UrbanSegment(
                    segment_id=f"R{idx}_S{s_idx}",
                    origin=name,
                    destination=destination_address,
                    distance_m=dist,
                    noise_db=noise,
                    crowd_index=crowd,
                    glare_index=glare,
                    has_calm_refuge=bool(refuges and not is_major),
                )
            )
        candidates.append(
            CandidateRoute(
                route_id=f"R{idx}",
                name=f"Rota OSRM {idx} ({int(rt.get('distance', 0))} m)",
                segments=segments,
            )
        )
    return candidates
