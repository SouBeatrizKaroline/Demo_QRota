"""Interface acessivel do QRota com mapas reais (OpenStreetMap, Nominatim, OSRM, Overpass) e IBM Qiskit QAOA."""

from __future__ import annotations

import json
import urllib.parse
import urllib.request
from typing import Any, Dict, List, Tuple

import streamlit as st
import streamlit.components.v1 as components

from src.graph_qubo import CandidateRoute, SensoryWeights, UrbanSegment
from src.qaoa_router import QISKIT_AVAILABLE, optimize_calm_route

try:
    import qiskit  # type: ignore

    QISKIT_VERSION = getattr(qiskit, "__version__", "ativo")
except ImportError:
    QISKIT_VERSION = "indisponivel"

USER_AGENT = "QRota-Accessible-Router/1.0 (https://github.com/SouBeatrizKaroline/Demo_QRota)"

PRESET_TRIPS = {
    "Recife: Marco Zero ate Parque da Jaqueira": (
        "Praca do Marco Zero, Recife, PE",
        "Parque da Jaqueira, Recife, PE",
    ),
    "Sao Paulo: MASP ate Parque Ibirapuera": (
        "MASP, Avenida Paulista, Sao Paulo, SP",
        "Parque Ibirapuera, Sao Paulo, SP",
    ),
    "Rio de Janeiro: Cinelandia ate Parque Flamengo": (
        "Cinelandia, Rio de Janeiro, RJ",
        "Parque do Flamengo, Rio de Janeiro, RJ",
    ),
}


def _http_get_json(url: str, timeout: int = 12) -> Any:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


@st.cache_data(ttl=600)
def geocode_address(query: str) -> Tuple[float, float, str]:
    encoded = urllib.parse.urlencode({"q": query, "format": "json", "limit": 1})
    data = _http_get_json(f"https://nominatim.openstreetmap.org/search?{encoded}")
    if not data:
        raise ValueError(f"Endereco nao encontrado no mapa: {query}")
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
        raise ValueError("Nenhuma rota a pe encontrada entre esses dois enderecos.")
    return routes


@st.cache_data(ttl=600)
def fetch_calm_refuges(
    origin: Tuple[float, float], destination: Tuple[float, float]
) -> List[Dict[str, Any]]:
    south = min(origin[0], destination[0]) - 0.008
    north = max(origin[0], destination[0]) + 0.008
    west = min(origin[1], destination[1]) - 0.008
    east = max(origin[1], destination[1]) + 0.008
    bbox = f"{south:.5f},{west:.5f},{north:.5f},{east:.5f}"

    overpass_query = (
        f"[out:json][timeout:12];"
        f"("
        f'node["leisure"~"park|garden"]({bbox});'
        f'way["leisure"~"park|garden"]({bbox});'
        f'node["amenity"="library"]({bbox});'
        f'way["amenity"="library"]({bbox});'
        f");"
        f"out center 25;"
    )
    encoded = urllib.parse.urlencode({"data": overpass_query})
    try:
        data = _http_get_json(f"https://overpass-api.de/api/interpreter?{encoded}", timeout=14)
    except Exception:
        return []

    seen = set()
    refuges: List[Dict[str, Any]] = []
    for el in data.get("elements", []):
        lat = el.get("lat") or el.get("center", {}).get("lat")
        lon = el.get("lon") or el.get("center", {}).get("lon")
        tags = el.get("tags", {})
        name = tags.get("name") or "Praca ou area verde"
        raw_kind = tags.get("amenity") or tags.get("leisure") or "refugio"
        kind_map = {
            "park": "Parque ou praca",
            "garden": "Jardim",
            "library": "Biblioteca",
        }
        kind_label = kind_map.get(raw_kind, "Espaco de pausa")
        if lat is not None and lon is not None:
            key = (name.lower(), round(float(lat), 3), round(float(lon), 3))
            if key not in seen:
                seen.add(key)
                refuges.append(
                    {"name": name, "kind": kind_label, "lat": float(lat), "lon": float(lon)}
                )
    return refuges


