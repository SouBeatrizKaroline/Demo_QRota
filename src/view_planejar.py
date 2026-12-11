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
    """Formulário rápido de 1 toque inspirado no protótipo para relatos sensoriais em tempo real."""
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
    st.markdown("**👥 Lotação de pessoas**")
    c_crowd = st.radio(
        "Lotação de pessoas",
        options=list(CHECKIN_CROWD_OPTIONS.keys()),
        format_func=lambda k: CHECKIN_CROWD_OPTIONS[k][0],
        horizontal=True,
        label_visibility="collapsed",
        key="modal_ck_crowd",
    )
    st.markdown("**🔊 Barulho e som ambiente**")
    c_noise = st.radio(
        "Barulho e som ambiente",
        options=list(CHECKIN_NOISE_OPTIONS.keys()),
        format_func=lambda k: CHECKIN_NOISE_OPTIONS[k][0],
        horizontal=True,
        label_visibility="collapsed",
        key="modal_ck_noise",
    )
    st.markdown("**🌡️ Sensação térmica**")
    c_temp = st.radio(
        "Sensação térmica",
        options=list(CHECKIN_TEMP_OPTIONS.keys()),
        format_func=lambda k: CHECKIN_TEMP_OPTIONS[k][0],
        horizontal=True,
        label_visibility="collapsed",
        key="modal_ck_temp",
    )
    st.markdown("**☀️ Iluminação e luzes**")
    c_light = st.radio(
        "Iluminação e luzes",
        options=list(CHECKIN_LIGHT_OPTIONS.keys()),
        format_func=lambda k: CHECKIN_LIGHT_OPTIONS[k][0],
        horizontal=True,
        label_visibility="collapsed",
        key="modal_ck_light",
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

    m_cancel, m_send = st.columns([0.9, 1.3], gap="small")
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


def render_planejar_view(ctx: Dict[str, Any]) -> None:
    _active_city_suggestions = ctx["_active_city_suggestions"]
    _compute_and_store_route = ctx["_compute_and_store_route"]
    _cur_tcfg = ctx["_cur_tcfg"]
    _cur_tmode = ctx["_cur_tmode"]
    _light_pill = ctx["_light_pill"]
    _live_checkins = ctx["_live_checkins"]
    _marked_chip = ctx["_marked_chip"]
    _marked_list = ctx["_marked_list"]
    _persist_active_sky = ctx["_persist_active_sky"]
    _traffic_pill = ctx["_traffic_pill"]
    _weather_pill = ctx["_weather_pill"]
    active_idx = ctx["active_idx"]
    chosen = ctx["chosen"]
    chosen_seg = ctx["chosen_seg"]
    emotion_key = ctx["emotion_key"]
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

        if not focus_mode and emotion_key != "sobrecarga" and not st.session_state.get("walk_checkin_dismissed", False):
            _is_bus = (_cur_tmode == "onibus")
            _crowd_opts = CHECKIN_TRANSIT_CROWD_OPTIONS if _is_bus else CHECKIN_CROWD_OPTIONS
            _step_place_name = (
                chosen.timeline[step_idx].street_name
                if chosen.timeline and step_idx < len(chosen.timeline)
                else chosen.candidate.name
            )
            _step_pid = f"route-{abs(hash(_step_place_name)) % 100000}"
            _render_html(
                f"""
                <div class="qr-checkin-card">
                  <div style="font-weight:800; font-size:0.94rem; color:{palette['text']};">
                    🌡️ Como está {html.escape(_step_place_name)} agora?
                  </div>
                  <div style="font-size:0.8rem; color:{palette['muted']}; margin-top:0.15rem;">
                    Relato rápido e anônimo (3 toques) para ajudar quem passar por aqui nos próximos minutos.
                  </div>
                </div>
                """
            )
            ck1, ck2, ck3 = st.columns(3, gap="small")
            with ck1:
                w_crowd = st.radio(
                    "Lotação" if _is_bus else "Movimento",
                    options=list(_crowd_opts.keys()),
                    format_func=lambda k: _crowd_opts[k][0],
                    horizontal=True,
                    key="walk_ck_crowd",
                )
            with ck2:
                w_noise = st.radio(
                    "Barulho",
                    options=list(CHECKIN_NOISE_OPTIONS.keys()),
                    format_func=lambda k: CHECKIN_NOISE_OPTIONS[k][0],
                    horizontal=True,
                    key="walk_ck_noise",
                )
            with ck3:
                w_temp = st.radio(
                    "Temperatura",
                    options=list(CHECKIN_TEMP_OPTIONS.keys()),
                    format_func=lambda k: CHECKIN_TEMP_OPTIONS[k][0],
                    horizontal=True,
                    key="walk_ck_temp",
                )
            wck_a, wck_b = st.columns([1.4, 0.8], gap="small")
            with wck_a:
                if st.button("✓ Enviar relato ao vivo (+2 gotinhas)", type="primary", use_container_width=True, key="walk_ck_send"):
                    record_sensory_checkin(
                        place_id=_step_pid,
                        place_name=_step_place_name,
                        crowd=w_crowd,
                        noise=w_noise,
                        temp=w_temp,
                        transport_mode=_cur_tmode,
                        lat=state["origin"][0],
                        lon=state["origin"][1],
                    )
                    st.session_state["sky_bonus_drops"] = int(st.session_state.get("sky_bonus_drops", 0)) + 2
                    st.session_state["walk_checkin_dismissed"] = True
                    _persist_active_sky()
                    st.toast("Obrigado! Seu relato ao vivo ajuda a comunidade (+2 gotinhas) 🌿")
                    st.rerun()
            with wck_b:
                if st.button("Agora não", use_container_width=True, key="walk_ck_skip"):
                    st.session_state["walk_checkin_dismissed"] = True
                    st.rerun()

        if st.button("← Voltar para o planejamento da rota", key="exit_walk_mode"):
            st.session_state["walking_mode"] = False
            st.rerun()
        return

    # =========================================================================
    # TELA PRINCIPAL ESPACIAL (INSPIRADA NO PROTÓTIPO: PAINEL ESQUERDO + MAPA)
    # =========================================================================
    if not focus_mode and festival_info.key != "nenhuma" and festival_info.sensory_tip:
        _render_html(
            f'<div class="qr-corr-banner"><strong>{html.escape(festival_info.name)}:</strong> {html.escape(festival_info.sensory_tip)}</div>'
        )

    show_calm_zones = bool(st.session_state.get("show_calm_zones", True))
    show_overload_zones = bool(st.session_state.get("show_overload_zones", True)) and not focus_mode
    map_expanded = bool(st.session_state.get("map_expanded", False))

    calm_count = len(state["refuges"]) + sum(1 for s in _active_city_suggestions if s.get("kind") == "ajuda")
    overload_count = len(state["hotspots"]) + sum(1 for s in _active_city_suggestions if s.get("kind") == "sobrecarga")

    filtered_refuges = state["refuges"] if show_calm_zones else []
    filtered_suggestions = [
        s for s in _active_city_suggestions
        if (s.get("kind") == "ajuda" and show_calm_zones)
        or (s.get("kind") == "sobrecarga" and show_overload_zones)
    ]

    if map_expanded:
        fs_top1, fs_top2, fs_top3 = st.columns([2.6, 1.0, 0.9], gap="small")
        _hol_pill = (
            f'<span class="qr-ctx-pill">📅 {html.escape(holiday_ctx.name)}</span>'
            if (holiday_ctx and holiday_ctx.is_holiday)
            else ""
        )
        with fs_top1:
            _render_html(
                f'<div class="qr-ctx-pill-row" style="justify-content:flex-start; margin-bottom:0.2rem;">'
                f'{_weather_pill}{_light_pill}{_traffic_pill}{_hol_pill}{_marked_chip}</div>'
            )
        with fs_top2:
            if not focus_mode:
                st.markdown('<span class="qr-report-anchor"></span>', unsafe_allow_html=True)
                if st.button("⊕ Reportar condição", use_container_width=True, key="btn_report_fs"):
                    _open_report_condition_modal(state.get("orig_name", ""), state["origin"], _cur_tmode, _persist_active_sky)
        with fs_top3:
            if st.button("✕ Sair da tela cheia", use_container_width=True, key="btn_toggle_map_fs"):
                st.session_state["map_expanded"] = False
                st.rerun()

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
        )
        components.html(map_html, height=680)
        mc1, mc2, mc3 = st.columns([1.4, 1.0, 1.0], gap="small")
        with mc1:
            if st.button("🧭 Iniciar caminho agora", type="primary", use_container_width=True, key="fs_start_walk"):
                st.session_state["walking_mode"] = True
                st.session_state["walk_step_idx"] = 0
                st.session_state["map_expanded"] = False
                st.rerun()
        with mc2:
            if st.button("☕ Modo Pausa", use_container_width=True, key="fs_open_pause"):
                st.session_state["active_view"] = "pausa"
                st.rerun()
        with mc3:
            if st.button("📋 Mostrar painel lateral", use_container_width=True, key="fs_close_map"):
                st.session_state["map_expanded"] = False
                st.rerun()
        return

    # Layout espacial 2 colunas: Esquerda (Planejar Caminho Tranquilo + IA) | Direita (Mapa Protagonista)
    col_plan, col_map = st.columns([1.05, 2.15], gap="large")

    with col_plan:
        # --- CARD FLUTUANTE "PLANEJAR CAMINHO TRANQUILO" ---
        with st.container(border=True):
            st.markdown('<span class="qr-plan-card-anchor"></span>', unsafe_allow_html=True)
            h_left, h_right = st.columns([1.75, 0.95], gap="small")
            with h_left:
                _render_html(
                    f'<div class="qr-plan-heading" style="margin-bottom:0.2rem; font-size:1.05rem;">'
                    f'<span style="color:{palette["accent"]};">➤</span> Planejar Caminho Tranquilo'
                    f'</div>'
                )
            with h_right:
                if st.button("? Como funciona", use_container_width=True, key="plan_open_como"):
                    st.session_state["active_view"] = "como"
                    st.rerun()

            o_in, o_gps = st.columns([4.2, 1.0], gap="small")
            with o_in:
                orig_val = st.text_input(
                    "De onde você vai sair?",
                    placeholder="De onde você vai sair? (rua, local ou CEP)",
                    label_visibility="collapsed",
                    key="custom_orig",
                )
            with o_gps:
                components.html(_gps_locator_component_html(palette, compact=True), height=44)

            d_in, d_swap = st.columns([4.2, 1.0], gap="small")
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

            # Como você vai se locomover? (grade limpa sem scrollbar horizontal)
            st.markdown(
                f'<div style="font-size:0.78rem; font-weight:700; color:{palette["muted"]}; margin:0.35rem 0 0.3rem 0;">Como você vai se locomover?</div>',
                unsafe_allow_html=True,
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
                                st.toast(f"Modo alterado para {m_lbl}")
                                st.rerun()

            # Accordion de Filtros Sensoriais em checklist limpo (igual ao protótipo)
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

                st.caption("Trajetos prontos para testar")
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
                st.toast("Caminho mais calmo atualizado no mapa! 🗺️")
                st.rerun()

        # --- RESUMO DA ROTA RECOMENDADA + IA SENSORIAL ---
        why_text = explain_recommendation(chosen, evaluations, weather, traffic, transport_mode=_cur_tmode)
        noise_ratio = max(0.08, min(1.0, (chosen_seg.noise_db - 42.0) / 44.0))
        route_badge = (
            f"{chosen.comfort_label} • Recomendado"
            if active_idx == recommended_idx
            else f"{chosen.comfort_label} • Alternativa"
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
              {f'<div style="background:{palette["warn_soft"]}; border:1px solid #DC2626; border-radius:12px; padding:0.5rem 0.72rem; font-size:0.82rem; color:{palette["text"]}; margin-bottom:0.6rem;">⚠️ <strong>Sobrecarga marcada no trajeto:</strong> {html.escape(", ".join(chosen.personal_overloads))}</div>' if getattr(chosen, "personal_overloads", ()) else ""}
              {f'<div style="background:{palette["good_soft"]}; border:1px solid {palette["good"]}; border-radius:12px; padding:0.5rem 0.72rem; font-size:0.82rem; color:{palette["text"]}; margin-bottom:0.6rem;">🌿 <strong>Seu espaço de apoio perto da rota:</strong> {html.escape(", ".join(chosen.personal_helps))}</div>' if getattr(chosen, "personal_helps", ()) else ""}
              <div class="qr-why-box">
                <strong>Por que este caminho?</strong><br/>
                {html.escape(why_text)}
              </div>
            </div>
            """
        )

        if ai_insight is not None and ml_prediction is not None:
            _ai_bg = palette["good_soft"] if ai_insight.risk_tone == "good" else palette["warn_soft"]
            _ai_bd = palette["good"] if ai_insight.risk_tone == "good" else palette["warn"]
            _render_html(
                f"""
                <div style="background:{_ai_bg}; border:1px solid {_ai_bd}; border-radius:14px; padding:0.62rem 0.8rem; margin:0.35rem 0 0.65rem 0;">
                  <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:0.3rem;">
                    <strong style="font-size:0.84rem; color:{palette['text']};">🧠 IA Sensorial • {html.escape(ai_insight.risk_badge)}</strong>
                    <span style="font-size:0.74rem; color:{palette['muted']};">Confiança {ml_prediction.confidence_pct}%</span>
                  </div>
                  <div style="font-size:0.8rem; color:{palette['text']}; margin-top:0.25rem; line-height:1.42;">{html.escape(ai_insight.explanation)}</div>
                  {f'<div style="font-size:0.78rem; color:{palette["muted"]}; margin-top:0.2rem;">{html.escape(ai_insight.zones_summary)}</div>' if ai_insight.zones_summary else ''}
                  {f'<div style="font-size:0.78rem; color:{palette["accent"]}; font-weight:600; margin-top:0.2rem;">✨ {html.escape(ai_insight.personalized_note)}</div>' if ai_insight.personalized_note else ''}
                </div>
                """
            )

        cta_walk, cta_gmaps = st.columns([1.25, 1.0], gap="small")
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

        with st.expander("📊 Detalhes sensoriais e alternativas", expanded=False):
            _render_html(
                f"""
                {_meter_html("Som na rua", chosen.noise_label, noise_ratio, palette)}
                {_meter_html("Movimento de pessoas", chosen.traffic_label, chosen_seg.crowd_index, palette)}
                {_meter_html("Claridade e sol", chosen.glare_label, chosen_seg.glare_index, palette)}
                {_timeline_strip_html(chosen.timeline, palette)}
                """
            )
            if len(evaluations) >= 2 and not focus_mode:
                _other_evs = [ev for _idx_e, ev in enumerate(evaluations) if _idx_e != active_idx]
                if _other_evs:
                    _worst_alt = min(_other_evs, key=lambda ev: ev.comfort_score)
                    _render_html(_comparison_bars_html(chosen, _worst_alt, palette))
                for _ri, _rev in enumerate(evaluations):
                    _is_act = (_ri == active_idx)
                    _r_title = (
                        f"Mais calma • {_rev.comfort_score}% conforto"
                        if _ri == recommended_idx
                        else f"Alternativa {_ri + 1} • {_rev.comfort_score}% conforto"
                    )
                    if _is_act:
                        _render_html(
                            f"""
                            <div class="qr-route-card-active">
                              <div style="display:flex; justify-content:space-between; align-items:center;">
                                <strong style="font-size:0.9rem;">{html.escape(_r_title)}</strong>
                                <span>◉</span>
                              </div>
                              <div style="font-size:0.84rem; opacity:0.94; margin-top:0.12rem;">{html.escape(_rev.duration_text)} • {html.escape(_rev.distance_text)}</div>
                            </div>
                            """
                        )
                    else:
                        if st.button(
                            f"○ {_r_title} ({_rev.duration_text})",
                            use_container_width=True,
                            key=f"quick_pick_{_ri}",
                        ):
                            st.session_state["manual_route_idx"] = _ri
                            st.session_state["routes_compared"] = True
                            _persist_active_sky()
                            st.rerun()

    with col_map:
        # Barra superior do mapa: Contexto ao vivo + Camadas do Mapa + Botão Âmbar "Reportar condição"
        m_ctx, m_lay, m_rep, m_fs = st.columns([2.1, 1.05, 1.05, 0.42], gap="small")
        _map_hol_pill = (
            f'<span class="qr-ctx-pill">📅 {html.escape(holiday_ctx.name)}</span>'
            if (holiday_ctx and holiday_ctx.is_holiday)
            else ""
        )
        with m_ctx:
            _render_html(
                f"""
                <div class="qr-ctx-pill-row" style="justify-content:flex-start; margin-bottom:0.25rem;">
                  {_weather_pill}
                  {_light_pill}
                  {_traffic_pill}
                  {_map_hol_pill}
                  {_marked_chip}
                </div>
                """
            )
        with m_lay:
            if not focus_mode:
                with st.popover("🗺️ Camadas do Mapa", use_container_width=True):
                    st.caption("Mostrar ou ocultar camadas no mapa")
                    new_calm = st.checkbox(
                        f"🟢 Zonas Calmas ({calm_count})",
                        value=show_calm_zones,
                        key="chk_layer_calm",
                    )
                    new_over = st.checkbox(
                        f"🟠 Pontos de Sobrecarga ({overload_count})",
                        value=bool(st.session_state.get("show_overload_zones", True)),
                        key="chk_layer_overload",
                    )
                    new_sugg = st.checkbox(
                        "✨ Sugestões pré-mapeadas da cidade",
                        value=bool(st.session_state.get("show_city_suggestions", True)),
                        key="chk_layer_city_sugg",
                    )
                    if (
                        new_calm != show_calm_zones
                        or new_over != bool(st.session_state.get("show_overload_zones", True))
                        or new_sugg != bool(st.session_state.get("show_city_suggestions", True))
                    ):
                        st.session_state["show_calm_zones"] = new_calm
                        st.session_state["show_overload_zones"] = new_over
                        st.session_state["show_city_suggestions"] = new_sugg
                        st.rerun()
        with m_rep:
            if not focus_mode:
                st.markdown('<span class="qr-report-anchor"></span>', unsafe_allow_html=True)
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
        with m_fs:
            if st.button("⛶", use_container_width=True, key="btn_toggle_map_fs", help="Abrir mapa em tela cheia"):
                st.session_state["map_expanded"] = True
                st.rerun()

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
        )
        components.html(map_html, height=625)

        hotspot_legend = (
            ""
            if not show_overload_zones
            else '<span><span class="qr-dot" style="background:#F59E0B;"></span>Pontos de sobrecarga / paradas</span>'
        )
        calm_legend = (
            ""
            if not show_calm_zones
            else '<span><span class="qr-dot" style="background:#22C55E;"></span>Zonas calmas e parques</span>'
        )
        _render_html(
            f"""
            <div class="qr-legend">
              <span><span class="qr-dot" style="background:{palette["route_main"]};"></span><strong>Rota calma</strong></span>
              <span><span class="qr-dot" style="background:{palette["route_alt"]};"></span>Alternativa</span>
              {calm_legend}
              {hotspot_legend}
              <span><span class="qr-dot" style="background:#DC2626;"></span>Sobrecarga pessoal</span>
              <span><span class="qr-dot" style="background:#0F766E;"></span>Refúgio pessoal</span>
            </div>
            """
        )

    # Previsão Sensorial em grade de 2 colunas abaixo do mapa
    if not focus_mode and chosen.timeline:
        _render_html('<div style="height:0.7rem;"></div>')
        st.markdown("#### Seu trajeto • Previsão Sensorial")
        st.caption("Veja antes de sair como será cada trecho do caminho selecionado.")
        border_map = {
            "calmo": palette["good"],
            "moderado": palette["accent"],
            "atencao": palette["warn"],
        }
        sc1, sc2 = st.columns(2, gap="medium")
        for s_idx, cue in enumerate(chosen.timeline):
            is_alert = cue.level == "atencao"
            step_icon = "⚠️" if is_alert else "✓"
            step_cls = "qr-step-alert" if is_alert else "qr-step-card"
            extra_style = "" if is_alert else f' style="border-left-color:{border_map[cue.level]};"'
            with (sc1 if s_idx % 2 == 0 else sc2):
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
