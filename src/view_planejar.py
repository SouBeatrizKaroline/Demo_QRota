"""Tela Planejar Rota e Modo Caminhada do QRota."""

from __future__ import annotations

from typing import Any, Dict

from src.app_helpers import *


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
            if st.button("🫁 Pausar com o Nino", use_container_width=True, key="walk_open_pause"):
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
                    🌡️ Como está {_step_place_name} agora?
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

    else:
        # --- TELA PRINCIPAL: MAPA PROTAGONISTA + BARRA HORIZONTAL + TELA CHEIA ---
        if not focus_mode and festival_info.key != "nenhuma" and festival_info.sensory_tip:
            _render_html(
                f'<div class="qr-corr-banner"><strong>{html.escape(festival_info.name)}:</strong> {html.escape(festival_info.sensory_tip)}</div>'
            )

        # Barra horizontal compacta de trajeto (aproveita 100% da largura)
        with st.container(border=True):
            st.markdown('<span class="qr-plan-card-anchor"></span>', unsafe_allow_html=True)
            rb1, rb2, rb3, rb4, rb5 = st.columns([1.75, 1.75, 1.35, 0.52, 1.05], gap="small")
            with rb1:
                orig_val = st.text_input(
                    "De onde você sai:",
                    placeholder="Ex.: Rua, bairro, ponto de referência ou CEP (50030-230)",
                    key="custom_orig",
                )
            with rb2:
                dest_val = st.text_input(
                    "Para onde você vai:",
                    placeholder="Ex.: Parque, trabalho, escola ou endereço",
                    key="custom_dest",
                )
            with rb3:
                st.markdown('<div style="height:1.62rem;"></div>', unsafe_allow_html=True)
                components.html(_gps_locator_component_html(palette), height=48)
            with rb4:
                st.markdown('<div style="height:1.62rem;"></div>', unsafe_allow_html=True)
                if st.button("⇄", use_container_width=True, key="btn_swap_main", help="Trocar partida e destino"):
                    st.session_state["pending_orig"] = dest_val
                    st.session_state["pending_dest"] = orig_val
                    st.session_state["last_preset"] = "Personalizado"
                    st.session_state["gps_origin_coords"] = None
                    st.rerun()
            with rb5:
                st.markdown('<div style="height:1.62rem;"></div>', unsafe_allow_html=True)
                if st.button("🚶 Encontrar", type="primary", use_container_width=True, key="btn_find_route"):
                    if orig_val != st.session_state.get("gps_origin_label"):
                        st.session_state["gps_origin_coords"] = None
                    _compute_and_store_route(orig_val, dest_val)
                    st.toast("Caminho atualizado no mapa! 🗺️")
                    st.rerun()

            # Linha 2 compacta: resumo ativo + popover unificado (transporte, filtros e trajetos)
            t_mode_cur = st.session_state.get("transport_mode", "caminhada")
            active_flts = list(st.session_state.get("active_filters", ["Equilibrado"]))
            t_cur_lbl = TRANSPORT_MODES[t_mode_cur][0]
            flt_chips = "".join(
                f'<span class="qr-summary-chip">{html.escape(f)}</span>' for f in active_flts
            )
            bar_sum, bar_sugg_t, bar_pop = st.columns([2.4, 1.15, 1.45], gap="small")
            with bar_sum:
                _render_html(
                    f'<div class="qr-active-summary">'
                    f'<span class="qr-summary-chip">{html.escape(t_cur_lbl)}</span>'
                    f'{flt_chips}'
                    f'</div>'
                )
            with bar_sugg_t:
                if not focus_mode:
                    _cur_show_sugg = bool(st.session_state.get("show_city_suggestions", True))
                    if st.button(
                        "🗺️ Sugestões: ON" if _cur_show_sugg else "🗺️ Sugestões: OFF",
                        use_container_width=True,
                        key="btn_toggle_city_sugg",
                        help="Mostrar ou ocultar locais calmos e pontos de atenção pré-mapeados da cidade",
                    ):
                        st.session_state["show_city_suggestions"] = not _cur_show_sugg
                        st.rerun()
            with bar_pop:
                with st.popover("⚙️ Transporte, filtros e trajetos", use_container_width=True):
                    st.markdown("**Como você vai se deslocar?**")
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

                    st.markdown("**Filtros sensoriais (pode combinar vários)**")
                    quick_profiles = [
                        ("Mais silêncio", "Silêncio"),
                        ("Menos multidão", "Menos gente"),
                        ("Mais sombra", "Mais sombra"),
                        ("Mais rápido", "Mais rápido"),
                        ("Equilibrado", "Equilibrado"),
                    ]
                    for row_start in (0, 3):
                        fcols = st.columns(3, gap="small")
                        for offset in range(3):
                            idx_p = row_start + offset
                            if idx_p < len(quick_profiles):
                                p_key, p_lbl = quick_profiles[idx_p]
                                is_sel = p_key in active_flts
                                with fcols[offset]:
                                    if st.button(
                                        f"{p_lbl} ✓" if is_sel else p_lbl,
                                        type="primary" if is_sel else "secondary",
                                        use_container_width=True,
                                        key=f"chip_prof_{idx_p}",
                                    ):
                                        if p_key == "Equilibrado":
                                            new_flts = ["Equilibrado"]
                                        else:
                                            base = [x for x in active_flts if x != "Equilibrado"]
                                            if p_key in base:
                                                base.remove(p_key)
                                            else:
                                                base.append(p_key)
                                            new_flts = base if base else ["Equilibrado"]
                                        st.session_state["active_filters"] = new_flts
                                        st.session_state["pending_profile_name"] = new_flts[0]
                                        st.session_state["_last_sidebar_profile"] = new_flts[0]
                                        _persist_active_sky()
                                        st.toast("Filtros ativos: " + " + ".join(new_flts) + " 🌿")
                                        st.rerun()

                    st.markdown("**Trajetos prontos para testar**")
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

        # Área principal: Mapa em destaque (68% ou 100% em tela cheia)
        map_expanded = bool(st.session_state.get("map_expanded", False))
        bar_ctx, bar_fs = st.columns([3.8, 1.0], gap="small")
        with bar_ctx:
            _render_html(
                f"""
                <div class="qr-ctx-pill-row" style="justify-content:flex-start; margin-bottom:0.3rem;">
                  {_weather_pill}
                  {_light_pill}
                  {_traffic_pill}
                  {f'<span class="qr-ctx-pill">📅 Feriado: {html.escape(holiday_ctx.name)}</span>' if (holiday_ctx and holiday_ctx.is_holiday) else ''}
                  {_marked_chip}
                </div>
                """
            )
        with bar_fs:
            fs_lbl = "✕ Sair da tela cheia" if map_expanded else "⛶ Mapa em tela cheia"
            if st.button(fs_lbl, use_container_width=True, key="btn_toggle_map_fs"):
                st.session_state["map_expanded"] = not map_expanded
                st.rerun()

        if map_expanded:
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
                speed_m_per_min=_cur_tcfg[2],
                marked_places=_marked_list,
            )
            components.html(map_html, height=670)
            mc1, mc2, mc3 = st.columns([1.4, 1.0, 1.0], gap="small")
            with mc1:
                if st.button("🧭 Iniciar caminho agora", type="primary", use_container_width=True, key="fs_start_walk"):
                    st.session_state["walking_mode"] = True
                    st.session_state["walk_step_idx"] = 0
                    st.session_state["map_expanded"] = False
                    st.rerun()
            with mc2:
                if st.button("🫁 Modo Pausa", use_container_width=True, key="fs_open_pause"):
                    st.session_state["active_view"] = "pausa"
                    st.rerun()
            with mc3:
                if st.button("📋 Mostrar painel lateral", use_container_width=True, key="fs_close_map"):
                    st.session_state["map_expanded"] = False
                    st.rerun()
        else:
            col_map, col_panel = st.columns([2.1, 1.0], gap="large")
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
                    speed_m_per_min=_cur_tcfg[2],
                    marked_places=_marked_list,
                    city_suggestions=_active_city_suggestions,
                    live_checkins=_live_checkins,
                )
                components.html(map_html, height=565)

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
                      <span><span class="qr-dot" style="background:#DC2626;"></span>Meus locais de sobrecarga</span>
                      <span><span class="qr-dot" style="background:#0F766E;"></span>Meus locais que ajudam</span>
                      <span><span class="qr-dot" style="background:transparent; border:1.5px dashed {palette["accent"]};"></span>Sugestões da cidade</span>
                      {hotspot_legend}
                    </div>
                    """
                )

            with col_panel:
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
                        <div style="background:{_ai_bg}; border:1px solid {_ai_bd}; border-radius:14px; padding:0.62rem 0.8rem; margin:0.45rem 0 0.65rem 0;">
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

                with st.expander("📊 Detalhes sensoriais e ritmo do trajeto", expanded=False):
                    _render_html(
                        f"""
                        {_meter_html("Som na rua", chosen.noise_label, noise_ratio, palette)}
                        {_meter_html("Movimento de pessoas", chosen.traffic_label, chosen_seg.crowd_index, palette)}
                        {_meter_html("Claridade e sol", chosen.glare_label, chosen_seg.glare_index, palette)}
                        {_timeline_strip_html(chosen.timeline, palette)}
                        """
                    )

                _active_osrm = state["osrm_routes"][min(active_idx, len(state["osrm_routes"]) - 1)]
                _gmaps_url = _build_google_maps_url(
                    state["origin"],
                    state["destination"],
                    _active_osrm,
                    _cur_tmode,
                )
                st.link_button(
                    "📱 Abrir navegação no celular (Google Maps)",
                    _gmaps_url,
                    use_container_width=True,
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
                                    <strong style="font-size:0.93rem;">{html.escape(_r_title)}</strong>
                                    <span>◉</span>
                                  </div>
                                  <div style="font-size:0.86rem; opacity:0.94; margin-top:0.15rem;">{html.escape(_rev.duration_text)} • {html.escape(_rev.distance_text)}</div>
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

                cta_walk, cta_pause = st.columns([1.3, 1.0], gap="small")
                with cta_walk:
                    if st.button("🧭 Iniciar caminho", type="primary", use_container_width=True, key="btn_start_walk"):
                        st.session_state["walking_mode"] = True
                        st.session_state["walk_step_idx"] = 0
                        st.session_state["return_to_walking"] = False
                        st.rerun()
                with cta_pause:
                    if st.button("🫁 Modo Pausa", use_container_width=True, key="btn_open_pause"):
                        st.session_state["return_to_walking"] = False
                        st.session_state["active_view"] = "pausa"
                        st.rerun()

            # Previsão Sensorial em grade de 2 colunas aproveitando toda a largura
            if not focus_mode and chosen.timeline:
                _render_html('<div style="height:0.85rem;"></div>')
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
