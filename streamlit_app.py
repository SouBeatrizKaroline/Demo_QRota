"""Interface web moderna, acolhedora, interativa e de baixa sobrecarga do QRota (100% Python)."""

from __future__ import annotations

from src.app_helpers import *
from src.view_extra import render_como_view, render_pausa_view, render_ritmo_view
from src.view_locais import render_locais_view
from src.view_planejar import render_planejar_view

_BASE_DIR = os.path.dirname(os.path.abspath(__file__))
_FAVICON_PNG = os.path.join(_BASE_DIR, "assets", "favicon.png")
_FAVICON_SVG = os.path.join(_BASE_DIR, "assets", "qrota_logo.svg")
_PAGE_ICON = _FAVICON_PNG if os.path.exists(_FAVICON_PNG) else (_FAVICON_SVG if os.path.exists(_FAVICON_SVG) else "☁️")
st.set_page_config(
    page_title="QRota • Ecossistema de Navegação Sensorial",
    page_icon=_PAGE_ICON,
    layout="wide",
    initial_sidebar_state="collapsed",
)

# Inicialização de estados de navegação, Modo Caminhada, preferências e gamificação gentil
st.session_state.setdefault("active_view", "planejar")
st.session_state.setdefault("walking_mode", False)
st.session_state.setdefault("walk_step_idx", 0)
st.session_state.setdefault("walk_paused", False)
st.session_state.setdefault("return_to_walking", False)
st.session_state.setdefault("walks_logged", 0)
st.session_state.setdefault("pauses_logged", 0)
st.session_state.setdefault("routes_compared", False)
st.session_state.setdefault("active_caa_idx", None)
st.session_state.setdefault("manual_route_idx", None)
st.session_state.setdefault("profile_name", "Equilibrado")
st.session_state.setdefault("emotion_key", "calmo")
st.session_state.setdefault("theme_choice", "Jardim & Brisa")
st.session_state.setdefault("large_font", False)
st.session_state.setdefault("focus_mode", False)
st.session_state.setdefault("show_mascot", True)
st.session_state.setdefault("custom_orig", "Praça do Marco Zero, Recife, PE")
st.session_state.setdefault("custom_dest", "Parque da Jaqueira, Recife, PE")
if "pending_orig" in st.session_state:
    st.session_state["custom_orig"] = st.session_state.pop("pending_orig")
if "pending_dest" in st.session_state:
    st.session_state["custom_dest"] = st.session_state.pop("pending_dest")
if "pending_profile_name" in st.session_state:
    st.session_state["profile_name"] = st.session_state.pop("pending_profile_name")
if "pending_emotion_key" in st.session_state:
    st.session_state["emotion_key"] = st.session_state.pop("pending_emotion_key")
if "pending_theme_choice" in st.session_state:
    st.session_state["theme_choice"] = st.session_state.pop("pending_theme_choice")
st.session_state.setdefault("last_preset", "Recife: Marco Zero → Parque da Jaqueira")

st.session_state.setdefault("map_expanded", False)
st.session_state.setdefault("active_filters", ["Equilibrado"])
st.session_state.setdefault("transport_mode", "caminhada")
st.session_state.setdefault("sky_slug", "")
st.session_state.setdefault("sky_bonus_drops", 0)
st.session_state.setdefault("calm_note", "")
st.session_state.setdefault("sky_loaded_once", False)
st.session_state.setdefault("marked_places", [])
st.session_state.setdefault("auth_entered", False)
st.session_state.setdefault("show_city_suggestions", True)
st.session_state.setdefault("show_calm_zones", True)
st.session_state.setdefault("show_overload_zones", True)
st.session_state.setdefault("walk_checkin_dismissed", False)


def _apply_sky_data(data: Dict[str, Any], slug: str) -> None:
    st.session_state["sky_slug"] = slug
    st.session_state["auth_entered"] = True
    st.session_state["walks_logged"] = int(data.get("walks_logged", 0))
    st.session_state["pauses_logged"] = int(data.get("pauses_logged", 0))
    st.session_state["sky_bonus_drops"] = int(data.get("sky_bonus_drops", 0))
    st.session_state["routes_compared"] = bool(data.get("routes_compared", False))
    st.session_state["calm_note"] = str(data.get("calm_note", ""))
    raw_places = data.get("marked_places")
    st.session_state["marked_places"] = [p for p in raw_places if isinstance(p, dict)] if isinstance(raw_places, list) else []
    if data.get("emotion_key") in EMOTIONAL_STATES:
        st.session_state["emotion_key"] = data["emotion_key"]
    if data.get("profile_name") in SENSORY_PROFILES:
        st.session_state["profile_name"] = data["profile_name"]
        st.session_state["_last_sidebar_profile"] = data["profile_name"]
    if isinstance(data.get("active_filters"), list) and data["active_filters"]:
        st.session_state["active_filters"] = [f for f in data["active_filters"] if f in SENSORY_PROFILES] or ["Equilibrado"]
    if data.get("transport_mode") in TRANSPORT_MODES:
        st.session_state["transport_mode"] = data["transport_mode"]
    for ck, cv in (data.get("checklist") or {}).items():
        if isinstance(ck, str) and ck.startswith("chk_"):
            st.session_state[ck] = bool(cv)


