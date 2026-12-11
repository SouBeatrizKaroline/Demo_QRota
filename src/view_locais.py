"""Tela Locais & Espaços, Sugestões Pré-mapeadas e Termômetro ao Vivo."""

from __future__ import annotations

from typing import Any, Dict

from src.app_helpers import *


def render_locais_view(ctx: Dict[str, Any]) -> None:
    _active_city_suggestions = ctx["_active_city_suggestions"]
    _compute_and_store_route = ctx["_compute_and_store_route"]
    _cur_tcfg = ctx["_cur_tcfg"]
    _live_checkins = ctx["_live_checkins"]
    _marked_list = ctx["_marked_list"]
    _persist_active_sky = ctx["_persist_active_sky"]
    dest_text = ctx["dest_text"]
    gps_active = ctx["gps_active"]
    map_selected_idx = ctx["map_selected_idx"]
    origin_text = ctx["origin_text"]
    palette = ctx["palette"]
    state = ctx["state"]
    active_caa = st.session_state.get("active_caa_idx")
    if active_caa is not None and 0 <= active_caa < len(CAA_QUICK_CARDS):
        c_title, c_body = CAA_QUICK_CARDS[active_caa]
        _render_html(
            f"""
            <div class="qr-caa-spotlight">
              <div style="font-size:1.55rem; font-weight:800; color:{palette['text']}; margin-bottom:0.45rem;">{html.escape(c_title)}</div>
              <div style="font-size:1.14rem; color:{palette['text']}; line-height:1.5;">{html.escape(c_body)}</div>
            </div>
            """
        )
        if st.button("Fechar cartão ampliado", key="close_caa"):
            st.session_state["active_caa_idx"] = None
            st.rerun()

    col_r1, col_r2 = st.columns([1.2, 1.0], gap="large")
    with col_r1:
        st.markdown("### 🌿 Mapa de locais calmos no corredor")
        st.caption("Praças, parques e bibliotecas ao longo do trajeto atual (pontos verdes no mapa).")
        refuge_map_html = render_leaflet_map(
            state["origin"],
            state["destination"],
            state["osrm_routes"],
            map_selected_idx,
            state["refuges"],
            [],
            palette,
            show_hotspots=False,
            is_gps_origin=gps_active,
            speed_m_per_min=_cur_tcfg[2],
            marked_places=_marked_list,
            city_suggestions=_active_city_suggestions,
            live_checkins=_live_checkins,
        )
        components.html(refuge_map_html, height=340)

    with col_r2:
        st.markdown("### 📌 Marcar espaço na sua conta")
        st.caption("Registre lugares que geram sobrecarga (e o motivo) ou espaços que te ajudam. Eles aparecem no seu mapa!")
        with st.container(border=True):
            sp_kind_lbl = st.radio(
                "Tipo de espaço",
                options=["⚠️ Gera sobrecarga", "🌿 Espaço que ajuda"],
                horizontal=True,
                label_visibility="collapsed",
                key="mark_space_kind",
            )
            is_ov = sp_kind_lbl.startswith("⚠️")
            sp_name = st.text_input(
                "Nome ou endereço do espaço:",
                placeholder="Ex.: Praça de alimentação do Shopping, Biblioteca da Jaqueira...",
                key="mark_space_name",
            )
            sp_reasons = st.multiselect(
                "Motivos / características sensoriais:",
                options=OVERLOAD_REASONS if is_ov else HELPFUL_REASONS,
                placeholder="Escolha 1 ou mais motivos...",
                key=f"mark_space_reasons_{'ov' if is_ov else 'ok'}",
            )
            sp_note = st.text_input(
                "Observação pessoal (opcional):",
                placeholder="Ex.: Evitar depois das 17h / Banco ótimo na sombra",
                key="mark_space_note",
            )
            if st.button("💾 Salvar espaço na minha conta", type="primary", use_container_width=True, key="btn_save_marked_space"):
                if not sp_name.strip():
                    st.warning("Digite o nome ou endereço do espaço antes de salvar.")
                else:
                    g_lat, g_lon = None, None
                    try:
                        g_lat, g_lon, _ = geocode_address(sp_name.strip())
                    except Exception:
                        g_lat, g_lon = None, None
                    new_item = create_marked_place(
                        name=sp_name.strip(),
                        kind="sobrecarga" if is_ov else "ajuda",
                        reasons=sp_reasons,
                        note=sp_note.strip(),
                        lat=g_lat,
                        lon=g_lon,
                    )
                    cur_places = list(st.session_state.get("marked_places", []))
                    cur_places.insert(0, new_item)
                    st.session_state["marked_places"] = cur_places
                    st.session_state["sky_bonus_drops"] = int(st.session_state.get("sky_bonus_drops", 0)) + 5
                    _persist_active_sky()
                    st.toast("Espaço salvo na sua conta (+5 gotinhas)! 📌")
                    st.rerun()
            if not st.session_state.get("sky_slug"):
                st.caption("Você está sem conta ativa: entre com um nome estilo Dontpad no botão 🔑 Entrar no topo para guardar para sempre.")

    # Seção Sugestões Pré-mapeadas da Cidade + Termômetro Sensorial ao Vivo (1 toque)
    _render_html('<div style="height:0.65rem;"></div>')
    st.markdown("### 🗺️ Sugestões pré-mapeadas & Termômetro ao vivo")
    st.caption(
        "Locais calmos e pontos de atenção sensorial já mapeados para começar sem tela em branco. "
        "Você pode salvar no seu mapa ou atualizar em 1 toque como o local está agora."
    )
    _detected_city = detect_nearest_city(state["origin"]) or "Recife"
    _city_opts = list_supported_cities() + ["Todas"]
    _def_city_idx = _city_opts.index(_detected_city) if _detected_city in _city_opts else 0
    sg_f1, sg_f2 = st.columns([1.1, 1.3], gap="small")
    with sg_f1:
        sel_city = st.selectbox(
            "Cidade das sugestões",
            options=_city_opts,
            index=_def_city_idx,
            label_visibility="collapsed",
            key="sugg_city_filter",
        )
    with sg_f2:
        sel_sugg_kind = st.radio(
            "Filtrar tipo de sugestão",
            options=["Todos", "🌿 Locais calmos", "⚡ Atenção sensorial"],
            horizontal=True,
            label_visibility="collapsed",
            key="sugg_kind_filter",
        )
    _k_flt = (
        "ajuda"
        if sel_sugg_kind.startswith("🌿")
        else ("sobrecarga" if sel_sugg_kind.startswith("⚡") else None)
    )
    _shown_suggs = get_city_suggestions(city_filter=sel_city, kind_filter=_k_flt)
    if _shown_suggs:
        sg_l, sg_r = st.columns(2, gap="medium")
        for idx_sg, sg in enumerate(_shown_suggs):
            sg_id = sg["id"]
            is_ov_sg = sg["kind"] == "sobrecarga"
            sg_cls = "qr-suggestion-card overload" if is_ov_sg else "qr-suggestion-card"
            sg_badge = "⚡ Atenção sensorial" if is_ov_sg else "🌿 Local calmo sugerido"
            sg_chips = "".join(
                f'<span class="qr-reason-chip">{html.escape(str(r))}</span>'
                for r in sg.get("reasons", [])
            )
            live_info = _live_checkins.get(sg_id)
            live_html = ""
            if live_info:
                lv_cls = "qr-live-badge warn" if live_info["status_tone"] == "sobrecarga" else "qr-live-badge"
                live_html = f'<div class="{lv_cls}">🌡️ {html.escape(live_info["summary_line"])}</div>'
            with (sg_l if idx_sg % 2 == 0 else sg_r):
                _render_html(
                    f"""
                    <div class="{sg_cls}">
                      <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:0.3rem;">
                        <strong style="font-size:0.95rem; color:{palette['text']};">{html.escape(sg['name'])}</strong>
                        <span style="font-size:0.75rem; font-weight:700; color:{palette['muted']};">{sg_badge} • {html.escape(sg['city'])}</span>
                      </div>
                      <div style="margin-top:0.25rem;">{sg_chips}</div>
                      <div style="font-size:0.8rem; color:{palette['muted']}; margin-top:0.35rem;">🕒 {html.escape(sg['peak_hours'])}</div>
                      <div style="font-size:0.82rem; color:{palette['text']}; margin-top:0.2rem; line-height:1.4;">{html.escape(sg['tip'])}</div>
                      {live_html}
                    </div>
                    """
                )
                sa1, sa2, sa3 = st.columns([1.0, 0.85, 1.15], gap="small")
                with sa1:
                    if st.button("➕ Salvar", use_container_width=True, key=f"save_sugg_{sg_id}"):
                        cur_places = list(st.session_state.get("marked_places", []))
                        if not any(x.get("name") == sg["name"] for x in cur_places):
                            cur_places.insert(
                                0,
                                create_marked_place(
                                    name=sg["name"],
                                    kind=sg["kind"],
                                    reasons=sg.get("reasons", []),
                                    note=sg.get("tip", ""),
                                    lat=sg["lat"],
                                    lon=sg["lon"],
                                ),
                            )
                            st.session_state["marked_places"] = cur_places
                            st.session_state["sky_bonus_drops"] = int(st.session_state.get("sky_bonus_drops", 0)) + 3
                            _persist_active_sky()
                            st.toast(f"'{sg['name']}' salvo no seu mapa (+3 gotinhas)! 📌")
                            st.rerun()
                        else:
                            st.toast("Esse espaço já está salvo na sua conta.")
                with sa2:
                    if st.button("🧭 Ir", use_container_width=True, key=f"go_sugg_{sg_id}"):
                        st.session_state["pending_dest"] = f"{sg['name']}, {sg['city']}"
                        st.session_state["active_view"] = "planejar"
                        st.rerun()
                with sa3:
                    with st.popover("🌡️ Como está?", use_container_width=True):
                        st.caption(f"Relato rápido e anônimo para {sg['name']}")
                        c_crowd = st.radio(
                            "Movimento / lotação",
                            options=list(CHECKIN_CROWD_OPTIONS.keys()),
                            format_func=lambda k: CHECKIN_CROWD_OPTIONS[k][0],
                            horizontal=True,
                            key=f"ck_crowd_{sg_id}",
                        )
                        c_noise = st.radio(
                            "Barulho",
                            options=list(CHECKIN_NOISE_OPTIONS.keys()),
                            format_func=lambda k: CHECKIN_NOISE_OPTIONS[k][0],
                            horizontal=True,
                            key=f"ck_noise_{sg_id}",
                        )
                        c_temp = st.radio(
                            "Temperatura",
                            options=list(CHECKIN_TEMP_OPTIONS.keys()),
                            format_func=lambda k: CHECKIN_TEMP_OPTIONS[k][0],
                            horizontal=True,
                            key=f"ck_temp_{sg_id}",
                        )
                        c_light = st.radio(
                            "Claridade / luz",
                            options=list(CHECKIN_LIGHT_OPTIONS.keys()),
                            format_func=lambda k: CHECKIN_LIGHT_OPTIONS[k][0],
                            horizontal=True,
                            key=f"ck_light_{sg_id}",
                        )
                        if st.button("Enviar relato (+2 gotinhas)", type="primary", use_container_width=True, key=f"ck_send_{sg_id}"):
                            record_sensory_checkin(
                                place_id=sg_id,
                                place_name=sg["name"],
                                crowd=c_crowd,
                                noise=c_noise,
                                temp=c_temp,
                                light=c_light,
                                lat=sg["lat"],
                                lon=sg["lon"],
                            )
                            st.session_state["sky_bonus_drops"] = int(st.session_state.get("sky_bonus_drops", 0)) + 2
                            _persist_active_sky()
                            st.toast("Relato ao vivo atualizado (+2 gotinhas)! 🌡️")
                            st.rerun()

    # Seção Meus Espaços Marcados (grade de 2 colunas com filtro e remoção)
    _render_html('<div style="height:0.65rem;"></div>')
    st.markdown("### 🗂️ Meus espaços marcados")
    if _marked_list:
        flt_sp = st.radio(
            "Filtrar espaços",
            options=["Todos", "⚠️ Sobrecarga", "🌿 Me ajudam"],
            horizontal=True,
            label_visibility="collapsed",
            key="filter_marked_spaces",
        )
        shown_spaces = [
            mp for mp in _marked_list
            if flt_sp == "Todos"
            or (flt_sp.startswith("⚠️") and mp.get("kind") == "sobrecarga")
            or (flt_sp.startswith("🌿") and mp.get("kind") != "sobrecarga")
        ]
        if shown_spaces:
            mc_l, mc_r = st.columns(2, gap="medium")
            for idx_s, mp in enumerate(shown_spaces):
                is_ov_card = mp.get("kind") == "sobrecarga"
                card_cls = "qr-space-card qr-space-overload" if is_ov_card else "qr-space-card qr-space-help"
                badge_txt = "⚠️ Gera sobrecarga" if is_ov_card else "🌿 Espaço que ajuda"
                map_badge = " • 📍 No mapa" if (mp.get("lat") is not None and mp.get("lon") is not None) else ""
                chips_html = "".join(
                    f'<span class="qr-reason-chip">{html.escape(str(r))}</span>'
                    for r in (mp.get("reasons") or [])
                )
                note_html = (
                    f'<div style="font-size:0.84rem; color:{palette["muted"]}; margin-top:0.35rem;">{html.escape(str(mp.get("note", "")))}</div>'
                    if mp.get("note")
                    else ""
                )
                with (mc_l if idx_s % 2 == 0 else mc_r):
                    _render_html(
                        f'''
                        <div class="{card_cls}">
                          <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:0.35rem;">
                            <strong style="font-size:0.96rem; color:{palette["text"]};">{html.escape(str(mp.get("name", "")))}</strong>
                            <span style="font-size:0.78rem; font-weight:700; color:{palette["muted"]};">{badge_txt}{map_badge}</span>
                          </div>
                          <div style="margin-top:0.25rem;">{chips_html}</div>
                          {note_html}
                        </div>
                        '''
                    )
                    if st.button("🗑️ Remover", key=f"del_space_{mp.get('id', idx_s)}"):
                        st.session_state["marked_places"] = [
                            x for x in _marked_list if x.get("id") != mp.get("id")
                        ]
                        _persist_active_sky()
                        st.toast("Espaço removido da sua conta.")
                        st.rerun()
        else:
            st.caption("Nenhum espaço marcado nessa categoria ainda.")
    else:
        st.caption("Você ainda não marcou nenhum espaço. Use o formulário acima para registrar locais que geram sobrecarga ou que te trazem calma.")

    _render_html('<div style="height:0.65rem;"></div>')
    with st.expander("🪑 Pontos de descanso encontrados automaticamente no trajeto", expanded=False):
        if state["refuges"]:
            st.caption(f"Encontramos {len(state['refuges'])} espaços tranquilos perto do seu trajeto.")
            cards = "".join(
                f'<div class="qr-refuge-card"><div style="font-weight:700; color:{palette["text"]}; margin-bottom:0.2rem;">{html.escape(r["name"])}</div><div style="font-size:0.84rem; color:{palette["accent"]}; font-weight:700;">{html.escape(r["kind"])}</div></div>'
                for r in state["refuges"][:8]
            )
            _render_html(f'<div class="qr-refuge-grid">{cards}</div>')
        else:
            _render_html(
                f"""
                <div class="qr-hero-card">
                  <div style="font-weight:800; font-size:1rem; color:{palette['text']}; margin-bottom:0.35rem;">
                    Nenhum parque cadastrado pelo mapa aberto neste trecho agora
                  </div>
                  <div style="font-size:0.88rem; color:{palette['muted']}; line-height:1.5;">
                    Você ainda pode descansar em ruas internas arborizadas, entradas de bibliotecas, cafés calmos ou iniciar uma respiração guiada com o Nino.
                  </div>
                </div>
                """
            )
        btn_l1, btn_l2 = st.columns(2, gap="small")
        with btn_l1:
            if st.button("🫁 Abrir Modo Pausa", type="primary", use_container_width=True, key="locais_open_pause"):
                st.session_state["return_to_walking"] = False
                st.session_state["active_view"] = "pausa"
                st.rerun()
        with btn_l2:
            if st.button("🔄 Atualizar refúgios", use_container_width=True, key="locais_refresh_refuges"):
                fetch_corridor_elements.clear()
                _compute_and_store_route(origin_text, dest_text)
                st.toast("Busca de locais calmos atualizada 🌿")
                st.rerun()

    # Grade horizontal full-width para os 3 Cartões CAA (aproveitando 100% da tela)
    _render_html('<div style="height:0.9rem;"></div>')
    st.markdown("### 💬 Cartões rápidos de comunicação (CAA)")
    st.caption("Toque em qualquer cartão para ampliar na tela e mostrar com facilidade quando não quiser falar:")
    caa_cols = st.columns(len(CAA_QUICK_CARDS), gap="medium")
    for idx_c, (title_caa, body_caa) in enumerate(CAA_QUICK_CARDS):
        with caa_cols[idx_c]:
            _render_html(
                f"""
                <div class="qr-caa-card" style="min-height:112px;">
                  <div style="font-weight:700; font-size:0.97rem; color:{palette['text']};">{html.escape(title_caa)}</div>
                  <div style="font-size:0.86rem; color:{palette['muted']}; margin-top:0.28rem; line-height:1.45;">{html.escape(body_caa)}</div>
                </div>
                """
            )
            if st.button("Ampliar na tela", use_container_width=True, key=f"open_caa_{idx_c}"):
                st.session_state["active_caa_idx"] = idx_c
                st.rerun()
