"""Tela Planejar Rota, Modal Reportar Condição Agora e Modo Caminhada do QRota."""

from __future__ import annotations

from typing import Any, Callable, Dict, Tuple

from src.app_helpers import *


@st.dialog("⊕ Reportar Condição Agora")
def _open_report_condition_modal(
    default_place_name: str,
    origin_coords: Tuple[float, float],
    transport_mode: str,
    persist_fn: Callable[[], None],
) -> None:
    """Formulário rápido de 1 toque fiel à referência com botões-pílula coloridos por categoria."""
    st.caption(
        "Formulário rápido de 1 toque. Ajude outras pessoas a saberem como está este local em tempo real."
    )
    place_types = [
        "Local geral / Rua",
        "Ônibus / Transporte",
        "Estação / Terminal",
        "Parque / Praça",
        "Comércio / Shopping",
        "Biblioteca / Espaço Cultural",
    ]

    def _pill_selector(
        state_key: str,
        title_html: str,
        options_dict: Dict[str, Tuple[str, float]],
        default_key: str,
        group_key: str,
    ) -> str:
        cur_val = st.session_state.get(state_key, default_key)
        if cur_val not in options_dict:
            cur_val = default_key
        _render_html(f'<div class="qr-modal-sec-lbl">{title_html}</div>')
        with st.container(key=group_key):
            cols = st.columns(len(options_dict), gap="small")
            for idx_o, (opt_k, (opt_lbl, _)) in enumerate(options_dict.items()):
                with cols[idx_o]:
                    if st.button(
                        opt_lbl,
                        type="primary" if cur_val == opt_k else "secondary",
                        use_container_width=True,
                        key=f"{group_key}_{opt_k}",
                    ):
                        st.session_state[state_key] = opt_k
                        st.rerun()
        return st.session_state.get(state_key, default_key)

    c_crowd = _pill_selector(
        "modal_val_crowd",
        "👥 Lotação de pessoas",
        CHECKIN_CROWD_OPTIONS,
        "moderado",
        "modal_grp_crowd",
    )
    c_noise = _pill_selector(
        "modal_val_noise",
        "🔊 Barulho e som ambiente",
        CHECKIN_NOISE_OPTIONS,
        "moderado",
        "modal_grp_noise",
    )
    c_temp = _pill_selector(
        "modal_val_temp",
        "🌡️ Sensação térmica",
        CHECKIN_TEMP_OPTIONS,
        "agradavel",
        "modal_grp_temp",
    )
    c_light = _pill_selector(
        "modal_val_light",
        "☀️ Iluminação e luzes",
        CHECKIN_LIGHT_OPTIONS,
        "suave",
        "modal_grp_light",
    )

    c_kind = st.selectbox(
        "📍 Tipo de local (opcional)",
        options=place_types,
        index=1 if transport_mode in ("onibus", "metro") else 0,
        key="modal_ck_kind",
    )
    c_note = st.text_area(
        "Nota curta acolhedora (opcional, máx. 200 caracteres)",
        placeholder="Ex.: Obra com britadeira próxima à esquina, bom evitar se estiver sem fones.",
        max_chars=200,
        height=76,
        key="modal_ck_note",
    )

    _, m_cancel, m_send = st.columns([0.7, 0.85, 1.15], gap="small", vertical_alignment="center")
    with m_cancel:
        if st.button("Cancelar", use_container_width=True, key="modal_ck_cancel"):
            st.rerun()
    with m_send:
        if st.button("Enviar Relato", type="primary", use_container_width=True, key="modal_ck_submit"):
            place_label = (default_place_name or c_kind).strip()
            pid = f"live-{abs(hash((place_label, round(origin_coords[0], 3), round(origin_coords[1], 3)))) % 100000}"
            record_sensory_checkin(
                place_id=pid,
                place_name=f"{place_label} ({c_kind})",
                crowd=c_crowd,
                noise=c_noise,
                temp=c_temp,
                light=c_light,
                note=(c_note or "").strip(),
                transport_mode=transport_mode,
                lat=origin_coords[0],
                lon=origin_coords[1],
            )
            st.session_state["sky_bonus_drops"] = int(st.session_state.get("sky_bonus_drops", 0)) + 2
            persist_fn()
            st.toast("Relato enviado ao vivo! Obrigado por cuidar da comunidade (+2 gotinhas) 🌿")
            st.rerun()