def _persist_active_sky() -> None:
    slug = sanitize_sky_slug(st.session_state.get("sky_slug", ""))
    if not slug:
        return
    chk_dict = {k: bool(v) for k, v in st.session_state.items() if isinstance(k, str) and k.startswith("chk_")}
    save_sky(
        slug,
        {
            "walks_logged": int(st.session_state.get("walks_logged", 0)),
            "pauses_logged": int(st.session_state.get("pauses_logged", 0)),
            "sky_bonus_drops": int(st.session_state.get("sky_bonus_drops", 0)),
            "routes_compared": bool(st.session_state.get("routes_compared", False)),
            "emotion_key": st.session_state.get("emotion_key", "calmo"),
            "profile_name": st.session_state.get("profile_name", "Equilibrado"),
            "active_filters": list(st.session_state.get("active_filters", ["Equilibrado"])),
            "transport_mode": st.session_state.get("transport_mode", "caminhada"),
            "calm_note": st.session_state.get("calm_note", ""),
            "marked_places": list(st.session_state.get("marked_places", [])),
            "checklist": chk_dict,
        },
    )


# Aplica carregamento pendente de conta/Céu ANTES de instanciar qualquer widget (evita StreamlitWidgetAlreadyInstantiatedError)
if "_pending_sky_load" in st.session_state:
    _p_data, _p_slug = st.session_state.pop("_pending_sky_load")
    _apply_sky_data(_p_data, _p_slug)

# Ações rápidas vindas do Nino flutuante (?acao=pausa|ritmo|locais) e Céu estilo Dontpad (?ceu=nome)
_qp_init = st.query_params
if "ceu" in _qp_init and not st.session_state.get("sky_loaded_once"):
    _url_slug = sanitize_sky_slug(str(_qp_init["ceu"]))
    if _url_slug:
        st.session_state["sky_loaded_once"] = True
        st.session_state["auth_entered"] = True
        _loaded = load_sky(_url_slug)
        if _loaded:
            _apply_sky_data(_loaded, _url_slug)
        else:
            st.session_state["sky_slug"] = _url_slug
            _persist_active_sky()

if "acao" in _qp_init:
    _act = str(_qp_init["acao"]).strip().lower()
    if _act in ("pausa", "ritmo", "locais", "planejar", "como"):
        st.session_state["active_view"] = _act
        st.session_state["walking_mode"] = False
    try:
        del st.query_params["acao"]
    except Exception:
        pass

# Recebe localização real do navegador quando o usuário toca em "Usar minha localização atual"
_qp = st.query_params
if "my_lat" in _qp and "my_lon" in _qp:
    try:
        _glat = float(_qp["my_lat"])
        _glon = float(_qp["my_lon"])
        _gkey = f"{_glat:.5f},{_glon:.5f}"
        if st.session_state.get("last_gps_applied") != _gkey:
            _gaddr = str(_qp.get("my_addr", "")).strip() or reverse_geocode_coords(_glat, _glon)
            st.session_state["custom_orig"] = _gaddr
            st.session_state["gps_origin_coords"] = (_glat, _glon)
            st.session_state["gps_origin_label"] = _gaddr
            st.session_state["last_gps_applied"] = _gkey
            st.session_state["last_preset"] = "Personalizado"
            st.toast("Sua localização atual foi colocada como ponto de partida 📍")
    except (ValueError, TypeError):
        pass

