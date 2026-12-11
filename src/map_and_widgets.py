"""Mapa Leaflet interativo (com tela cheia), geolocalização GPS e widgets HTML do QRota."""

from __future__ import annotations

import html
import json
import urllib.parse
from typing import Any, Dict, List, Optional, Tuple

from .realtime_context import RouteStepCue, format_duration_pt, format_km_pt
from .sensory_atmosphere import CloudMascotState, render_cloud_mascot_svg


def _gps_locator_component_html(palette: Dict[str, Any], compact: bool = False) -> str:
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
          box-sizing: border-box;
          display: inline-flex;
          align-items: center;
          justify-content: center;
          gap: 6px;
          width: 100%;
          height: 38px;
          padding: 0 {"6px" if compact else "12px"};
          white-space: nowrap;
          overflow: hidden;
          text-overflow: ellipsis;
          border-radius: {"12px" if compact else "999px"};
          border: 1.5px solid {palette["border"] if compact else palette["accent"]};
          background: {palette["surface"] if compact else palette["accent_soft"]};
          color: {palette["accent"]};
          font-weight: 700;
          font-size: {"16px" if compact else "13.5px"};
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
        <button id="gpsBtn" class="gps-btn" type="button" title="Usar minha localização atual (GPS)">{"◎" if compact else "📍 Minha localização"}</button>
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
        title = html.escape(f"{cue.street_name} ({cue.distance_m} m), {cue.level_label}")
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
    sky_slug: str = "",
) -> str:
    """Mascote flutuante Nino vivo com atalhos reais clicáveis (sem parecer pop-up estático)."""
    anim_style = (
        "animation: none;"
        if calm_still
        else f"animation: ninoFloat {cloud.breathing_seconds:.1f}s ease-in-out infinite;"
    )
    svg_markup = render_cloud_mascot_svg(cloud, size=56, animated=not calm_still)
    ceu_qs = f"&ceu={urllib.parse.quote(sky_slug)}" if sky_slug else ""
    return f"""
    <div class="nino-dock" aria-label="Assistente visual Nuvem Nino">
      <details class="nino-details">
        <summary class="nino-avatar-btn" style="{anim_style}" title="Conversar com o Nino">
          {svg_markup}
          <span class="nino-online-dot" aria-hidden="true"></span>
        </summary>
        <div class="nino-bubble">
          <div class="nino-bubble-title">☁️ Nino Mascote • {html.escape(cloud.mood_label)}</div>
          <div class="nino-msg-box">✨ {html.escape(cloud.message)}</div>
          <a class="nino-pause-link" href="?acao=pausa{ceu_qs}" target="_self">
            <span>☕ Entrar no Modo Pausa</span>
            <span>›</span>
          </a>
          <div class="nino-quick-actions">
            <a class="nino-act-btn" href="?acao=ritmo{ceu_qs}" target="_self">☁️ Meu Céu</a>
            <a class="nino-act-btn" href="?acao=locais{ceu_qs}" target="_self">🌿 Zonas Calmas</a>
          </div>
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
    speed_m_per_min: float = 75.0,
    marked_places: Optional[List[Dict[str, Any]]] = None,
    city_suggestions: Optional[List[Dict[str, Any]]] = None,
    live_checkins: Optional[Dict[str, Dict[str, Any]]] = None,
    show_inline_fs: bool = False,
    full_bleed: bool = False,
) -> str:
    routes_js = []
    for i, r in enumerate(osrm_routes):
        coords_latlon = [[lat, lon] for lon, lat in r["geometry"]["coordinates"]]
        dist_m = float(r.get("distance", 1000.0))
        dist_km_txt = format_km_pt(dist_m / 1000.0)
        walk_min = max(1, int(round(dist_m / max(30.0, speed_m_per_min))))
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
    marked_to_draw = [
        {
            "name": str(mp.get("name", "")),
            "kind": str(mp.get("kind", "ajuda")),
            "reasons": list(mp.get("reasons") or []),
            "note": str(mp.get("note", "")),
            "lat": float(mp["lat"]),
            "lon": float(mp["lon"]),
        }
        for mp in (marked_places or [])
        if mp.get("lat") is not None and mp.get("lon") is not None
    ]

    checkins_map = live_checkins or {}
    suggestions_to_draw = [
        {
            "id": str(sg.get("id", "")),
            "name": str(sg.get("name", "")),
            "kind": str(sg.get("kind", "ajuda")),
            "reasons": list(sg.get("reasons") or []),
            "peak_hours": str(sg.get("peak_hours", "")),
            "tip": str(sg.get("tip", "")),
            "lat": float(sg["lat"]),
            "lon": float(sg["lon"]),
            "live": (checkins_map.get(str(sg.get("id", ""))) or {}).get("summary_line", ""),
            "live_tone": (checkins_map.get(str(sg.get("id", ""))) or {}).get("status_tone", ""),
        }
        for sg in (city_suggestions or [])
        if sg.get("lat") is not None and sg.get("lon") is not None
    ]
    fs_btn_markup = (
        f'<button id="fsBtn" type="button" title="Mapa em tela cheia" '
        f'style="position:fixed;top:12px;right:12px;z-index:1000;background:{palette["surface"]};'
        f'color:{palette["text"]};border:1.5px solid {palette["border"]};border-radius:999px;'
        f'padding:6px 12px;font-family:Lexend,sans-serif;font-weight:700;font-size:12.5px;'
        f'cursor:pointer;box-shadow:0 4px 12px rgba(0,0,0,0.14);">⛶ Tela cheia</button>'
        if show_inline_fs
        else ""
    )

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
          border-radius: {"0px" if full_bleed else "22px"};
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
        @keyframes walkPulse {{
          0%, 100% {{ box-shadow: 0 0 0 6px rgba(26, 94, 78, 0.24), 0 4px 12px rgba(0,0,0,0.22); transform: scale(1); }}
          50% {{ box-shadow: 0 0 0 14px rgba(26, 94, 78, 0.08), 0 4px 12px rgba(0,0,0,0.22); transform: scale(1.06); }}
        }}
        .qr-walk-dot {{
          width: 18px;
          height: 18px;
          border-radius: 50%;
          background: {palette["route_main"]};
          border: 3px solid #FFFFFF;
          animation: walkPulse 2.4s ease-in-out infinite;
        }}
        .qr-pin-sugg {{
          display: flex;
          align-items: center;
          justify-content: center;
          width: 26px;
          height: 26px;
          border-radius: 50%;
          font-size: 12px;
          background: {palette["surface"]};
          border: 2px dashed {palette["accent"]};
          box-shadow: 0 3px 10px rgba(0,0,0,0.14);
          opacity: 0.92;
        }}
        .qr-pin-sugg.overload {{
          border-color: {palette["warn"]};
        }}
        .leaflet-popup-content-wrapper {{
          background: {palette["surface"]} !important;
          color: {palette["text"]} !important;
          border: 1px solid {palette["border"]};
          border-radius: 16px !important;
          box-shadow: 0 10px 26px rgba(15, 23, 42, 0.18) !important;
          font-family: "Lexend", -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif !important;
        }}
        .leaflet-popup-tip {{
          background: {palette["surface"]} !important;
        }}
        .leaflet-popup-content {{
          margin: 10px 13px !important;
          font-size: 12.5px !important;
          line-height: 1.45 !important;
          color: {palette["text"]} !important;
        }}
        .leaflet-control-layers {{
          background: {palette["surface"]} !important;
          color: {palette["text"]} !important;
          border: 1px solid {palette["border"]} !important;
          border-radius: 12px !important;
          box-shadow: 0 6px 18px rgba(0,0,0,0.16) !important;
          font-family: "Lexend", sans-serif !important;
          font-size: 12px !important;
        }}
        .leaflet-control-layers-expanded {{
          padding: 8px 12px !important;
        }}
        .leaflet-control-zoom a {{
          background: {palette["surface"]} !important;
          color: {palette["text"]} !important;
          border-color: {palette["border"]} !important;
        }}
        .qr-pop-live {{
          display: inline-block;
          margin-top: 5px;
          padding: 2px 8px;
          border-radius: 999px;
          font-size: 11px;
          font-weight: 700;
          background: {palette["accent_soft"]};
          color: {palette["accent"]};
        }}
        .qr-pop-live.warn {{
          background: {palette["warn_soft"]};
          color: {palette["warn"]};
        }}
        .qr-pop-chips {{
          display: flex;
          flex-wrap: wrap;
          gap: 5px;
          margin-top: 7px;
        }}
        .qr-pop-chip {{
          display: inline-flex;
          align-items: center;
          gap: 4px;
          padding: 3px 9px;
          border-radius: 999px;
          font-size: 11px;
          font-weight: 600;
          background: {palette["surface_soft"]};
          color: {palette["text"]};
          border: 1px solid {palette["border"]};
          white-space: nowrap;
        }}
      </style>
    </head>
    <body>
      {fs_btn_markup}
      <div id="map"></div>
      <script>
        const fsBtn = document.getElementById('fsBtn');
        if (fsBtn) {{
          fsBtn.addEventListener('click', () => {{
            if (!document.fullscreenElement) {{
              document.documentElement.requestFullscreen && document.documentElement.requestFullscreen();
              fsBtn.textContent = '✕ Sair';
            }} else {{
              document.exitFullscreen && document.exitFullscreen();
              fsBtn.textContent = '⛶ Tela cheia';
            }}
          }});
          document.addEventListener('fullscreenchange', () => {{
            fsBtn.textContent = document.fullscreenElement ? '✕ Sair' : '⛶ Tela cheia';
            setTimeout(() => map.invalidateSize(), 180);
          }});
        }}
        const map = L.map('map', {{ zoomControl: {'false' if full_bleed else 'true'} }}).setView([{center_lat}, {center_lon}], 14);
        {'L.control.zoom({ position: "bottomleft" }).addTo(map);' if full_bleed else ''}
        const primaryTileUrl = '{palette["map_tiles"]}';
        const refTileUrl = '{palette.get("map_ref_tiles", "")}';
        const primaryAttr = '{palette.get("map_attribution", "&copy; OpenStreetMap &copy; Esri")}';

        const osmLayer = L.tileLayer('https://tile.openstreetmap.org/{{z}}/{{x}}/{{y}}.png', {{
          attribution: '&copy; OpenStreetMap',
          maxZoom: 19
        }});
        const esriTopoLayer = L.tileLayer('https://server.arcgisonline.com/ArcGIS/rest/services/World_Topo_Map/MapServer/tile/{{z}}/{{y}}/{{x}}', {{
          attribution: '&copy; Esri &copy; OpenStreetMap',
          maxZoom: 19
        }});
        const openTopoLayer = L.tileLayer('https://{{s}}.tile.opentopomap.org/{{z}}/{{x}}/{{y}}.png', {{
          attribution: '&copy; OpenTopoMap &copy; OpenStreetMap',
          maxZoom: 17
        }});

        const primaryBase = L.tileLayer(primaryTileUrl, {{
          attribution: primaryAttr,
          maxZoom: 19
        }});
        let themeLayer = primaryBase;
        if (refTileUrl) {{
          const refOverlay = L.tileLayer(refTileUrl, {{
            attribution: primaryAttr,
            maxZoom: 19,
            pane: 'overlayPane'
          }});
          themeLayer = L.layerGroup([primaryBase, refOverlay]);
        }}
        themeLayer.addTo(map);

        // Fallback automático: se o provedor principal falhar, troca para OpenStreetMap sem quebrar o mapa
        let tileErrCount = 0;
        primaryBase.on('tileerror', () => {{
          tileErrCount += 1;
          if (tileErrCount === 3 && !map.hasLayer(osmLayer)) {{
            map.removeLayer(themeLayer);
            osmLayer.addTo(map);
          }}
        }});

        // Seletor de camadas complementares 100% gratuitas e sem API key
        L.control.layers(
          {{
            '🗺️ Mapa do tema': themeLayer,
            '🏙️ OpenStreetMap (Ruas)': osmLayer,
            '🌿 Parques & Relevo (Esri)': esriTopoLayer,
            '⛰️ Topográfico (OpenTopoMap)': openTopoLayer
          }},
          null,
          {{ collapsed: true, position: '{'bottomleft' if full_bleed else 'topright'}' }}
        ).addTo(map);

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

        const CALM_PARK_CHIPS = [
          '🌳 Boa sombra / arborizado',
          '🧩 Espaço calmo e previsível',
          '🪑 Bancos para sentar'
        ];
        const CALM_INDOOR_CHIPS = [
          '🤫 Ambiente silencioso',
          '❄️ Climatizado / fresco',
          '🧩 Espaço calmo e previsível'
        ];
        const OVERLOAD_TRAFFIC_CHIPS = [
          '🔊 Barulho forte / trânsito',
          '👥 Muita gente / aglomeração',
          '☀️ Luz ou sol muito intenso'
        ];
        const OVERLOAD_MARKET_CHIPS = [
          '🔊 Barulho forte / trânsito',
          '👥 Muita gente / aglomeração',
          '👃 Cheiro forte'
        ];
        const OVERLOAD_QUEUE_CHIPS = [
          '👥 Muita gente / aglomeração',
          '🔊 Barulho forte / trânsito',
          '⏱️ Fila ou espera imprevisível'
        ];
        const CALM_CHIPS = CALM_PARK_CHIPS;
        const OVERLOAD_CHIPS = OVERLOAD_QUEUE_CHIPS;

        const pickCalmMeta = (name, kind) => {{
          const s = ((name || '') + ' ' + (kind || '')).toLowerCase();
          if (s.includes('bibliot') || s.includes('museu') || s.includes('cultur') || s.includes('caf') || s.includes('livrar') || s.includes('igreja') || s.includes('galer')) {{
            return {{ chips: CALM_INDOOR_CHIPS, hours: '🕒 Horário comercial (seg–sex)' }};
          }}
          return {{ chips: CALM_PARK_CHIPS, hours: '' }};
        }};
        const pickOverloadMeta = (name, kind) => {{
          const s = ((name || '') + ' ' + (kind || '')).toLowerCase();
          if (s.includes('mercad') || s.includes('feira') || s.includes('comérc') || s.includes('comerc')) {{
            return {{ chips: OVERLOAD_MARKET_CHIPS, hours: '🕒 Pico sensorial: 9h–18h (dias úteis e sábado)' }};
          }}
          if (s.includes('terminal') || s.includes('estaç') || s.includes('estac') || s.includes('parada') || s.includes('ônibus') || s.includes('onibus') || s.includes('metrô') || s.includes('metro')) {{
            return {{ chips: OVERLOAD_QUEUE_CHIPS, hours: '🕒 Pico sensorial: 7h–9h e 16h30–19h' }};
          }}
          return {{ chips: OVERLOAD_TRAFFIC_CHIPS, hours: '🕒 Pico sensorial: 7h–9h e 16h30–19h' }};
        }};
        const renderChips = (items) => {{
          if (!items || !items.length) return '';
          return '<div class="qr-pop-chips">' + items.map((t) => '<span class="qr-pop-chip">' + t + '</span>').join('') + '</div>';
        }};

        const refuges = {json.dumps(refuges)};
        refuges.forEach((rf) => {{
          const meta = pickCalmMeta(rf.name, rf.kind);
          const hrsHtml = meta.hours ? ('<div style="font-size:11px;opacity:0.78;margin-top:6px;">' + meta.hours + '</div>') : '';
          L.circleMarker([rf.lat, rf.lon], {{
            radius: 6.5,
            color: '#14532D',
            weight: 1.5,
            fillColor: '#22C55E',
            fillOpacity: 0.9
          }}).addTo(map).bindPopup(
            '<strong>🌿 ' + rf.name + '</strong><br><span style="font-size:11.5px;opacity:0.82;">' + rf.kind + ' • Zona Calma</span>' + renderChips(meta.chips) + hrsHtml
          );
        }});

        const hotspots = {json.dumps(hotspots_to_draw)};
        hotspots.forEach((hp) => {{
          const meta = pickOverloadMeta(hp.name, hp.kind);
          const hrsHtml = meta.hours ? ('<div style="font-size:11px;opacity:0.78;margin-top:6px;">' + meta.hours + '</div>') : '';
          L.circleMarker([hp.lat, hp.lon], {{
            radius: 4.5,
            color: '#9A3412',
            weight: 1,
            fillColor: '#F59E0B',
            fillOpacity: 0.72
          }}).addTo(map).bindPopup(
            '<strong>⚠️ ' + hp.name + '</strong><br><span style="font-size:11.5px;opacity:0.82;">' + hp.kind + ' • Ponto de Sobrecarga</span>' + renderChips(meta.chips) + hrsHtml
          );
        }});

        const markedPlaces = {json.dumps(marked_to_draw)};
        markedPlaces.forEach((mp) => {{
          const isOverload = mp.kind === 'sobrecarga';
          const bg = isOverload ? '#DC2626' : '#0F766E';
          const glyph = isOverload ? '⚠️' : '🌿';
          const badge = isOverload ? 'Espaço de sobrecarga' : 'Espaço que ajuda';
          const pin = L.divIcon({{
            className: '',
            html: '<div class="qr-pin" style="background:' + bg + ';width:30px;height:30px;font-size:14px;">' + glyph + '</div>',
            iconSize: [30, 30],
            iconAnchor: [15, 15]
          }});
          const chipsList = (mp.reasons && mp.reasons.length) ? mp.reasons : (isOverload ? OVERLOAD_CHIPS : CALM_CHIPS);
          const noteTxt = mp.note ? ('<div style="font-size:11.5px;margin-top:6px;font-style:italic;">' + mp.note + '</div>') : '';
          L.marker([mp.lat, mp.lon], {{ icon: pin }}).addTo(map).bindPopup(
            '<strong>' + glyph + ' ' + mp.name + '</strong><br><span style="font-size:11.5px;opacity:0.82;">' + badge + '</span>' + renderChips(chipsList) + noteTxt
          );
        }});

        const citySuggestions = {json.dumps(suggestions_to_draw)};
        citySuggestions.forEach((sg) => {{
          const isOv = sg.kind === 'sobrecarga';
          const glyph = isOv ? '⚡' : '🌿';
          const badge = isOv ? 'Sugestão da cidade • Atenção sensorial' : 'Sugestão da cidade • Local calmo';
          const pin = L.divIcon({{
            className: '',
            html: '<div class="qr-pin-sugg' + (isOv ? ' overload' : '') + '">' + glyph + '</div>',
            iconSize: [26, 26],
            iconAnchor: [13, 13]
          }});
          const chipsList = (sg.reasons && sg.reasons.length) ? sg.reasons : (isOv ? OVERLOAD_CHIPS : CALM_CHIPS);
          const peakTxt = sg.peak_hours ? ('<div style="font-size:11px;opacity:0.78;margin-top:5px;">🕒 ' + sg.peak_hours + '</div>') : '';
          const liveTxt = sg.live ? ('<span class="qr-pop-live' + (sg.live_tone === 'sobrecarga' ? ' warn' : '') + '">🌡️ ' + sg.live + '</span>') : '';
          L.marker([sg.lat, sg.lon], {{ icon: pin }}).addTo(map).bindPopup(
            '<strong>' + glyph + ' ' + sg.name + '</strong><br><span style="font-size:11.5px;opacity:0.82;">' + badge + '</span>' + renderChips(chipsList) + peakTxt + liveTxt
          );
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