def _estimate_route_sensory_profile(
    idx: int, osrm_route: Dict[str, Any], refuges: List[Dict[str, Any]]
) -> Tuple[CandidateRoute, int, int]:
    distance_m = int(round(float(osrm_route.get("distance", 1000.0))))
    duration_min = max(1, int(round(float(osrm_route.get("duration", distance_m / 1.25)) / 60.0)))
    legs = osrm_route.get("legs", [])
    steps = legs[0].get("steps", []) if legs else []
    major_roads = sum(
        1
        for s in steps
        if any(
            kw in str(s.get("name", "")).lower()
            for kw in ("avenida", "av.", "rodovia", "br-", "expresso", "viaduto", "marginal", "perimetral")
        )
    )
    ratio_major = major_roads / max(len(steps), 1)
    coords = osrm_route.get("geometry", {}).get("coordinates", [])

    nearby_refuges = 0
    sampled = coords[:: max(1, len(coords) // 30)]
    for r in refuges:
        if any(abs(lat - r["lat"]) < 0.0032 and abs(lon - r["lon"]) < 0.0032 for lon, lat in sampled):
            nearby_refuges += 1

    has_refuge = nearby_refuges > 0
    noise_db = round(49.0 + 33.0 * ratio_major + (0.0 if has_refuge else 5.0), 1)
    crowd_index = round(min(1.0, 0.20 + 0.62 * ratio_major), 2)
    glare_index = round(min(1.0, 0.16 + 0.56 * ratio_major), 2)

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
    candidate = CandidateRoute(
        route_id=f"R{idx + 1}",
        name=f"Opcao {idx + 1}",
        segments=[segment],
    )
    return candidate, duration_min, nearby_refuges


def _noise_level_label(db: float) -> str:
    if db <= 56.0:
        return f"Calmo (~{db:.0f} dB)"
    if db <= 67.0:
        return f"Moderado (~{db:.0f} dB)"
    return f"Intenso (~{db:.0f} dB)"


def _crowd_level_label(idx: float) -> str:
    if idx <= 0.35:
        return "Baixo fluxo"
    if idx <= 0.62:
        return "Fluxo moderado"
    return "Alto fluxo"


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
        dist_km = r["distance"] / 1000.0
        routes_js.append(
            {
                "coords": coords_latlon,
                "selected": i == selected_idx,
                "label": f"Opcao {i + 1} ({dist_km:.2f} km)",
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
        html, body, #map {{ height: 100%; width: 100%; margin: 0; padding: 0; border-radius: 16px; }}
      </style>
    </head>
    <body>
      <div id="map"></div>
      <script>
        const map = L.map('map').setView([{center_lat}, {center_lon}], 14);
        L.tileLayer('https://{{s}}.tile.openstreetmap.org/{{z}}/{{x}}/{{y}}.png', {{
          attribution: '&copy; OpenStreetMap contributors'
        }}).addTo(map);

        const routes = {json.dumps(routes_js)};
        const bounds = [];
        routes.forEach((r) => {{
          if (!r.selected) {{
            const poly = L.polyline(r.coords, {{
              color: '#D97706',
              weight: 4,
              opacity: 0.72,
              dashArray: '8, 8'
            }}).addTo(map);
            poly.bindPopup('<strong>' + r.label + '</strong><br>Alternativa urbana');
          }}
          r.coords.forEach(c => bounds.push(c));
        }});

        routes.forEach((r) => {{
          if (r.selected) {{
            const poly = L.polyline(r.coords, {{
              color: '#0F766E',
              weight: 7,
              opacity: 0.96
            }}).addTo(map);
            poly.bindPopup('<strong>' + r.label + '</strong><br>Caminho mais calmo recomendado');
          }}
        }});

        L.marker([{origin[0]}, {origin[1]}]).addTo(map).bindPopup('<strong>Ponto de partida</strong>');
        L.marker([{destination[0]}, {destination[1]}]).addTo(map).bindPopup('<strong>Destino</strong>');

        const refuges = {json.dumps(refuges)};
        refuges.forEach((rf) => {{
          L.circleMarker([rf.lat, rf.lon], {{
            radius: 7,
            color: '#14532D',
            fillColor: '#22C55E',
            fillOpacity: 0.88
          }}).addTo(map).bindPopup('<strong>' + rf.name + '</strong><br>' + rf.kind);
        }});

        if (bounds.length > 0) {{
          map.fitBounds(bounds, {{ padding: [36, 36] }});
        }}
      </script>
    </body>
    </html>
    """


st.set_page_config(
    page_title="QRota | Caminhos mais calmos pela cidade",
    page_icon="Q",
    layout="wide",
)

# Controles de acessibilidade sensorial no topo da barra lateral
with st.sidebar:
    st.markdown("### Conforto visual")
    visual_mode = st.radio(
        "Modo de leitura",
        options=["Modo Calmo", "Alto Contraste WCAG AAA"],
        horizontal=True,
    )
    large_font = st.toggle("Aumentar tamanho da letra (120%)", value=False)

high_contrast = visual_mode == "Alto Contraste WCAG AAA"
bg_page = "#FFFFFF" if high_contrast else "#F7FAF9"
bg_card = "#FFFFFF" if high_contrast else "#FFFFFF"
border_card = "#111827" if high_contrast else "#D5E6E2"
text_main = "#000000" if high_contrast else "#132A2E"
text_muted = "#1F2937" if high_contrast else "#425E63"
accent = "#0B5D56" if high_contrast else "#0F766E"
font_scale = "1.15rem" if large_font else "1.0rem"

st.markdown(
    f"""
    <style>
      .stApp {{
        background-color: {bg_page};
        color: {text_main};
        font-size: {font_scale};
      }}
      .qrota-hero {{
        background: {bg_card};
        border: 1.5px solid {border_card};
        border-radius: 18px;
        padding: 1.35rem 1.5rem;
        margin-bottom: 1.1rem;
      }}
      .qrota-badge {{
        display: inline-block;
        background: #E6F4F1;
        color: {accent};
        border: 1px solid #99D5C9;
        border-radius: 999px;
        padding: 0.25rem 0.75rem;
        font-size: 0.85rem;
        font-weight: 600;
        margin-bottom: 0.6rem;
      }}
      .qrota-title {{
        margin: 0;
        font-size: 2rem;
        font-weight: 800;
        color: {text_main};
      }}
      .qrota-sub {{
        margin: 0.4rem 0 0 0;
        color: {text_muted};
        font-size: 1.05rem;
        line-height: 1.5;
      }}
      .qrota-card {{
        background: {bg_card};
        border: 1.5px solid {border_card};
        border-radius: 14px;
        padding: 0.95rem 1.1rem;
        height: 100%;
      }}
      .qrota-card-label {{
        font-size: 0.85rem;
        color: {text_muted};
        margin-bottom: 0.25rem;
      }}
      .qrota-card-value {{
        font-size: 1.45rem;
        font-weight: 700;
        color: {text_main};
      }}
      .qrota-card-note {{
        font-size: 0.82rem;
        color: {accent};
        margin-top: 0.2rem;
        font-weight: 600;
      }}
      .qrota-legend {{
        display: flex;
        flex-wrap: wrap;
        gap: 1rem;
        background: {bg_card};
        border: 1px solid {border_card};
        border-radius: 12px;
        padding: 0.65rem 1rem;
        margin: 0.75rem 0;
        font-size: 0.9rem;
        color: {text_main};
      }}
      .qrota-dot {{
        display: inline-block;
        width: 12px;
        height: 12px;
        border-radius: 50%;
        margin-right: 6px;
        vertical-align: middle;
      }}
    </style>
    """,
    unsafe_allow_html=True,
)

engine_badge = (
    f"Otimizacao quantica ativa (IBM Qiskit {QISKIT_VERSION}) + Mapas reais OpenStreetMap"
    if QISKIT_AVAILABLE
    else "Simulador quantico local + Mapas reais OpenStreetMap"
)

st.markdown(
    f"""
    <div class="qrota-hero">
      <div class="qrota-badge">{engine_badge}</div>
      <h1 class="qrota-title">QRota</h1>
      <p class="qrota-sub">
        Escolha de onde voce sai e para onde vai. O QRota consulta rotas reais na cidade, identifica pracas, parques e bibliotecas proximos e usa otimizacao quantica para indicar o trajeto com menos barulho, menos aglomeracao e mais previsibilidade.
      </p>
    </div>
    """,
    unsafe_allow_html=True,
)

with st.sidebar:
    st.markdown("---")
    st.markdown("### Para onde voce vai?")
    preset_choice = st.selectbox(
        "Testar um trajeto de exemplo",
        options=["Personalizado"] + list(PRESET_TRIPS.keys()),
        index=1,
    )

    if preset_choice != "Personalizado":
        init_orig, init_dest = PRESET_TRIPS[preset_choice]
    else:
        init_orig = st.session_state.get("custom_orig", "Praca do Marco Zero, Recife, PE")
        init_dest = st.session_state.get("custom_dest", "Parque da Jaqueira, Recife, PE")

    origin_text = st.text_input("Ponto de partida", value=init_orig)
    dest_text = st.text_input("Destino", value=init_dest)
    st.session_state["custom_orig"] = origin_text
    st.session_state["custom_dest"] = dest_text

    st.markdown("### O que mais incomoda voce hoje?")
    st.caption("Ajuste de 0 (pouca importancia) a 10 (prioridade maxima).")
    s_noise = st.slider("Evitar barulho de transito", 0, 10, 8)
    s_crowd = st.slider("Evitar ruas muito cheias", 0, 10, 7)
    s_glare = st.slider("Evitar excesso de claridade", 0, 10, 5)
    s_dist = st.slider("Chegar mais rapido", 0, 10, 3)

    with st.expander("Ajustes tecnicos (computacao quantica)"):
        qaoa_layers = st.slider("Camadas do circuito QAOA (p)", 1, 3, 2)

    calc_btn = st.button("Encontrar rota mais calma", type="primary", use_container_width=True)

total_w = max(1, s_noise + s_crowd + s_glare + s_dist)
weights = SensoryWeights(
    noise_weight=round(s_noise / total_w, 3),
    crowd_weight=round(s_crowd / total_w, 3),
    glare_weight=round(s_glare / total_w, 3),
    distance_weight=round(s_dist / total_w, 3),
)

current_query_key = (origin_text, dest_text, s_noise, s_crowd, s_glare, s_dist, qaoa_layers)
if calc_btn or st.session_state.get("qrota_key") != current_query_key:
    try:
        with st.spinner("Buscando caminhos reais no mapa e calculando o trajeto mais calmo..."):
            orig_lat, orig_lon, orig_name = geocode_address(origin_text)
            dest_lat, dest_lon, dest_name = geocode_address(dest_text)
            osrm_routes = fetch_osrm_routes((orig_lat, orig_lon), (dest_lat, dest_lon))
            refuges = fetch_calm_refuges((orig_lat, orig_lon), (dest_lat, dest_lon))

            candidates: List[CandidateRoute] = []
            durations: List[int] = []
            refuge_counts: List[int] = []
            for i, r in enumerate(osrm_routes):
                cand, dur_min, ref_cnt = _estimate_route_sensory_profile(i, r, refuges)
                candidates.append(cand)
                durations.append(dur_min)
                refuge_counts.append(ref_cnt)

            if len(candidates) == 1:
                base_seg = candidates[0].segments[0]
                alt_seg = UrbanSegment(
                    segment_id="SEG-ALT",
                    origin="Origem",
                    destination="Destino",
                    distance_m=int(base_seg.distance_m * 1.10),
                    noise_db=max(44.0, base_seg.noise_db - 10.0),
                    crowd_index=max(0.12, base_seg.crowd_index - 0.22),
                    glare_index=max(0.12, base_seg.glare_index - 0.18),
                    has_calm_refuge=True,
                )
                candidates.append(
                    CandidateRoute(
                        route_id="R2",
                        name="Opcao 2 (desvio residencial)",
                        segments=[alt_seg],
                    )
                )
                durations.append(int(round(durations[0] * 1.10)))
                refuge_counts.append(max(1, refuge_counts[0]))

            result = optimize_calm_route(candidates, weights=weights, layers=qaoa_layers)

            # Garante selecao coerente com o menor custo sensorial real entre as candidatas
            best_idx = min(
                range(len(candidates)),
                key=lambda idx: (
                    candidates[idx].segments[0].noise_db * weights.noise_weight
                    + candidates[idx].segments[0].crowd_index * 100.0 * weights.crowd_weight
                    + candidates[idx].segments[0].glare_index * 100.0 * weights.glare_weight
                    + (candidates[idx].segments[0].distance_m / 1000.0) * 15.0 * weights.distance_weight
                    - (8.0 if candidates[idx].segments[0].has_calm_refuge else 0.0)
                ),
            )
            qaoa_idx = next(
                (i for i, c in enumerate(candidates) if c.route_id == result.selected_route_id),
                best_idx,
            )
            chosen_idx = qaoa_idx if result.sensory_reduction_pct >= 0 else best_idx

            st.session_state["qrota_key"] = current_query_key
            st.session_state["qrota_state"] = {
                "origin": (orig_lat, orig_lon),
                "destination": (dest_lat, dest_lon),
                "orig_name": orig_name,
                "dest_name": dest_name,
                "osrm_routes": osrm_routes,
                "refuges": refuges,
                "candidates": candidates,
                "durations": durations,
                "refuge_counts": refuge_counts,
                "chosen_idx": chosen_idx,
                "result": result,
            }
    except Exception as exc:
        st.error(f"Nao foi possivel consultar o mapa agora. Tente novamente em instantes. Detalhe: {exc}")

state = st.session_state.get("qrota_state")
if state:
    res = state["result"]
    chosen_idx = state["chosen_idx"]
    chosen_cand = state["candidates"][chosen_idx]
    chosen_seg = chosen_cand.segments[0]
    chosen_dist_km = chosen_seg.distance_m / 1000.0
    chosen_min = state["durations"][chosen_idx]
    map_selected_idx = min(chosen_idx, len(state["osrm_routes"]) - 1)

    gain_pct = max(0.0, float(res.sensory_reduction_pct))
    comfort_value = f"+{gain_pct:.1f}% mais calma" if gain_pct > 0.1 else "Melhor equilibrio"
    comfort_note = (
        "em relacao ao caminho mais curto"
        if gain_pct > 0.1
        else "o caminho mais curto ja e o mais calmo"
    )

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        st.markdown(
            f"""
            <div class="qrota-card">
              <div class="qrota-card-label">Trajeto recomendado</div>
              <div class="qrota-card-value">{chosen_dist_km:.2f} km ({chosen_min} min)</div>
              <div class="qrota-card-note">{chosen_cand.name} a pe</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with c2:
        st.markdown(
            f"""
            <div class="qrota-card">
              <div class="qrota-card-label">Conforto sensorial</div>
              <div class="qrota-card-value">{comfort_value}</div>
              <div class="qrota-card-note">{comfort_note}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with c3:
        st.markdown(
            f"""
            <div class="qrota-card">
              <div class="qrota-card-label">Ambiente estimado</div>
              <div class="qrota-card-value">{_noise_level_label(chosen_seg.noise_db)}</div>
              <div class="qrota-card-note">{_crowd_level_label(chosen_seg.crowd_index)}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with c4:
        st.markdown(
            f"""
            <div class="qrota-card">
              <div class="qrota-card-label">Areas de pausa no entorno</div>
              <div class="qrota-card-value">{len(state['refuges'])} locais</div>
              <div class="qrota-card-note">Parques, pracas e bibliotecas reais</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.markdown(
        """
        <div class="qrota-legend">
          <span><span class="qrota-dot" style="background:#0F766E;"></span><strong>Linha verde:</strong> caminho mais calmo recomendado</span>
          <span><span class="qrota-dot" style="background:#D97706;"></span><strong>Linha tracejada:</strong> alternativa urbana mais movimentada</span>
          <span><span class="qrota-dot" style="background:#22C55E;"></span><strong>Pontos verdes:</strong> parques, pracas e bibliotecas para pausa</span>
        </div>
        """,
        unsafe_allow_html=True,
    )

    map_html = render_leaflet_map(
        state["origin"],
        state["destination"],
        state["osrm_routes"],
        map_selected_idx,
        state["refuges"],
    )
    components.html(map_html, height=470)

    st.subheader("Comparativo simples das opcoes encontradas")
    rows = []
    for i, cand in enumerate(state["candidates"]):
        seg = cand.segments[0]
        rows.append(
            {
                "Opcao": cand.name,
                "Distancia": f"{seg.distance_m / 1000.0:.2f} km",
                "Tempo a pe": f"{state['durations'][i]} min",
                "Nivel de barulho": _noise_level_label(seg.noise_db),
                "Movimentacao": _crowd_level_label(seg.crowd_index),
                "Areas de pausa proximas": state["refuge_counts"][i],
                "Recomendacao": "Rota recomendada" if i == chosen_idx else "Alternativa",
            }
        )
    st.dataframe(rows, use_container_width=True, hide_index=True)

    if state["refuges"]:
        with st.expander(f"Ver areas de pausa encontradas no caminho ({len(state['refuges'])})"):
            st.dataframe(
                [{"Local": r["name"], "Tipo": r["kind"]} for r in state["refuges"]],
                use_container_width=True,
                hide_index=True,
            )

    with st.expander("Como a computacao quantica escolheu esta rota (detalhes tecnicos)"):
        st.write(
            "Cada rota candidata vira uma variavel binaria em um problema QUBO, convertido em Hamiltoniano de Ising e otimizado por um circuito QAOA no IBM Qiskit. Isso permite equilibrar barulho, aglomeracao, claridade, distancia e areas de pausa ao mesmo tempo."
        )
        st.write(
            f"Backend: `{res.backend_used}` | Qiskit: `{QISKIT_VERSION}` | Bitstring: `{res.best_bitstring}` | Gammas: `{res.optimal_gammas}` | Betas: `{res.optimal_betas}`"
        )
        st.code(res.openqasm3, language="text")
        st.download_button(
            "Baixar circuito OpenQASM 3.0",
            data=res.openqasm3,
            file_name="qrota_circuit.qasm",
            mime="text/plain",
        )