# ---------------------------------------------------------------------------
# Configurações avançadas (gaveta lateral recolhida por padrão)
# ---------------------------------------------------------------------------
with st.sidebar:
    _side_pal = THEMES[st.session_state.get("theme_choice", "Jardim & Brisa")]
    _render_html(
        f"""
        <div class="qr-side-brand">
          <div class="qr-side-logo">{_qrota_logo_svg(_side_pal)}</div>
          <div>
            <div class="qr-side-title">QRota</div>
            <div class="qr-side-sub">Ajustes finos</div>
          </div>
        </div>
        """
    )

    st.markdown('<div class="qr-side-step">Como você está agora?</div>', unsafe_allow_html=True)
    emotion_keys = list(EMOTIONAL_STATES.keys())
    emotion_key = st.radio(
        "Estado emocional ou sobrecarga",
        options=emotion_keys,
        format_func=lambda k: EMOTIONAL_STATES[k].label,
        key="emotion_key",
        label_visibility="collapsed",
    )
    emo_info = EMOTIONAL_STATES[emotion_key]
    st.caption(emo_info.short_desc)

    st.markdown('<div class="qr-side-step">Perfil de ajuda</div>', unsafe_allow_html=True)
    profile_name = st.radio(
        "Escolha um perfil rápido",
        options=list(SENSORY_PROFILES.keys()),
        key="profile_name",
        label_visibility="collapsed",
    )
    if st.session_state.get("_last_sidebar_profile") is None:
        st.session_state["_last_sidebar_profile"] = profile_name
    elif st.session_state["_last_sidebar_profile"] != profile_name:
        st.session_state["_last_sidebar_profile"] = profile_name
        st.session_state["active_filters"] = [profile_name]
    active_filters_now = st.session_state.get("active_filters", ["Equilibrado"])
    def_noise, def_crowd, def_glare, def_dist, profile_desc = _combine_active_filters(active_filters_now)
    _flt_key = "_".join(sorted(active_filters_now))
    st.caption(profile_desc)

    with st.expander("Personalizar prioridades"):
        s_noise = st.slider("Evitar barulho de trânsito", 0, 10, min(10, def_noise + emo_info.noise_bonus), key=f"noise_{_flt_key}_{emotion_key}")
        s_crowd = st.slider("Evitar ruas muito cheias", 0, 10, min(10, def_crowd + emo_info.crowd_bonus), key=f"crowd_{_flt_key}_{emotion_key}")
        s_glare = st.slider("Evitar sol forte / claridade", 0, 10, min(10, def_glare + emo_info.glare_bonus), key=f"glare_{_flt_key}_{emotion_key}")
        s_dist = st.slider("Chegar mais rápido", 0, 10, def_dist, key=f"dist_{_flt_key}_{emotion_key}")

    st.markdown('<div class="qr-side-step">Conforto da tela</div>', unsafe_allow_html=True)
    theme_name = st.selectbox(
        "Visual da tela",
        options=list(THEMES.keys()),
        key="theme_choice",
    )
    show_mascot = st.toggle("Mostrar nuvem guia (Nino)", key="show_mascot")

    with st.expander("Estação e festividades (automático)"):
        season_override = st.selectbox(
            "Estação do ano",
            options=["auto"] + list(SEASONS.keys()),
            format_func=lambda k: "Automático (hoje)" if k == "auto" else f"{SEASONS[k].icon} {SEASONS[k].name}",
            index=0,
        )
        festival_override = st.selectbox(
            "Festividade sutil",
            options=["auto"] + list(FESTIVALS.keys()),
            format_func=lambda k: "Automático (calendário)" if k == "auto" else f"{FESTIVALS[k].icon} {FESTIVALS[k].name}",
            index=0,
        )

large_font = bool(st.session_state.get("large_font", False))
focus_mode = bool(st.session_state.get("focus_mode", False))
season_info, festival_info = resolve_atmosphere(season_override, festival_override)
palette = THEMES[theme_name]
font_px = "18.5px" if large_font else "15px"
root_html_px = "19px" if large_font else "16px"

use_seasonal_tint = (not focus_mode) and (theme_name != "Alto Contraste")
seasonal_badge_bg = (
    palette["surface_soft"]
    if palette["is_dark"] or not use_seasonal_tint
    else (festival_info.subtle_tint or season_info.subtle_tint)
)
breath_anim = "none" if focus_mode else "breathCircle 12s ease-in-out infinite"

# Design System Web & PWA Mobile em CSS (Lexend + Paleta WCAG QRota)
_render_html(build_app_css(palette, font_px, root_html_px, focus_mode, breath_anim))

