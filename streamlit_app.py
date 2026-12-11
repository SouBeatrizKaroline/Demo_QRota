"""Interface Streamlit do QRota com APIs publicas abertas (OSM, Nominatim, OSRM, Overpass) e Qiskit QAOA."""

from __future__ import annotations

import json
import urllib.parse
import urllib.request
from typing import Any, Dict, List, Tuple

import streamlit as st
import streamlit.components.v1 as components

from src.graph_qubo import CandidateRoute, SensoryWeights, UrbanSegment
from src.qaoa_router import QISKIT_AVAILABLE, optimize_calm_route_qaoa

try:
    import qiskit  # type: ignore

    QISKIT_VERSION = getattr(qiskit, "__version__", "ativo")
except ImportError:
    QISKIT_VERSION = "indisponivel"

USER_AGENT = "QRota-Accessible-Router/1.0 (https://github.com/SouBeatrizKaroline/Demo_QRota)"


def _http_get_json(url: str, timeout: int = 12) -> Any:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


@st.cache_data(ttl=600)
def geocode_address(query: str) -> Tuple[float, float, str]:
    encoded = urllib.parse.urlencode({"q": query, "format": "json", "limit": 1})
    data = _http_get_json(f"https://nominatim.openstreetmap.org/search?{encoded}")
    if not data:
        raise ValueError(f"Endereco nao encontrado no Nominatim: {query}")
    item = data[0]
    return float(item["lat"]), float(item["lon"]), str(item.get("display_name", query))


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
        raise ValueError("Nenhuma rota retornada pelo OSRM para os pontos informados.")
    return routes


@st.cache_data(ttl=600)
def fetch_calm_refuges(center_lat: float, center_lon: float, radius_m: int = 900) -> List[Dict[str, Any]]:
    overpass_query = (
        f"[out:json][timeout:10];"
        f"(node(around:{radius_m},{center_lat},{center_lon})[leisure=park];"
        f"node(around:{radius_m},{center_lat},{center_lon})[amenity=library];"
        f"way(around:{radius_m},{center_lat},{center_lon})[leisure=park];);"
        f"out center 15;"
    )
    encoded = urllib.parse.urlencode({"data": overpass_query})
    try:
        data = _http_get_json(f"https://overpass-api.de/api/interpreter?{encoded}", timeout=12)
    except Exception:
        return []
    refuges = []
    for el in data.get("elements", []):
        lat = el.get("lat") or el.get("center", {}).get("lat")
        lon = el.get("lon") or el.get("center", {}).get("lon")
        name = el.get("tags", {}).get("name") or "Area verde ou espaco calmo"
        kind = el.get("tags", {}).get("amenity") or el.get("tags", {}).get("leisure") or "refugio"
        if lat is not None and lon is not None:
            refuges.append({"name": name, "kind": kind, "lat": float(lat), "lon": float(lon)})
    return refuges


