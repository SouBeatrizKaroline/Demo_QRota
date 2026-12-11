"""Telas Pausa (Respire com o Nino), Meu Céu e Como Funciona do QRota."""

from __future__ import annotations

from typing import Any, Dict

from src.app_helpers import *


def render_pausa_view(ctx: Dict[str, Any]) -> None:
    _persist_active_sky = ctx["_persist_active_sky"]
    chosen = ctx["chosen"]
    festival_info = ctx["festival_info"]
    focus_mode = ctx["focus_mode"]
    palette = ctx["palette"]
    profile_name = ctx["profile_name"]
    season_info = ctx["season_info"]
    state = ctx["state"]
    traffic = ctx["traffic"]
    weather = ctx["weather"]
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
    _nearest_refuge_obj = state["refuges"][0] if state["refuges"] else None
    _nearest_refuge = _nearest_refuge_obj["name"] if _nearest_refuge_obj else "zona calma mais próxima"

    # Topo sereno centralizado (inspirado no Espaço de Baixíssimo Estímulo)
    _, top_l, top_r, _ = st.columns([0.9, 1.1, 1.3, 0.9], gap="small")
    with top_l:
        back_lbl = "← Voltar para a caminhada" if st.session_state.get("return_to_walking") else "← Voltar ao mapa"
        if st.button(back_lbl, use_container_width=True, key="pause_back_route"):
            st.session_state["active_view"] = "planejar"
            st.session_state["walking_mode"] = bool(st.session_state.get("return_to_walking", False))
            st.session_state["return_to_walking"] = False
            st.rerun()
    with top_r:
        _render_html(
            '<div style="display:flex; justify-content:flex-end; align-items:center; height:100%; padding-top:0.2rem;">'
            '<span class="qr-pause-pill">✨ Espaço de Baixíssimo Estímulo</span>'
            '</div>'
        )

    # Estúdio centralizado de respiração
    _, center_col, _ = st.columns([0.55, 2.2, 0.55], gap="medium")
    with center_col:
        components.html(
            _interactive_pause_studio_html(_pause_cloud, palette, calm_still=focus_mode),
            height=485,
        )

        # CTA principal suave: levar diretamente para a zona calma mais próxima
        if st.button(
            f"✨ Levar para a zona calma mais próxima ({_nearest_refuge})",
            type="primary",
            use_container_width=True,
            key="pause_go_nearest_calm",
        ):
            if _nearest_refuge_obj:
                st.session_state["pending_dest"] = f"{_nearest_refuge_obj['lat']:.5f}, {_nearest_refuge_obj['lon']:.5f}"
                st.session_state["last_preset"] = "Personalizado"
                st.session_state["active_view"] = "planejar"
                st.session_state["walking_mode"] = False
                st.toast(f"Traçando caminho calmo até {_nearest_refuge} 🌿")
                st.rerun()
            else:
                st.session_state["active_view"] = "locais"
                st.session_state["walking_mode"] = False
                st.rerun()

        p_a1, p_a2 = st.columns(2, gap="small")
        with p_a1:
            if st.button("💧 Registrar pausa calma (+15 gotinhas)", use_container_width=True, key="pause_log_btn"):
                st.session_state["pauses_logged"] += 1
                _persist_active_sky()
                st.toast("Pausa calma registrada com o Nino! +15 Gotinhas de Calma 🌿")
                st.rerun()
        with p_a2:
            if st.button("🌿 Ver todas as zonas calmas", use_container_width=True, key="pause_go_refuge"):
                st.session_state["active_view"] = "locais"
                st.session_state["walking_mode"] = False
                st.session_state["return_to_walking"] = False
                st.rerun()

        with st.expander("🗣️ Cartão rápido sem precisar falar (CAA)", expanded=False):
            _render_html(
                f"""
                <div class="qr-caa-card" style="margin-top:0.2rem;">
                  <div style="font-weight:700; font-size:0.98rem; color:{palette['text']};">{html.escape(CAA_QUICK_CARDS[0][0])}</div>
                  <div style="font-size:0.86rem; color:{palette['muted']}; margin-top:0.2rem;">{html.escape(CAA_QUICK_CARDS[0][1])}</div>
                </div>
                """
            )
            if st.button("Ampliar cartão CAA na tela", use_container_width=True, key="pause_open_caa"):
                st.session_state["active_caa_idx"] = 0
                st.session_state["active_view"] = "locais"
                st.session_state["walking_mode"] = False
                st.rerun()