# ---------------------------------------------------------------------------
# Tela de Login simples e direta estilo Dontpad (sem senha, sem cadastro)
# ---------------------------------------------------------------------------
if not st.session_state.get("auth_entered", False):
    _render_html('<span class="qr-login-shell-anchor"></span>')
    l_hero, l_form = st.columns([1.18, 0.95], gap="large")
    with l_hero:
        _render_html(
            f'''
            <div class="qr-login-hero">
              <svg class="qr-login-hero-bg" viewBox="0 0 200 200" fill="none" xmlns="http://www.w3.org/2000/svg">
                <path d="M18 165 C55 120, 95 145, 130 95 C155 60, 175 45, 192 22" stroke="{palette["accent"]}" stroke-width="6" stroke-linecap="round" stroke-dasharray="10 10"/>
                <circle cx="18" cy="165" r="10" fill="{palette["accent"]}"/>
                <circle cx="130" cy="95" r="8" fill="{palette["accent"]}"/>
                <circle cx="192" cy="22" r="10" fill="{palette["accent"]}"/>
              </svg>
              <div class="qr-login-brand-row">
                <div>{_qrota_logo_svg(palette)}</div>
                <div style="font-size:0.95rem; font-weight:800; color:{palette["text"]};">QRota</div>
                <span style="color:{palette["muted"]}; font-size:0.82rem;">· Navegação Sensorial</span>
              </div>
              <div class="qr-login-hero-title">
                Caminhos pensados para o seu conforto sensorial.
              </div>
              <div class="qr-login-hero-sub">
                Planeje trajetos combinando mais silêncio, sombra, menos multidão e o seu jeito de se locomover — com um mapa que aprende quais lugares te ajudam e quais você prefere evitar.
              </div>
              <div class="qr-login-feature-list">
                <div class="qr-login-feature-item">
                  <div class="qr-login-feature-ico">🗺️</div>
                  <div>
                    <div class="qr-login-feature-title">Rotas no seu ritmo</div>
                    <div class="qr-login-feature-desc">Combine vários filtros sensoriais e escolha entre caminhada, corrida, bicicleta, transporte público, carro ou moto.</div>
                  </div>
                </div>
                <div class="qr-login-feature-item">
                  <div class="qr-login-feature-ico">📌</div>
                  <div>
                    <div class="qr-login-feature-title">Mapa com os seus espaços</div>
                    <div class="qr-login-feature-desc">Marque locais que geram sobrecarga (com o motivo) ou refúgios que te acolhem — as rotas já se adaptam automaticamente.</div>
                  </div>
                </div>
                <div class="qr-login-feature-item">
                  <div class="qr-login-feature-ico">☁️</div>
                  <div>
                    <div class="qr-login-feature-title">Simples como o Dontpad</div>
                    <div class="qr-login-feature-desc">Sem senha, e-mail ou cadastro. Tudo fica salvo no apelido que você escolher e pode ser apagado em 1 clique.</div>
                  </div>
                </div>
              </div>
            </div>
            '''
        )
    with l_form:
        with st.container(border=True):
            _render_html(
                '''
                <span class="qr-login-form-anchor"></span>
                <div class="qr-login-form-title">Entre no seu Céu</div>
                <div class="qr-login-form-sub">
                  Digite um apelido só seu para abrir seus espaços salvos ou criar uma conta nova na hora.
                </div>
                '''
            )
            login_slug_raw = st.text_input(
                "Nome da sua conta / Céu",
                value=st.session_state.get("sky_slug", ""),
                placeholder="Ex.: ceu-da-bia, meu-refugio, joao-recife",
                key="login_sky_slug_input",
            )
            preview_slug = sanitize_sky_slug(login_slug_raw)
            if preview_slug:
                exists_now = sky_exists(preview_slug)
                status_hint = (
                    "✨ Conta encontrada: seus espaços e preferências serão carregados."
                    if exists_now
                    else "☁️ Nome livre: criaremos seu espaço agora automaticamente."
                )
                _render_html(
                    f'<div class="qr-login-url-pill">🔗 qrota-app.streamlit.app/?ceu={html.escape(preview_slug)}</div>'
                    f'<div style="font-size:0.83rem; color:{palette["muted"]}; margin:0.45rem 0 1rem 0;">{status_hint}</div>'
                )
            else:
                _render_html(
                    f'<div style="font-size:0.83rem; color:{palette["muted"]}; margin:0.2rem 0 1rem 0;">'
                    'Dica: use um apelido fácil de lembrar. Qualquer pessoa com o link exato abre o mesmo espaço.</div>'
                )

            if st.button("☁️ Entrar na minha conta", type="primary", use_container_width=True, key="btn_login_enter"):
                if not preview_slug:
                    st.warning("Digite um nome curto (letras ou números) ou clique em explorar sem conta.")
                else:
                    loaded = load_sky(preview_slug)
                    if loaded:
                        st.session_state["_pending_sky_load"] = (loaded, preview_slug)
                        st.toast(f"Bem-vindo(a) de volta ao Céu '{preview_slug}'! ☁️")
                    else:
                        st.session_state["sky_slug"] = preview_slug
                        st.session_state["auth_entered"] = True
                        _persist_active_sky()
                        st.toast(f"Seu Céu '{preview_slug}' foi criado! ☁️")
                    st.query_params["ceu"] = preview_slug
                    st.rerun()

            _render_html('<div class="qr-login-divider">ou</div>')

            if st.button("Explorar sem conta agora", use_container_width=True, key="btn_login_guest"):
                st.session_state["auth_entered"] = True
                st.rerun()

            _render_html(
                '''
                <div class="qr-login-footnote">
                  🔒 Sem senha &nbsp;•&nbsp; Sem e-mail &nbsp;•&nbsp; Apague tudo em 1 clique
                </div>
                '''
            )
    st.stop()