def _render_compare_bar_html(label: str, pct: int, color_hex: str, palette: Dict[str, str]) -> str:
    safe_pct = max(4, min(100, int(round(pct))))
    return (
        f'<div class="qr-cmp-row">'
        f'<span class="qr-cmp-lbl">{html.escape(label)}</span>'
        f'<div class="qr-cmp-track">'
        f'<div class="qr-cmp-fill" style="width:{safe_pct}%; background:{color_hex};"></div>'
        f'</div>'
        f'<span class="qr-cmp-val">{safe_pct}%</span>'
        f'</div>'
    )


def render_planejar_view(ctx: Dict[str, Any]) -> None:
    _active_city_suggestions = ctx["_active_city_suggestions"]
    _compute_and_store_route = ctx["_compute_and_store_route"]
    _cur_tcfg = ctx["_cur_tcfg"]
    _cur_tmode = ctx["_cur_tmode"]
    _live_checkins = ctx["_live_checkins"]
    _marked_list = ctx["_marked_list"]
    _persist_active_sky = ctx["_persist_active_sky"]
    active_idx = ctx["active_idx"]
    chosen = ctx["chosen"]
    chosen_seg = ctx["chosen_seg"]
    evaluations = ctx["evaluations"]
    festival_info = ctx["festival_info"]
    focus_mode = ctx["focus_mode"]
    gps_active = ctx["gps_active"]
    map_selected_idx = ctx["map_selected_idx"]
    palette = ctx["palette"]
    recommended_idx = ctx["recommended_idx"]
    state = ctx["state"]
    traffic = ctx["traffic"]
    weather = ctx["weather"]
    holiday_ctx = ctx.get("holiday_ctx")
    ml_prediction = ctx.get("ml_prediction")
    ai_insight = ctx.get("ai_insight")

    if st.session_state["walking_mode"]:
        # --- MODO CAMINHADA GUIADA ---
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
            speed_m_per_min=_cur_tcfg[2],
            marked_places=_marked_list,
            city_suggestions=_active_city_suggestions,
            live_checkins=_live_checkins,
        )
        components.html(map_html, height=460)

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
            if st.button("← Anterior", disabled=(step_idx == 0), use_container_width=True, key="walk_prev"):
                st.session_state["walk_step_idx"] = max(0, step_idx - 1)
                st.rerun()
        with wc2:
            if st.button("Próximo trecho →", disabled=(step_idx >= total_steps - 1), use_container_width=True, key="walk_next"):
                st.session_state["walk_step_idx"] = min(total_steps - 1, step_idx + 1)
                st.rerun()
        with wc3:
            if st.button("☕ Pausar com o Nino", use_container_width=True, key="walk_open_pause"):
                st.session_state["return_to_walking"] = True
                st.session_state["active_view"] = "pausa"
                st.rerun()
        with wc4:
            if st.button("✓ Concluir caminhada (+25)", type="primary", use_container_width=True, key="walk_finish"):
                st.session_state["walks_logged"] += 1
                _persist_active_sky()
                st.session_state["walking_mode"] = False
                st.session_state["walk_step_idx"] = 0
                st.toast("Caminhada concluída no seu ritmo! +25 Gotinhas de Calma ☁️")
                st.rerun()

        if st.button("← Voltar ao mapa", key="exit_walk_mode"):
            st.session_state["walking_mode"] = False
            st.rerun()
        return

    # =========================================================================
    # MAPA EM TELA CHEIA COM PAINÉIS FLUTUANTES (FIEL À REFERÊNCIA)
    # =========================================================================
    show_calm_zones = bool(st.session_state.get("show_calm_zones", True))
    show_overload_zones = bool(st.session_state.get("show_overload_zones", True)) and not focus_mode

    calm_count = len(state["refuges"]) + sum(1 for s in _active_city_suggestions if s.get("kind") == "ajuda")
    overload_count = len(state["hotspots"]) + sum(1 for s in _active_city_suggestions if s.get("kind") == "sobrecarga")

    filtered_refuges = state["refuges"] if show_calm_zones else []
    filtered_suggestions = [
        s for s in _active_city_suggestions
        if (s.get("kind") == "ajuda" and show_calm_zones)
        or (s.get("kind") == "sobrecarga" and show_overload_zones)
    ]

    # 1. FUNDO: MAPA FULL-BLEED 100vw x (100vh - 54px)
    with st.container(key="qr_map_bg"):
        map_html = render_leaflet_map(
            state["origin"],
            state["destination"],
            state["osrm_routes"],
            map_selected_idx,
            filtered_refuges,
            state["hotspots"],
            palette,
            show_hotspots=show_overload_zones,
            is_gps_origin=gps_active,
            speed_m_per_min=_cur_tcfg[2],
            marked_places=_marked_list,
            city_suggestions=filtered_suggestions,
            live_checkins=_live_checkins,
            full_bleed=True,
        )
        components.html(map_html, height=900)

    # 2. PAINEL FLUTUANTE ESQUERDO: PLANEJAR CAMINHO TRANQUILO + ROTAS COMPARADAS
    with st.container(key="qr_float_left"):
        with st.container(border=True, key="card_planejar_box"):
            h_left, h_right = st.columns([1.65, 1.0], gap="small", vertical_alignment="center")
            with h_left:
                _render_html(
                    '<div class="qr-plan-title"><span class="qr-plan-ico">➤</span> Planejar Caminho Tranquilo</div>'
                )
            with h_right:
                if st.button("? Como funciona", use_container_width=True, key="plan_open_como"):
                    st.session_state["active_view"] = "como"
                    st.rerun()

            o_in, o_gps = st.columns([4.6, 1.0], gap="small", vertical_alignment="center")
            with o_in:
                orig_val = st.text_input(
                    "De onde você vai sair?",
                    placeholder="De onde você vai sair?",
                    label_visibility="collapsed",
                    key="custom_orig",
                )
            with o_gps:
                components.html(_gps_locator_component_html(palette, compact=True), height=40)

            d_in, d_swap = st.columns([4.6, 1.0], gap="small", vertical_alignment="center")
            with d_in:
                dest_val = st.text_input(
                    "Para onde você quer ir?",
                    placeholder="Para onde você quer ir?",
                    label_visibility="collapsed",
                    key="custom_dest",
                )
            with d_swap:
                if st.button("⇄", use_container_width=True, key="btn_swap_main", help="Trocar partida e destino"):
                    st.session_state["pending_orig"] = dest_val
                    st.session_state["pending_dest"] = orig_val
                    st.session_state["last_preset"] = "Personalizado"
                    st.session_state["gps_origin_coords"] = None
                    st.rerun()

            _render_html(
                f'<div style="font-size:0.76rem; font-weight:600; color:{palette["muted"]}; margin:0.25rem 0 0.1rem 0;">Como você vai se locomover?</div>'
            )
            t_mode_cur = st.session_state.get("transport_mode", "caminhada")
            t_keys = list(TRANSPORT_MODES.keys())
            for row_start in (0, 3):
                rcols = st.columns(3, gap="small")
                for offset in range(3):
                    idx_m = row_start + offset
                    if idx_m < len(t_keys):
                        mk = t_keys[idx_m]
                        m_lbl = TRANSPORT_MODES[mk][0]
                        is_m = (t_mode_cur == mk)
                        with rcols[offset]:
                            if st.button(
                                m_lbl,
                                type="primary" if is_m else "secondary",
                                use_container_width=True,
                                key=f"mode_btn_{mk}",
                                help=TRANSPORT_MODES[mk][4],
                            ):
                                st.session_state["transport_mode"] = mk
                                _persist_active_sky()
                                st.rerun()

            active_flts = list(st.session_state.get("active_filters", ["Equilibrado"]))
            sensory_checks = [
                ("Mais silêncio", "🔇 Evitar ruído alto"),
                ("Menos multidão", "👥 Evitar multidões e lotação"),
                ("Menos sol e luz", "☀️ Evitar iluminação intensa / sol forte"),
                ("Mais sombra", "🌳 Preferir temperatura amena e sombra"),
                ("Equilibrado", "✨ Priorizar refúgios e zonas calmas"),
            ]
            active_count = sum(1 for k, _ in sensory_checks if k in active_flts)
            with st.expander(
                f"✨ Filtros Sensoriais ({active_count} {'ativo' if active_count == 1 else 'ativos'})",
                expanded=False,
            ):
                new_selected = []
                for idx_c, (f_key, f_lbl) in enumerate(sensory_checks):
                    if st.checkbox(f_lbl, value=(f_key in active_flts), key=f"flt_chk_{idx_c}"):
                        new_selected.append(f_key)
                if not new_selected:
                    new_selected = ["Equilibrado"]
                if set(new_selected) != set(active_flts):
                    st.session_state["active_filters"] = new_selected
                    st.session_state["pending_profile_name"] = new_selected[0]
                    st.session_state["_last_sidebar_profile"] = new_selected[0]
                    _persist_active_sky()
                    st.rerun()

                preset_options = ["Trajetos prontos..."] + list(PRESET_TRIPS.keys())
                cur_preset = st.session_state.get("last_preset", "Trajetos prontos...")
                preset_idx = preset_options.index(cur_preset) if cur_preset in preset_options else 0
                preset_choice = st.selectbox(
                    "Trajetos prontos",
                    options=preset_options,
                    index=preset_idx,
                    label_visibility="collapsed",
                )
                if preset_choice != "Trajetos prontos..." and st.session_state.get("last_preset") != preset_choice:
                    p_orig, p_dest = PRESET_TRIPS[preset_choice]
                    st.session_state["pending_orig"] = p_orig
                    st.session_state["pending_dest"] = p_dest
                    st.session_state["last_preset"] = preset_choice
                    st.session_state["gps_origin_coords"] = None
                    st.rerun()

            if st.button("✨ Encontrar rota mais calma", type="primary", use_container_width=True, key="btn_find_route"):
                if orig_val != st.session_state.get("gps_origin_label"):
                    st.session_state["gps_origin_coords"] = None
                _compute_and_store_route(orig_val, dest_val)
                st.session_state["show_route_summary"] = True
                st.toast("Rota calma atualizada no mapa 🌿")
                st.rerun()

        # Card "Rotas Comparadas" fiel à referência (abre ao buscar rota, recolhível com "✕ Limpar")
        calm_eval = evaluations[recommended_idx]
        calm_seg = calm_eval.candidate.segments[0]
        fastest_idx = min(range(len(evaluations)), key=lambda i: evaluations[i].duration_min)
        if fastest_idx == recommended_idx and len(evaluations) > 1:
            fastest_idx = next(i for i in range(len(evaluations)) if i != recommended_idx)
        fast_eval = evaluations[fastest_idx]

        sound_comfort_pct = max(12, min(98, int(round(100.0 - ((calm_seg.noise_db - 40.0) / 46.0) * 100.0))))
        crowd_comfort_pct = max(12, min(98, int(round((1.0 - calm_seg.crowd_index) * 100.0))))
        refuge_pct = max(25, min(98, int(round(40 + min(calm_eval.nearby_refuges, 6) * 10))))

        is_calm_active = (active_idx == recommended_idx)
        active_label = "Mais Calma" if is_calm_active else "Mais Rápida"

        if bool(st.session_state.get("show_route_summary", False)):
            with st.container(border=True, key="card_route_drawer"):
                ch_l, ch_r = st.columns([1.7, 0.9], gap="small", vertical_alignment="center")
                with ch_l:
                    _render_html(
                        '<div class="qr-plan-title"><span class="qr-plan-ico">🧭</span> Rotas Comparadas</div>'
                    )
                with ch_r:
                    if st.button("✕ Limpar", use_container_width=True, key="btn_clear_cmp"):
                        st.session_state["show_route_summary"] = False
                        st.rerun()

                calm_box_cls = "qr-cmp-box qr-cmp-active" if is_calm_active else "qr-cmp-box"
                fast_box_cls = "qr-cmp-box qr-cmp-active" if not is_calm_active else "qr-cmp-box"
                calm_on_map = '<span class="qr-cmp-onmap">✓ No mapa</span>' if is_calm_active else ""
                fast_on_map = '<span class="qr-cmp-onmap">✓ No mapa</span>' if not is_calm_active else ""

                bars_html = (
                    _render_compare_bar_html("Conforto sonoro:", sound_comfort_pct, "#14B8A6", palette)
                    + _render_compare_bar_html("Fluxo de pessoas:", crowd_comfort_pct, "#A855F7", palette)
                    + _render_compare_bar_html("Zonas calmas / refúgios:", refuge_pct, "#10B981", palette)
                )

                _render_html(
                    f"""
                    <div class="{calm_box_cls}">
                      <div class="qr-cmp-top">
                        <span class="qr-cmp-pill-calm">✨ Rota Mais Calma (QRota)</span>
                        {calm_on_map}
                      </div>
                      <div class="qr-cmp-meta">
                        <strong class="qr-cmp-time">🕒 {html.escape(calm_eval.duration_text)}</strong>
                        <span class="qr-cmp-dist">{html.escape(calm_eval.distance_text)}</span>
                      </div>
                      <div class="qr-cmp-bars">{bars_html}</div>
                    </div>

                    <div class="{fast_box_cls}">
                      <div class="qr-cmp-top">
                        <span class="qr-cmp-pill-fast">⚡ Rota Mais Rápida</span>
                        {fast_on_map}
                      </div>
                      <div class="qr-cmp-meta">
                        <strong class="qr-cmp-time">🕒 {html.escape(fast_eval.duration_text)}</strong>
                        <span class="qr-cmp-dist">{html.escape(fast_eval.distance_text)}</span>
                      </div>
                      <div class="qr-cmp-desc">
                        Mais exposta a tráfego intenso e ruídos sonoros, indicada quando o tempo é a única prioridade.
                      </div>
                    </div>
                    """
                )

                if len(evaluations) >= 2:
                    if st.button(
                        f"Alternar exibição no mapa (atualmente: {active_label})",
                        use_container_width=True,
                        key="btn_toggle_map_route",
                    ):
                        st.session_state["manual_route_idx"] = fastest_idx if is_calm_active else recommended_idx
                        st.session_state["routes_compared"] = True
                        _persist_active_sky()
                        st.rerun()

                cta_walk, cta_gmaps = st.columns([1.1, 1.0], gap="small")
                with cta_walk:
                    if st.button("🧭 Iniciar caminho", type="primary", use_container_width=True, key="btn_start_walk"):
                        st.session_state["walking_mode"] = True
                        st.session_state["walk_step_idx"] = 0
                        st.session_state["return_to_walking"] = False
                        st.rerun()
                with cta_gmaps:
                    _active_osrm = state["osrm_routes"][min(active_idx, len(state["osrm_routes"]) - 1)]
                    _gmaps_url = _build_google_maps_url(
                        state["origin"],
                        state["destination"],
                        _active_osrm,
                        _cur_tmode,
                    )
                    st.link_button("📱 Google Maps", _gmaps_url, use_container_width=True)

                with st.expander("🧠 IA Sensorial e trecho a trecho", expanded=False):
                    why_text = explain_recommendation(chosen, evaluations, weather, traffic, transport_mode=_cur_tmode)
                    if ai_insight is not None and ml_prediction is not None:
                        st.caption(
                            f"IA Sensorial: {ai_insight.risk_badge} (confiança {ml_prediction.confidence_pct}%) • "
                            f"{weather.condition_icon} {weather.temperature_c:.0f}°C"
                        )
                    st.caption(why_text)
                    if holiday_ctx and holiday_ctx.is_holiday:
                        st.caption(f"📅 Feriado: {holiday_ctx.name}")
                    if festival_info.key != "nenhuma" and festival_info.sensory_tip:
                        st.caption(f"✨ {festival_info.name}: {festival_info.sensory_tip}")
                    if chosen.timeline:
                        for cue in chosen.timeline:
                            icon_c = "⚠️" if cue.level == "atencao" else "✓"
                            st.caption(f"{icon_c} {cue.order}. {cue.street_name} ({cue.distance_m} m) — {cue.tip}")
        else:
            with st.container(border=True, key="card_route_pill_collapsed"):
                if st.button(
                    f"🧭 Ver Rotas Comparadas ({calm_eval.duration_text} • {calm_eval.distance_text})",
                    use_container_width=True,
                    key="btn_open_cmp",
                ):
                    st.session_state["show_route_summary"] = True
                    st.rerun()

    # 3. PAINEL FLUTUANTE DIREITO: CAMADAS DO MAPA + BOTÃO ÂMBAR REPORTAR CONDIÇÃO
    if not focus_mode:
        with st.container(key="qr_float_right"):
            with st.container(border=True, key="qr_layers_box"):
                _render_html(
                    f'<div style="font-size:0.82rem; font-weight:700; color:{palette["text"]}; padding-bottom:0.42rem; margin-bottom:0.42rem; border-bottom:1px solid {palette["border"]};">🗂️ Camadas do Mapa</div>'
                )
                new_calm = st.checkbox(
                    f"🟢 🌲 Zonas Calmas ({calm_count})",
                    value=show_calm_zones,
                    key="chk_layer_calm",
                )
                new_over = st.checkbox(
                    f"🟠 ⚠️ Pontos de Sobrecarga ({overload_count})",
                    value=bool(st.session_state.get("show_overload_zones", True)),
                    key="chk_layer_overload",
                )
                if (
                    new_calm != show_calm_zones
                    or new_over != bool(st.session_state.get("show_overload_zones", True))
                ):
                    st.session_state["show_calm_zones"] = new_calm
                    st.session_state["show_overload_zones"] = new_over
                    st.rerun()

            if st.button(
                "⊕ Reportar condição",
                use_container_width=True,
                key="btn_open_report_modal",
                help="Formulário rápido de 1 toque para avisar como está este local agora",
            ):
                _open_report_condition_modal(
                    state.get("orig_name", ""),
                    state["origin"],
                    _cur_tmode,
                    _persist_active_sky,
                )