def render_ritmo_view(ctx: Dict[str, Any]) -> None:
    _persist_active_sky = ctx["_persist_active_sky"]
    checklist_done = ctx["checklist_done"]
    checklist_items = ctx["checklist_items"]
    chosen = ctx["chosen"]
    emotion_key = ctx["emotion_key"]
    festival_info = ctx["festival_info"]
    focus_mode = ctx["focus_mode"]
    journey = ctx["journey"]
    palette = ctx["palette"]
    profile_name = ctx["profile_name"]
    season_info = ctx["season_info"]
    state = ctx["state"]
    traffic = ctx["traffic"]
    weather = ctx["weather"]
    _sky_cloud = build_cloud_mascot_state(
        profile_name=profile_name,
        emotion_key=emotion_key,
        weather=weather,
        traffic=traffic,
        chosen=chosen,
        season=season_info,
        festival=festival_info,
        refuges_count=len(state["refuges"]),
    )

    # Topo: Céu interativo vivo (esquerda) + Cofre estilo Dontpad para salvar/apagar (direita)
    sky_col, pad_col = st.columns([1.45, 1.0], gap="large")
    with sky_col:
        st.markdown("### ☁️ Meu Céu com o Nino")
        components.html(
            _interactive_sky_canvas_html(_sky_cloud, journey.drops, journey.level_name, palette, calm_still=focus_mode),
            height=325,
        )
        sk_b1, sk_b2 = st.columns(2, gap="small")
        with sk_b1:
            if st.button("💧 Coletar +10 Gotinhas do Céu", type="primary", use_container_width=True, key="btn_collect_sky"):
                st.session_state["sky_bonus_drops"] = int(st.session_state.get("sky_bonus_drops", 0)) + 10
                _persist_active_sky()
                st.toast("Você ganhou +10 Gotinhas de Calma no seu Céu! ✨")
                st.rerun()
        with sk_b2:
            if st.button("🫁 Respirar com o Nino", use_container_width=True, key="ritmo_open_pause"):
                st.session_state["return_to_walking"] = False
                st.session_state["active_view"] = "pausa"
                st.rerun()

    with pad_col:
        st.markdown("### 📝 Salvar meu Céu (estilo Dontpad)")
        st.caption("Sem cadastro e sem senha: escolha um nome só seu para salvar e reabrir depois — ou apagar tudo quando quiser.")
        cur_slug = st.session_state.get("sky_slug", "")
        slug_input = st.text_input(
            "Nome do seu Céu (ex.: ceu-da-bia)",
            value=cur_slug,
            placeholder="Digite um apelido curto...",
            key="sky_slug_input",
        )
        note_val = st.text_area(
            "Caderninho calmo do meu Céu (anotações livres):",
            value=st.session_state.get("calm_note", ""),
            height=90,
            placeholder="Ex.: Rua da Aurora é bem arborizada de manhã; fone ajuda no centro...",
            key="calm_note_input",
        )
        st.session_state["calm_note"] = note_val

        sp1, sp2 = st.columns(2, gap="small")
        with sp1:
            if st.button("💾 Abrir / Salvar Céu", type="primary", use_container_width=True, key="btn_save_sky"):
                clean = sanitize_sky_slug(slug_input)
                if not clean:
                    st.warning("Digite um nome curto (letras ou números) para o seu Céu.")
                else:
                    existing = load_sky(clean)
                    if existing and clean != cur_slug:
                        st.session_state["_pending_sky_load"] = (existing, clean)
                        st.query_params["ceu"] = clean
                        st.toast(f"Céu '{clean}' carregado com sucesso! ☁️")
                    else:
                        st.session_state["sky_slug"] = clean
                        _persist_active_sky()
                        st.query_params["ceu"] = clean
                        st.toast(f"Céu '{clean}' salvo! Guarde o link ?ceu={clean} ☁️")
                    st.rerun()
        with sp2:
            if st.button("🗑️ Apagar meu Céu", use_container_width=True, key="btn_delete_sky"):
                target_del = sanitize_sky_slug(slug_input or cur_slug)
                if target_del:
                    delete_sky(target_del)
                st.session_state["sky_slug"] = ""
                st.session_state["walks_logged"] = 0
                st.session_state["pauses_logged"] = 0
                st.session_state["sky_bonus_drops"] = 0
                st.session_state["calm_note"] = ""
                st.session_state["marked_places"] = []
                try:
                    if "ceu" in st.query_params:
                        del st.query_params["ceu"]
                except Exception:
                    pass
                st.toast("Seu Céu foi apagado completamente 🌿")
                st.rerun()

        if cur_slug:
            st.caption(f"Ativo agora: **`?ceu={cur_slug}`** — basta salvar esse endereço nos favoritos para voltar ao seu Céu.")

    # Como você está agora (largura total em 4 colunas)
    _render_html('<div style="height:0.65rem;"></div>')
    st.markdown("### 🌿 Como você está agora?")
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
                _persist_active_sky()
                st.toast("Nino e a rota se adaptaram ao seu momento ☁️")
                st.rerun()

    # Jornada + Decorações do Céu + Lista leve (largura equilibrada)
    _render_html('<div style="height:0.65rem;"></div>')
    col_j1, col_j2 = st.columns([1.35, 1.0], gap="large")
    with col_j1:
        _render_html(
            f"""
            <div class="qr-journey-hero">
              <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:0.5rem;">
                <div>
                  <div class="qr-ctx-kicker">Evolução do seu Céu</div>
                  <div style="font-size:1.38rem; font-weight:800; color:{palette['text']};">☁️ {html.escape(journey.level_name)}</div>
                </div>
                <div class="qr-live-pill">💧 {journey.drops} Gotinhas de Calma</div>
              </div>
              <div style="margin:0.85rem 0 0.35rem 0; font-size:0.85rem; color:{palette['muted']}; display:flex; justify-content:space-between;">
                <span>Próximo marco: <strong>{html.escape(journey.next_level_name)}</strong></span>
                <span>{journey.progress_pct}%</span>
              </div>
              <div class="qr-meter-track"><div class="qr-meter-fill" style="width:{max(8, journey.progress_pct)}%; background:{palette['accent']};"></div></div>
              <div style="margin-top:0.75rem; font-size:0.9rem; color:{palette['text']};">{html.escape(journey.gentle_note)}</div>
            </div>
            """
        )
        st.markdown("#### Elementos desbloqueados no seu Céu & Selos")
        deco_cards = []
        for _dk, _dtitle, _dneed, _ddesc in SKY_DECORATIONS:
            _unlk = journey.drops >= _dneed
            cls = "qr-badge-card unlocked" if _unlk else "qr-badge-card locked"
            st_txt = "No seu Céu ✨" if _unlk else f"{_dneed} gotinhas"
            deco_cards.append(
                f'<div class="{cls}">'
                f'<div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:0.2rem;">'
                f'<strong style="font-size:0.94rem; color:{palette["text"]};">{html.escape(_dtitle)}</strong>'
                f'<span class="qr-tag qr-tag-alt">{st_txt}</span></div>'
                f'<div style="font-size:0.82rem; color:{palette["muted"]};">{html.escape(_ddesc)}</div>'
                f"</div>"
            )
        _render_html(f'<div class="qr-badge-grid">{"".join(deco_cards)}</div>')

    with col_j2:
        st.markdown("#### Lista leve antes de sair")
        st.caption("Marque o que já deixou separado — cada item soma +5 Gotinhas de Calma.")
        for chk_key, chk_label in checklist_items:
            st.checkbox(chk_label, key=chk_key)

        _render_html(
            f"""
            <div class="qr-why-box" style="margin-top:0.9rem;">
              <strong>Seu resumo de cuidado:</strong><br/>
              • Caminhadas registradas: <strong>{st.session_state['walks_logged']}</strong><br/>
              • Pausas para respirar: <strong>{st.session_state['pauses_logged']}</strong><br/>
              • Preparo antes de sair: <strong>{checklist_done} de {len(checklist_items)}</strong>
            </div>
            """
        )




def render_como_view(ctx: Dict[str, Any]) -> None:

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
    _render_html('<div style="height:0.8rem;"></div>')
    st.caption(
        "Todo o cálculo acontece automaticamente em segundos nos bastidores, mantendo a tela leve e fácil de usar."
    )
    c_q1, c_q2, c_q3, c_q4 = st.columns(4, gap="small")
    with c_q1:
        if st.button("🗺️ Planejar rota", type="primary", use_container_width=True, key="como_go_plan"):
            st.session_state["active_view"] = "planejar"
            st.rerun()
    with c_q2:
        if st.button("🌿 Locais calmos", use_container_width=True, key="como_go_locais"):
            st.session_state["active_view"] = "locais"
            st.rerun()
    with c_q3:
        if st.button("🫁 Modo Pausa", use_container_width=True, key="como_go_pausa"):
            st.session_state["active_view"] = "pausa"
            st.rerun()
    with c_q4:
        if st.button("☁️ Meu Céu", use_container_width=True, key="como_go_ceu"):
            st.session_state["active_view"] = "ritmo"
            st.rerun()