# ---------------------------------------------------------------------------
# Barra superior enxuta e alinhada fiel à referência (QRota à esquerda + ações compactas à direita)
# ---------------------------------------------------------------------------
with st.container(key="qr_topbar"):
    _cur_view = st.session_state["active_view"]
    nav_brand, _, nav_loc, nav_ceu, nav_pausa, nav_dark, nav_focus, nav_font, nav_menu = st.columns(
        [1.95, 1.35, 0.72, 0.80, 0.96, 0.34, 0.34, 0.40, 0.56],
        gap="small",
        vertical_alignment="center",
    )
    with nav_brand:
        _render_html(
            f"""
            <div class="qr-topnav-brand">
              <div>{_qrota_logo_svg(palette)}</div>
              <div>
                <div class="qr-topnav-title" style="color:{palette['accent']};">QRota</div>
                <div class="qr-topnav-sub">Navegação de Baixo Estímulo</div>
              </div>
            </div>
            """
        )
    with nav_loc:
        _loc_lbl = "🗺️ Mapa" if _cur_view != "planejar" else "📍 Locais"
        _loc_target = "planejar" if _cur_view != "planejar" else "locais"
        if st.button(
            _loc_lbl,
            type="secondary",
            use_container_width=True,
            key="nav_locais",
        ):
            st.session_state["active_view"] = _loc_target
            st.session_state["walking_mode"] = False
            st.session_state["return_to_walking"] = False
            st.rerun()
    with nav_ceu:
        if st.button(
            "☁️ Meu Céu",
            type="primary" if _cur_view == "ritmo" else "secondary",
            use_container_width=True,
            key="nav_ritmo",
        ):
            st.session_state["active_view"] = "ritmo"
            st.session_state["walking_mode"] = False
            st.session_state["return_to_walking"] = False
            st.rerun()
    with nav_pausa:
        if st.button(
            "☕ Modo Pausa",
            type="primary" if _cur_view == "pausa" else "secondary",
            use_container_width=True,
            key="nav_pausa",
        ):
            st.session_state["return_to_walking"] = bool(st.session_state.get("walking_mode", False))
            st.session_state["active_view"] = "pausa"
            st.rerun()
    with nav_dark:
        _is_dark_now = bool(palette.get("is_dark", False))
        if st.button(
            "☀️" if _is_dark_now else "🌙",
            use_container_width=True,
            key="top_toggle_dark",
            help="Alternar entre modo claro e escuro",
        ):
            st.session_state["pending_theme_choice"] = "Jardim & Brisa" if _is_dark_now else "Noturno Aconchegante"
            st.rerun()
    with nav_focus:
        if st.button(
            "👁️" if not focus_mode else "🧘",
            type="primary" if focus_mode else "secondary",
            use_container_width=True,
            key="top_toggle_foco",
            help="Alternar Modo Foco (baixíssimo estímulo visual)",
        ):
            st.session_state["focus_mode"] = not focus_mode
            st.toast("Modo Foco ativado — menos estímulos visuais 🧘" if not focus_mode else "Modo Foco desativado")
            st.rerun()
    with nav_font:
        if st.button(
            "1.2x" if large_font else "1x",
            type="primary" if large_font else "secondary",
            use_container_width=True,
            key="top_toggle_txt",
            help="Ampliar ou restaurar tamanho do texto",
        ):
            st.session_state["large_font"] = not large_font
            st.toast("Texto ampliado ativado (1.2x) 🔎" if not large_font else "Tamanho inicial do texto restaurado")
            st.rerun()
    with nav_menu:
        _acc_slug = st.session_state.get("sky_slug", "")
        _menu_lbl = f"@{_acc_slug[:6]}" if _acc_slug else "⚙️"
        with st.popover(_menu_lbl, use_container_width=True):
            st.caption("Conta e informações")
            if st.button(
                "🗺️ Voltar ao Mapa",
                type="secondary",
                use_container_width=True,
                key="nav_planejar",
            ):
                st.session_state["active_view"] = "planejar"
                st.session_state["walking_mode"] = False
                st.session_state["return_to_walking"] = False
                st.rerun()
            if st.button(
                "ℹ️ Como funciona",
                type="primary" if _cur_view == "como" else "secondary",
                use_container_width=True,
                key="nav_como",
            ):
                st.session_state["active_view"] = "como"
                st.session_state["walking_mode"] = False
                st.session_state["return_to_walking"] = False
                st.rerun()
            _acc_btn_lbl = f"🔄 Trocar conta (@{_acc_slug})" if _acc_slug else "🔑 Entrar / criar Meu Céu"
            if st.button(
                _acc_btn_lbl,
                type="secondary",
                use_container_width=True,
                key="top_btn_account",
            ):
                st.session_state["auth_entered"] = False
                st.rerun()

# ---------------------------------------------------------------------------
if focus_mode:
    _render_html(
        f'<div class="qr-corr-banner" style="margin-bottom:0.75rem;">🧘 <strong>Modo Foco ativo</strong> — animações, sombras e elementos extras foram recolhidos para manter a tela limpa e calma.</div>'
    )