def _estimate_route_sensory_profile(
    idx: int, osrm_route: Dict[str, Any], refuges: List[Dict[str, Any]]
) -> CandidateRoute:
    distance_m = int(round(float(osrm_route.get("distance", 1000.0))))
    legs = osrm_route.get("legs", [])
    steps = legs[0].get("steps", []) if legs else []
    major_roads = sum(
        1
        for s in steps
        if any(
            kw in str(s.get("name", "")).lower()
            for kw in ("avenida", "av.", "rodovia", "br-", "expresso", "viaduto", "marginal")
        )
    )
    ratio_major = major_roads / max(len(steps), 1)
    coords = osrm_route.get("geometry", {}).get("coordinates", [])

    has_refuge = False
    for r in refuges:
        for lon, lat in coords[:: max(1, len(coords) // 25)]:
            if abs(lat - r["lat"]) < 0.0025 and abs(lon - r["lon"]) < 0.0025:
                has_refuge = True
                break
        if has_refuge:
            break

    noise_db = round(50.0 + 34.0 * ratio_major + (0.0 if has_refuge else 4.0), 1)
    crowd_index = round(min(1.0, 0.22 + 0.62 * ratio_major), 2)
    glare_index = round(min(1.0, 0.18 + 0.55 * ratio_major), 2)

    segment = UrbanSegment(
        segment_id=f"SEG-{idx + 1}",
        origin="Origem",
        destination="Destino",
        distance_m=distance_m,
        noise_db=noise_db,
        crowd_index=crowd_index,
        glare_index=glare_index,
        has_calm_refuge=has_refuge,
    )
    return CandidateRoute(
        route_id=f"R{idx + 1}",
        name=f"Rota OSRM {idx + 1} ({distance_m} m)",
        segments=[segment],
    )


def render_leaflet_map(
    origin: Tuple[float, float],
    destination: Tuple[float, float],
    osrm_routes: List[Dict[str, Any]],
    selected_idx: int,
    refuges: List[Dict[str, Any]],
) -> str:
    routes_js = []
    for i, r in enumerate(osrm_routes):
        coords_latlon = [[lat, lon] for lon, lat in r["geometry"]["coordinates"]]
        routes_js.append(
            {
                "coords": coords_latlon,
                "selected": i == selected_idx,
                "label": f"Rota {i + 1} ({int(round(r['distance']))} m)",
            }
        )

    center_lat = (origin[0] + destination[0]) / 2.0
    center_lon = (origin[1] + destination[1]) / 2.0

    return f"""
    <!DOCTYPE html>
    <html>
    <head>
      <meta charset="utf-8" />
      <link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css" />
      <script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
      <style>
        html, body, #map {{ height: 100%; width: 100%; margin: 0; padding: 0; border-radius: 12px; }}
      </style>
    </head>
    <body>
      <div id="map"></div>
      <script>
        const map = L.map('map').setView([{center_lat}, {center_lon}], 15);
        L.tileLayer('https://{{s}}.tile.openstreetmap.org/{{z}}/{{x}}/{{y}}.png', {{
          attribution: '&copy; OpenStreetMap contributors'
        }}).addTo(map);

        const routes = {json.dumps(routes_js)};
        const bounds = [];
        routes.forEach((r) => {{
          const poly = L.polyline(r.coords, {{
            color: r.selected ? '#0f766e' : '#d97706',
            weight: r.selected ? 6 : 4,
            opacity: r.selected ? 0.95 : 0.65,
            dashArray: r.selected ? null : '8, 8'
          }}).addTo(map);
          poly.bindPopup(r.selected ? r.label + ' (Selecionada pelo QAOA)' : r.label);
          r.coords.forEach(c => bounds.push(c));
        }});

        L.marker([{origin[0]}, {origin[1]}]).addTo(map).bindPopup('Origem');
        L.marker([{destination[0]}, {destination[1]}]).addTo(map).bindPopup('Destino');

        const refuges = {json.dumps(refuges)};
        refuges.forEach((rf) => {{
          L.circleMarker([rf.lat, rf.lon], {{
            radius: 7,
            color: '#166534',
            fillColor: '#22c55e',
            fillOpacity: 0.85
          }}).addTo(map).bindPopup(rf.name + ' (' + rf.kind + ')');
        }});

        if (bounds.length > 0) {{
          map.fitBounds(bounds, {{ padding: [30, 30] }});
        }}
      </script>
    </body>
    </html>
    """


st.set_page_config(
    page_title="QRota | Roteamento Urbano Calmo com Qiskit QAOA",
    page_icon="Q",
    layout="wide",
)

st.title("QRota")
st.caption(
    "Roteamento urbano de conforto sensorial conectado a APIs publicas abertas (OpenStreetMap, Nominatim, OSRM e Overpass) com selecao via QAOA em Qiskit 1.x."
)

if QISKIT_AVAILABLE:
    st.success(f"Motor IBM Qiskit ativo no servidor (versao {QISKIT_VERSION}).")
else:
    st.warning("Qiskit nao detectado no ambiente; executando fallback exato em NumPy.")

with st.sidebar:
    st.header("Origem, Destino e Perfil Sensorial")
    origin_text = st.text_input("Origem", value="Praca do Marco Zero, Recife, PE")
    dest_text = st.text_input("Destino", value="Parque da Jaqueira, Recife, PE")

    st.subheader("Pesos de conforto sensorial")
    w_noise = st.slider("Evitar ruido urbano", 0.0, 1.0, 0.45, 0.05)
    w_crowd = st.slider("Evitar aglomeracao", 0.0, 1.0, 0.35, 0.05)
    w_glare = st.slider("Evitar excesso de luz", 0.0, 1.0, 0.20, 0.05)
    w_dist = st.slider("Priorizar menor distancia", 0.0, 1.0, 0.15, 0.05)
    qaoa_layers = st.slider("Camadas QAOA (p)", 1, 3, 2)

    calc_btn = st.button("Calcular rota calma com Qiskit", type="primary", use_container_width=True)

if calc_btn or "qrota_state" not in st.session_state:
    try:
        with st.spinner("Consultando Nominatim, OSRM, Overpass e executando QAOA no Qiskit..."):
            orig_lat, orig_lon, orig_name = geocode_address(origin_text)
            dest_lat, dest_lon, dest_name = geocode_address(dest_text)
            osrm_routes = fetch_osrm_routes((orig_lat, orig_lon), (dest_lat, dest_lon))
            mid_lat = (orig_lat + dest_lat) / 2.0
            mid_lon = (orig_lon + dest_lon) / 2.0
            refuges = fetch_calm_refuges(mid_lat, mid_lon)

            candidates = [
                _estimate_route_sensory_profile(i, r, refuges) for i, r in enumerate(osrm_routes)
            ]
            if len(candidates) == 1:
                base_seg = candidates[0].segments[0]
                alt_seg = UrbanSegment(
                    segment_id="SEG-ALT",
                    origin="Origem",
                    destination="Destino",
                    distance_m=int(base_seg.distance_m * 1.12),
                    noise_db=max(42.0, base_seg.noise_db - 12.0),
                    crowd_index=max(0.1, base_seg.crowd_index - 0.25),
                    glare_index=max(0.1, base_seg.glare_index - 0.2),
                    has_calm_refuge=True,
                )
                candidates.append(
                    CandidateRoute(
                        route_id="R2",
                        name=f"Alternativa residencial calma ({alt_seg.distance_m} m)",
                        segments=[alt_seg],
                    )
                )

            weights = SensoryWeights(
                noise_weight=w_noise,
                crowd_weight=w_crowd,
                glare_weight=w_glare,
                distance_weight=w_dist,
            )
            result = optimize_calm_route_qaoa(candidates, weights=weights, layers=qaoa_layers)

            st.session_state["qrota_state"] = {
                "origin": (orig_lat, orig_lon),
                "destination": (dest_lat, dest_lon),
                "orig_name": orig_name,
                "dest_name": dest_name,
                "osrm_routes": osrm_routes,
                "refuges": refuges,
                "candidates": candidates,
                "result": result,
            }
    except Exception as exc:
        st.error(f"Nao foi possivel consultar as APIs abertas agora: {exc}")

state = st.session_state.get("qrota_state")
if state:
    res = state["result"]
    selected_idx = 0
    for i, c in enumerate(state["candidates"]):
        if c.route_id == res.selected_route_id:
            selected_idx = min(i, len(state["osrm_routes"]) - 1)
            break

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Rota selecionada (QAOA)", res.selected_route_name)
    c2.metric("Reducao de custo sensorial", f"{res.sensory_reduction_pct:.2f}%")
    c3.metric("Refugios reais (Overpass)", str(len(state["refuges"])))
    c4.metric("Backend quantico", res.backend_used)

    map_html = render_leaflet_map(
        state["origin"],
        state["destination"],
        state["osrm_routes"],
        selected_idx,
        state["refuges"],
    )
    components.html(map_html, height=480)

    with st.expander("Circuito OpenQASM 3.0 e parametros QAOA"):
        st.write(
            f"Bitstring: `{res.best_bitstring}` | Gammas: `{res.optimal_gammas}` | Betas: `{res.optimal_betas}`"
        )
        st.code(res.openqasm3, language="text")
        st.download_button(
            "Baixar circuito OpenQASM 3.0",
            data=res.openqasm3,
            file_name="qrota_circuit.qasm",
            mime="text/plain",
        )