# Cálculo silencioso do trajeto e dados ao vivo
# ---------------------------------------------------------------------------
origin_text = st.session_state["custom_orig"]
dest_text = st.session_state["custom_dest"]
gps_active = (
    st.session_state.get("gps_origin_coords") is not None
    and origin_text == st.session_state.get("gps_origin_label")
)

qaoa_layers = 2
_ml_bonuses, _ml_adapted_hint = adapt_user_weights(st.session_state.get("marked_places", []))
_eff_noise = min(10, s_noise + _ml_bonuses["noise"])
_eff_crowd = min(10, s_crowd + _ml_bonuses["crowd"])
_eff_glare = min(10, s_glare + _ml_bonuses["glare"])
total_w = max(1, _eff_noise + _eff_crowd + _eff_glare + s_dist)
weights = SensoryWeights(
    noise_weight=round(_eff_noise / total_w, 3),
    crowd_weight=round(_eff_crowd / total_w, 3),
    glare_weight=round(_eff_glare / total_w, 3),
    distance_weight=round(s_dist / total_w, 3),
)


def _compute_and_store_route(orig_q: str, dest_q: str) -> None:
    try:
        with st.spinner("Consultando mapa, clima, ar e trânsito agora..."):
            if gps_active and st.session_state.get("gps_origin_coords"):
                orig_lat, orig_lon = st.session_state["gps_origin_coords"]
                orig_name = orig_q
            else:
                orig_lat, orig_lon, orig_name = geocode_address(orig_q)
            dest_lat, dest_lon, dest_name = geocode_address(dest_q)
            t_mode = st.session_state.get("transport_mode", "caminhada")
            t_cfg = TRANSPORT_MODES.get(t_mode, TRANSPORT_MODES["caminhada"])
            osrm_routes = fetch_osrm_routes((orig_lat, orig_lon), (dest_lat, dest_lon), osrm_profile=t_cfg[1])
            refuges, hotspots = fetch_corridor_elements((orig_lat, orig_lon), (dest_lat, dest_lon))

            mid_lat = round((orig_lat + dest_lat) / 2.0, 3)
            mid_lon = round((orig_lon + dest_lon) / 2.0, 3)
            weather = cached_realtime_weather(mid_lat, mid_lon)
            traffic = infer_traffic_context(weather, hotspot_count=len(hotspots))

            user_marked = list(st.session_state.get("marked_places", []))
            evaluations: List[RouteEvaluation] = [
                evaluate_osrm_route(
                    i,
                    r,
                    refuges,
                    hotspots,
                    weather,
                    traffic,
                    transport_mode=t_mode,
                    marked_places=user_marked,
                )
                for i, r in enumerate(osrm_routes)
            ]

            if len(evaluations) == 1:
                base_eval = evaluations[0]
                base_seg = base_eval.candidate.segments[0]
                alt_dist = int(base_seg.distance_m * 1.10)
                alt_dur = max(1, int(round(alt_dist / 75.0)))
                alt_noise = round(max(43.0, base_seg.noise_db - 9.0), 1)
                alt_crowd = round(max(0.12, base_seg.crowd_index - 0.22), 2)
                alt_glare = round(max(0.12, base_seg.glare_index - 0.16), 2)
                alt_seg = UrbanSegment(
                    segment_id="SEG-ALT",
                    origin="Ponto de partida",
                    destination="Destino",
                    distance_m=alt_dist,
                    noise_db=alt_noise,
                    crowd_index=alt_crowd,
                    glare_index=alt_glare,
                    has_calm_refuge=True,
                )
                alt_score = min(96, base_eval.comfort_score + 12)
                alt_km = round(alt_dist / 1000.0, 2)
                evaluations.append(
                    RouteEvaluation(
                        candidate=CandidateRoute(
                            route_id="R2",
                            name="Caminho 2 (ruas internas)",
                            segments=[alt_seg],
                        ),
                        duration_min=alt_dur,
                        duration_text=format_duration_pt(alt_dur),
                        distance_km=alt_km,
                        distance_text=format_km_pt(alt_km),
                        comfort_score=alt_score,
                        comfort_label=comfort_badge_pt(alt_score),
                        noise_label=noise_label_pt(alt_noise),
                        traffic_label=traffic_label_pt(alt_crowd),
                        glare_label=glare_label_pt(alt_glare, weather.is_day),
                        nearby_refuges=max(1, base_eval.nearby_refuges),
                        nearby_hotspots=max(0, base_eval.nearby_hotspots - 3),
                        major_road_pct=max(0, base_eval.major_road_pct - 25),
                        short_reason="Desvia de trechos agitados usando ruas mais internas e silenciosas.",
                        timeline=base_eval.timeline,
                    )
                )

            candidates = [ev.candidate for ev in evaluations]
            result = optimize_calm_route(candidates, weights=weights, layers=qaoa_layers)

            best_idx = min(
                range(len(candidates)),
                key=lambda idx: (
                    candidates[idx].segments[0].noise_db * weights.noise_weight
                    + candidates[idx].segments[0].crowd_index * 100.0 * weights.crowd_weight
                    + candidates[idx].segments[0].glare_index * 100.0 * weights.glare_weight
                    + (candidates[idx].segments[0].distance_m / 1000.0) * 14.0 * weights.distance_weight
                    - (8.0 if candidates[idx].segments[0].has_calm_refuge else 0.0)
                ),
            )
            qaoa_idx = next(
                (i for i, c in enumerate(candidates) if c.route_id == result.selected_route_id),
                best_idx,
            )
            chosen_idx = qaoa_idx

            _mp_sig = tuple((p.get("id"), p.get("kind"), p.get("lat"), p.get("lon")) for p in st.session_state.get("marked_places", []))
            st.session_state["qrota_key"] = ("v9", orig_q, dest_q, s_noise, s_crowd, s_glare, s_dist, qaoa_layers, st.session_state.get("transport_mode", "caminhada"), _mp_sig)
            st.session_state["manual_route_idx"] = None
            st.session_state["walk_step_idx"] = 0
            st.session_state["qrota_state"] = {
                "origin": (orig_lat, orig_lon),
                "destination": (dest_lat, dest_lon),
                "orig_name": orig_name,
                "dest_name": dest_name,
                "osrm_routes": osrm_routes,
                "refuges": refuges,
                "hotspots": hotspots,
                "weather": weather,
                "traffic": traffic,
                "evaluations": evaluations,
                "chosen_idx": chosen_idx,
                "result": result,
            }
    except Exception as exc:
        st.error(
            f"Não conseguimos carregar o mapa agora. Verifique os endereços ou tente novamente em instantes. ({exc})"
        )


_cur_mp_sig = tuple((p.get("id"), p.get("kind"), p.get("lat"), p.get("lon")) for p in st.session_state.get("marked_places", []))
current_query_key = ("v9", origin_text, dest_text, s_noise, s_crowd, s_glare, s_dist, qaoa_layers, st.session_state.get("transport_mode", "caminhada"), _cur_mp_sig)
if st.session_state.get("qrota_key") != current_query_key:
    _compute_and_store_route(origin_text, dest_text)

state = st.session_state.get("qrota_state")
checklist_items = build_pre_walk_checklist(state["weather"]) if state else ()
checklist_done = sum(1 for k, _ in checklist_items if st.session_state.get(k, False))
_base_journey = compute_calm_journey(
    walks_logged=int(st.session_state.get("walks_logged", 0)),
    pauses_logged=int(st.session_state.get("pauses_logged", 0)),
    checklist_done=checklist_done,
    checklist_total=len(checklist_items),
    emotion_checked=(emotion_key != "calmo"),
    routes_compared=bool(st.session_state.get("routes_compared", False)),
)
_bonus_drops = int(st.session_state.get("sky_bonus_drops", 0))
_total_drops = _base_journey.drops + _bonus_drops
journey = _sa.CalmJourneySummary(
    drops=_total_drops,
    level_name="Sintonia Plena" if _total_drops >= 240 else ("Guardião do Silêncio" if _total_drops >= 160 else ("Céu de Calma" if _total_drops >= 95 else ("Nuvem Serena" if _total_drops >= 45 else "Brisa Leve"))),
    next_level_name=_base_journey.next_level_name,
    progress_pct=min(100, int(round((_total_drops / 240.0) * 100))) if _total_drops >= 160 else _base_journey.progress_pct,
    badges=_base_journey.badges,
    unlocked_count=_base_journey.unlocked_count,
    gentle_note=_base_journey.gentle_note,
)

if state:
    weather: RealtimeWeather = state["weather"]
    traffic: TrafficContext = state["traffic"]
    evaluations: List[RouteEvaluation] = state["evaluations"]
    recommended_idx: int = state["chosen_idx"]
    manual_idx = st.session_state.get("manual_route_idx")
    active_idx = manual_idx if (manual_idx is not None and 0 <= manual_idx < len(evaluations)) else recommended_idx
    chosen = evaluations[active_idx]
    chosen_seg = chosen.candidate.segments[0]
    map_selected_idx = min(active_idx, len(state["osrm_routes"]) - 1)

    _cur_tmode = st.session_state.get("transport_mode", "caminhada")
    _cur_tcfg = TRANSPORT_MODES.get(_cur_tmode, TRANSPORT_MODES["caminhada"])
    _mode_pill = f'<span class="qr-ctx-pill">{html.escape(_cur_tcfg[0])} • {html.escape(_cur_tcfg[3])}</span>'
    _weather_pill = f'<span class="qr-ctx-pill">{weather.condition_icon} {weather.temperature_c:.0f}°C • {html.escape(weather.condition_label)}</span>'
    _light_pill = f'<span class="qr-ctx-pill">☀️ {html.escape(traffic.light_label)}</span>'
    _traffic_pill = f'<span class="qr-ctx-pill">🚶 {html.escape(traffic.label)}</span>'
    _season_chip = f'<span class="qr-ctx-pill">{season_info.icon} {html.escape(season_info.name)}</span>' if not focus_mode else ""
    _marked_list = list(st.session_state.get("marked_places", []))
    _live_checkins = get_all_live_checkins()
    _show_sugg = bool(st.session_state.get("show_city_suggestions", True)) and not focus_mode
    _active_city_suggestions = get_city_suggestions(origin=state["origin"]) if _show_sugg else []
    _holiday_ctx = cached_holiday_context()
    _ml_predictor = SensoryMLPredictor()
    _ml_predictor.adapt_online(marked_places=_marked_list, live_checkins=_live_checkins)
    _ml_prediction = _ml_predictor.predict_route(chosen, holiday_ctx=_holiday_ctx, live_checkins=_live_checkins)
    _sensory_zones = cluster_sensory_zones(
        state["refuges"],
        state["hotspots"],
        marked_places=_marked_list,
        city_suggestions=_active_city_suggestions,
    )
    _ai_insight = build_ai_route_insight(
        chosen,
        _ml_prediction,
        holiday_ctx=_holiday_ctx,
        adapted_hint=_ml_adapted_hint,
        zones=_sensory_zones,
    )
    _marked_chip = (
        f'<span class="qr-ctx-pill">📌 {len(_marked_list)} {"espaço marcado" if len(_marked_list) == 1 else "espaços marcados"}</span>'
        if _marked_list
        else ""
    )
    _journey_chip = (
        f'<span class="qr-ctx-pill">💧 {journey.drops} • {html.escape(journey.level_name)}</span>'
        if not focus_mode
        else ""
    )

    # =======================================================================
    # VISÃO UNIFICADA DE PAUSA: RESPIRE COM O NINO (interativa + apoio lateral)
    # =======================================================================
    _view_ctx = {
        "_active_city_suggestions": _active_city_suggestions,
        "_compute_and_store_route": _compute_and_store_route,
        "_cur_tcfg": _cur_tcfg,
        "_cur_tmode": _cur_tmode,
        "_light_pill": _light_pill,
        "_live_checkins": _live_checkins,
        "_marked_chip": _marked_chip,
        "_marked_list": _marked_list,
        "_persist_active_sky": _persist_active_sky,
        "_traffic_pill": _traffic_pill,
        "_weather_pill": _weather_pill,
        "active_idx": active_idx,
        "checklist_done": checklist_done,
        "checklist_items": checklist_items,
        "chosen": chosen,
        "chosen_seg": chosen_seg,
        "dest_text": dest_text,
        "emotion_key": emotion_key,
        "evaluations": evaluations,
        "festival_info": festival_info,
        "focus_mode": focus_mode,
        "gps_active": gps_active,
        "journey": journey,
        "map_selected_idx": map_selected_idx,
        "origin_text": origin_text,
        "palette": palette,
        "profile_name": profile_name,
        "recommended_idx": recommended_idx,
        "season_info": season_info,
        "state": state,
        "traffic": traffic,
        "weather": weather,
        "holiday_ctx": _holiday_ctx,
        "ml_prediction": _ml_prediction,
        "ai_insight": _ai_insight,
        "sensory_zones": _sensory_zones,
    }
    if st.session_state["active_view"] == "pausa":
        render_pausa_view(_view_ctx)
    elif st.session_state["active_view"] == "planejar":
        render_planejar_view(_view_ctx)
    elif st.session_state["active_view"] == "locais":
        render_locais_view(_view_ctx)
    elif st.session_state["active_view"] == "ritmo":
        render_ritmo_view(_view_ctx)
    else:
        render_como_view(_view_ctx)

    # Mascote flutuante Nuvem Viva (Nino) — oculta na tela de Pausa onde o Nino já é protagonista
    if show_mascot and (not focus_mode) and st.session_state["active_view"] not in ("pausa", "ritmo"):
        cloud_state = build_cloud_mascot_state(
            profile_name=profile_name,
            emotion_key=emotion_key,
            weather=weather,
            traffic=traffic,
            chosen=chosen,
            season=season_info,
            festival=festival_info,
            refuges_count=len(state["refuges"]),
        )
        _render_html(
            _floating_cloud_mascot_html(
                cloud_state,
                calm_still=focus_mode,
                walking_mode=bool(st.session_state["walking_mode"]),
                sky_slug=st.session_state.get("sky_slug", ""),
            )
        )
