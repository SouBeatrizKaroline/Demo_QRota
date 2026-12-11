"""Folha de estilos editorial acessível (WCAG AAA) do QRota."""

from __future__ import annotations

from typing import Any, Dict


def build_app_css(
    palette: Dict[str, Any],
    font_px: str,
    root_html_px: str,
    focus_mode: bool,
    breath_anim: str,
) -> str:
    # Garante aliases compatíveis de paleta antes de renderizar componentes de comparação
    palette.setdefault("soft", palette.get("surface_soft", "#E6F0EE"))
    palette.setdefault("card", palette.get("surface", "#FFFFFF"))
    palette.setdefault("on_accent", "#0B1F1E" if palette.get("is_dark") else "#FFFFFF")
    palette.setdefault("lavender_soft", "#241E36" if palette.get("is_dark") else "#EFEAF8")
    palette.setdefault("lavender_text", "#D6CCF0" if palette.get("is_dark") else "#4C3F6B")
    return f"""
    <style>
      @import url('https://fonts.googleapis.com/css2?family=Lexend:wght@400;500;600;700;800&display=swap');

      #MainMenu, footer, [data-testid="stToolbar"] {{ visibility: hidden; }}
      header[data-testid="stHeader"] {{ background: transparent; }}

      html {{
        font-size: {root_html_px} !important;
      }}
      .stApp {{
        background-color: {"#F3F2EE" if (focus_mode and not palette["is_dark"]) else palette["bg"]};
        background-image: {"none" if focus_mode else palette["bg_grad"]};
        color: {palette["text"]};
        font-family: "Lexend", -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
        font-size: {font_px};
      }}
      {"*, *::before, *::after { box-shadow: none !important; animation: none !important; transition: none !important; }" if focus_mode else ""}
      h1, h2, h3, h4, .qr-brand-title, .qr-hero-time, .qr-side-title, .qr-topnav-title {{
        font-family: "Lexend", -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
      }}

      section[data-testid="stSidebar"] {{
        background-color: {palette["sidebar_bg"]};
        border-right: 1px solid {palette["border"]};
      }}
      section[data-testid="stSidebar"] > div {{
        padding-top: 1.2rem;
      }}
      section[data-testid="stSidebar"] * {{
        color: {palette["text"]};
      }}
      .qr-side-brand {{
        display: flex;
        align-items: center;
        gap: 0.65rem;
        padding: 0.25rem 0.1rem 0.85rem 0.1rem;
        margin-bottom: 0.55rem;
        border-bottom: 1px solid {palette["border"]};
      }}
      .qr-side-logo {{
        display: flex;
        align-items: center;
        justify-content: center;
        flex-shrink: 0;
      }}
      .qr-side-title {{
        font-size: 1.35rem;
        font-weight: 800;
        color: {palette["text"]};
        line-height: 1.1;
      }}
      .qr-side-sub {{
        font-size: 0.78rem;
        color: {palette["muted"]};
        margin-top: 0.12rem;
      }}
      .qr-side-step {{
        font-size: 0.76rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.06em;
        color: {palette["text"]};
        margin: 1rem 0 0.45rem 0;
      }}

      /* Top Navigation Bar (estilo Web App / PWA) */
      div[data-testid="stVerticalBlockBorderWrapper"]:has(.qr-topnav-anchor) {{
        background: {palette["surface"]} !important;
        border: 1.5px solid {palette["border"]} !important;
        border-radius: 20px !important;
        padding: 0.55rem 0.9rem !important;
        margin-bottom: 0.95rem !important;
        box-shadow: {palette["shadow_sm"]} !important;
      }}
      .qr-topnav-brand {{
        display: flex;
        align-items: center;
        gap: 0.6rem;
        padding-top: 0.1rem;
      }}
      .qr-topnav-title {{
        font-size: 1.32rem;
        font-weight: 800;
        color: {palette["text"]};
        line-height: 1.05;
        letter-spacing: -0.02em;
      }}
      .qr-topnav-sub {{
        font-size: 0.75rem;
        color: {palette["muted"]};
        line-height: 1.2;
      }}

      /* Cartões de planejamento ("Para onde vamos agora?") */
      div[data-testid="stVerticalBlockBorderWrapper"]:has(.qr-plan-card-anchor) {{
        background: {palette["surface"]} !important;
        border: 1.5px solid {palette["border"]} !important;
        border-radius: 22px !important;
        padding: 1.05rem 1.15rem 1.1rem 1.15rem !important;
        margin-bottom: 0.9rem !important;
        box-shadow: {palette["shadow"]} !important;
      }}
      .qr-plan-heading {{
        font-family: "Lexend", sans-serif;
        font-size: 1.16rem;
        font-weight: 800;
        color: {palette["text"]};
        margin: 0 0 0.65rem 0;
        display: flex;
        align-items: center;
        gap: 0.45rem;
      }}

      /* Cartão de Modo Caminhada */
      .qr-walk-banner {{
        background: {palette["surface"]};
        border: 1.5px solid {palette["border"]};
        border-left: 6px solid {palette["accent"]};
        border-radius: 22px;
        padding: 1rem 1.25rem;
        margin-bottom: 0.85rem;
        box-shadow: {palette["shadow"]};
        display: flex;
        align-items: center;
        gap: 1rem;
      }}
      .qr-walk-arrow {{
        width: 48px;
        height: 48px;
        border-radius: 14px;
        background: {palette["accent_soft"]};
        color: {palette["accent"]};
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 1.55rem;
        font-weight: 800;
        flex-shrink: 0;
      }}
      .qr-walk-main {{
        font-size: 1.22rem;
        font-weight: 800;
        color: {palette["text"]};
        line-height: 1.2;
      }}
      .qr-walk-sub {{
        font-size: 0.9rem;
        color: {palette["muted"]};
        margin-top: 0.18rem;
      }}
      .qr-walk-footer {{
        background: {palette["surface"]};
        border: 1.5px solid {palette["border"]};
        border-radius: 22px;
        padding: 1rem 1.2rem;
        margin-top: 0.75rem;
        margin-bottom: 0.65rem;
        box-shadow: {palette["shadow_sm"]};
      }}
      .qr-walk-progress-dots {{
        display: flex;
        align-items: center;
        gap: 6px;
        margin-top: 0.6rem;
      }}
      .qr-walk-seg {{
        flex: 1;
        height: 9px;
        border-radius: 999px;
      }}

      /* Radio cards da sidebar */
      div[data-testid="stSidebar"] div[role="radiogroup"] {{
        gap: 0.35rem;
      }}
      div[data-testid="stSidebar"] div[role="radiogroup"] label {{
        background: {palette["surface"]};
        border: 1px solid {palette["border"]};
        border-radius: 14px;
        padding: 0.45rem 0.7rem;
        margin-bottom: 0.25rem;
      }}
      div[data-testid="stSidebar"] div[role="radiogroup"] label:has(input:checked) {{
        background: {palette["accent_soft"]};
        border-color: {palette["accent"]};
        font-weight: 700;
      }}

      /* Inputs & Selects */
      .stTextInput > div > div > input,
      .stSelectbox > div > div {{
        background-color: {palette["bg"]} !important;
        color: {palette["text"]} !important;
        border: 1.5px solid {palette["border"]} !important;
        border-radius: 14px !important;
        font-family: "Lexend", sans-serif !important;
      }}
      .stTextInput > div > div > input:focus {{
        border-color: {palette["accent"]} !important;
        box-shadow: 0 0 0 3px {palette["accent_soft"]} !important;
      }}

      /* Botões com visual Web / PWA */
      .stButton > button {{
        border-radius: 14px !important;
        font-family: "Lexend", sans-serif !important;
        font-weight: 600 !important;
        min-height: 2.55rem;
        height: auto !important;
        padding: 0.42rem 0.75rem !important;
        line-height: 1.25 !important;
        border: 1.5px solid {palette["border"]} !important;
        background-color: {palette["surface"]} !important;
        color: {palette["text"]} !important;
        transition: all 0.16s ease;
      }}
      .stButton > button:hover {{
        border-color: {palette["accent"]} !important;
        background-color: {palette["accent_soft"]} !important;
      }}
      .stButton > button[kind="primary"] {{
        background: {palette["accent"]} !important;
        color: {palette["on_accent"]} !important;
        border: none !important;
        box-shadow: 0 6px 18px rgba(26, 94, 78, 0.22);
      }}
      .stButton > button[kind="primary"]:hover {{
        filter: brightness(1.06);
      }}

      /* Abas limpas com sublinhado Verde Floresta */
      .stTabs [data-baseweb="tab-list"] {{
        gap: 1.2rem;
        background: transparent;
        padding: 0 0.15rem;
        border-radius: 0;
        border: none;
        border-bottom: 1.5px solid {palette["border"]};
      }}
      .stTabs [data-baseweb="tab"] {{
        border-radius: 0;
        padding: 0.55rem 0.25rem;
        font-family: "Lexend", sans-serif;
        font-weight: 600;
        color: {palette["muted"]};
        background: transparent;
        border-bottom: 3px solid transparent;
      }}
      .stTabs [aria-selected="true"] {{
        background: transparent !important;
        color: {palette["accent"]} !important;
        border-bottom: 3px solid {palette["accent"]} !important;
        font-weight: 700 !important;
      }}

      [data-testid="stMainBlockContainer"], section.main .block-container, .block-container {{
        padding-top: 1rem !important;
        padding-bottom: 5.5rem !important;
        padding-left: 2rem !important;
        padding-right: 2rem !important;
        max-width: 100% !important;
        width: 100% !important;
        margin: 0 auto !important;
      }}
      @keyframes qrFadeSlide {{
        from {{ opacity: 0; transform: translateY(6px); }}
        to {{ opacity: 1; transform: translateY(0); }}
      }}
      @keyframes qrFillGrow {{
        from {{ width: 4%; }}
      }}
      .qr-hero-card, .qr-step-card, .qr-step-alert, .qr-refuge-card, .qr-caa-card, .qr-how-card, .qr-journey-hero, .qr-badge-card {{
        animation: {"none" if focus_mode else "qrFadeSlide 0.32s ease-out"};
        transition: transform 0.18s ease, box-shadow 0.18s ease, border-color 0.18s ease;
      }}
      .qr-refuge-card:hover, .qr-caa-card:hover, .qr-how-card:hover, .qr-badge-card:hover, .qr-step-card:hover {{
        transform: {"none" if focus_mode else "translateY(-2px)"};
        border-color: {palette["accent"]};
      }}
      .qr-meter-fill {{
        animation: {"none" if focus_mode else "qrFillGrow 0.65s ease-out"};
      }}
      .stButton > button:active {{
        transform: scale(0.985);
      }}

      /* Pílulas de contexto ao vivo acima do mapa */
      .qr-ctx-pill-row {{
        display: flex;
        flex-wrap: wrap;
        justify-content: flex-end;
        gap: 0.45rem;
        margin-bottom: 0.65rem;
      }}
      .qr-ctx-pill {{
        display: inline-flex;
        align-items: center;
        gap: 0.35rem;
        padding: 0.36rem 0.78rem;
        border-radius: 999px;
        background: {palette["surface"]};
        border: 1.5px solid {palette["border"]};
        color: {palette["text"]};
        font-size: 0.8rem;
        font-weight: 600;
        box-shadow: {palette["shadow_sm"]};
      }}
      .qr-corr-banner {{
        background: {palette["surface"]};
        border: 1.5px solid {palette["border"]};
        border-left: 5px solid {palette["accent"]};
        border-radius: 16px;
        padding: 0.75rem 1.05rem;
        margin-bottom: 0.85rem;
        color: {palette["text"]};
        font-size: 0.9rem;
        line-height: 1.48;
        box-shadow: {palette["shadow_sm"]};
      }}

      /* Cartão principal de conforto */
      .qr-hero-card {{
        background: {palette["surface"]};
        border: 1.5px solid {palette["border"]};
        border-radius: 22px;
        padding: 1.2rem 1.25rem;
        margin-bottom: 0.7rem;
        box-shadow: {palette["shadow"]};
      }}
      .qr-hero-top {{
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 0.85rem;
        margin-bottom: 0.85rem;
      }}
      .qr-score-pill {{
        display: inline-block;
        background: {palette["good_soft"]};
        color: {palette["good"]};
        border-radius: 999px;
        padding: 0.26rem 0.75rem;
        font-size: 0.78rem;
        font-weight: 800;
        margin-bottom: 0.4rem;
      }}
      .qr-hero-time {{
        font-size: 1.62rem;
        font-weight: 800;
        color: {palette["text"]};
        margin: 0;
        line-height: 1.15;
        letter-spacing: -0.025em;
      }}
      .qr-hero-dist {{
        color: {palette["muted"]};
        font-size: 0.88rem;
        margin: 0.22rem 0 0 0;
        font-weight: 600;
      }}
      .qr-why-box {{
        background: {palette["surface_soft"]};
        border-radius: 15px;
        padding: 0.82rem 0.95rem;
        font-size: 0.88rem;
        line-height: 1.48;
        color: {palette["text"]};
        margin-bottom: 0.95rem;
      }}
      .qr-meter {{
        margin-bottom: 0.72rem;
      }}
      .qr-meter-head {{
        display: flex;
        justify-content: space-between;
        font-size: 0.84rem;
        margin-bottom: 0.28rem;
        color: {palette["text"]};
      }}
      .qr-meter-track {{
        height: 9px;
        border-radius: 999px;
        background: {palette["surface_soft"]};
        overflow: hidden;
      }}
      .qr-meter-fill {{
        height: 100%;
        border-radius: 999px;
      }}
      .qr-pause-note {{
        margin-top: 0.85rem;
        padding-top: 0.72rem;
        border-top: 1px solid {palette["border"]};
        font-size: 0.83rem;
        color: {palette["muted"]};
        line-height: 1.45;
      }}

      .qr-timeline-box {{
        background: {palette["surface"]};
        border: 1.5px solid {palette["border"]};
        border-radius: 16px;
        padding: 0.78rem 0.95rem;
        margin-top: 0.65rem;
        box-shadow: {palette["shadow_sm"]};
      }}
      .qr-timeline-head {{
        display: flex;
        flex-wrap: wrap;
        justify-content: space-between;
        gap: 0.35rem;
        font-size: 0.82rem;
        margin-bottom: 0.45rem;
        color: {palette["text"]};
      }}
      .qr-pin-mini {{
        display: inline-flex;
        align-items: center;
        justify-content: center;
        width: 21px;
        height: 21px;
        border-radius: 50%;
        color: #FFFFFF;
        font-size: 0.7rem;
        font-weight: 800;
        flex-shrink: 0;
      }}
      .qr-legend {{
        display: flex;
        flex-wrap: wrap;
        gap: 0.95rem;
        background: {palette["surface"]};
        border: 1px solid {palette["border"]};
        border-radius: 14px;
        padding: 0.6rem 0.95rem;
        margin-top: 0.55rem;
        font-size: 0.82rem;
        color: {palette["text"]};
      }}
      .qr-dot {{
        display: inline-block;
        width: 9px;
        height: 9px;
        border-radius: 50%;
        margin-right: 6px;
        vertical-align: middle;
      }}

      .qr-step-card {{
        background: {palette["surface"]};
        border: 1.5px solid {palette["border"]};
        border-left: 5px solid {palette["accent"]};
        border-radius: 16px;
        padding: 0.88rem 1.05rem;
        margin-bottom: 0.65rem;
        box-shadow: {palette["shadow_sm"]};
      }}
      .qr-option-card {{
        background: {palette["surface"]};
        border: 1.5px solid {palette["border"]};
        border-radius: 18px;
        padding: 1rem 1.15rem;
        margin-bottom: 0.55rem;
        box-shadow: {palette["shadow_sm"]};
      }}
      .qr-option-card.best {{
        border-color: {palette["accent"]};
        box-shadow: {palette["shadow"]};
      }}
      .qr-option-head {{
        display: flex;
        flex-wrap: wrap;
        justify-content: space-between;
        align-items: center;
        gap: 0.5rem;
        margin-bottom: 0.4rem;
      }}
      .qr-tag {{
        display: inline-block;
        padding: 0.24rem 0.72rem;
        border-radius: 999px;
        font-size: 0.76rem;
        font-weight: 800;
      }}
      .qr-tag-best {{
        background: {palette["accent_soft"]};
        color: {palette["accent"]};
      }}
      .qr-tag-alt {{
        background: {palette["surface_soft"]};
        color: {palette["muted"]};
      }}
      .qr-meta-row {{
        display: flex;
        flex-wrap: wrap;
        gap: 0.9rem;
        font-size: 0.86rem;
        color: {palette["muted"]};
        margin-top: 0.5rem;
      }}
      .qr-refuge-grid {{
        display: grid;
        grid-template-columns: repeat(auto-fill, minmax(225px, 1fr));
        gap: 0.8rem;
      }}
      .qr-refuge-card {{
        background: {palette["surface"]};
        border: 1.5px solid {palette["border"]};
        border-radius: 16px;
        padding: 0.95rem 1.08rem;
        box-shadow: {palette["shadow_sm"]};
      }}
      .qr-breath-card {{
        background: {palette["surface"]};
        border: 1.5px solid {palette["border"]};
        border-radius: 20px;
        padding: 1.1rem 1.2rem;
        margin-bottom: 0.8rem;
        display: flex;
        align-items: center;
        gap: 1rem;
        box-shadow: {palette["shadow_sm"]};
      }}
      @keyframes breathCircle {{
        0%, 100% {{ transform: scale(0.86); opacity: 0.72; }}
        33% {{ transform: scale(1.1); opacity: 1; }}
        66% {{ transform: scale(1.1); opacity: 0.95; }}
      }}
      .qr-breath-orb {{
        width: 54px;
        height: 54px;
        flex-shrink: 0;
        border-radius: 50%;
        background: radial-gradient(circle, {palette["accent_soft"]} 0%, {palette["accent"]} 100%);
        animation: {breath_anim};
      }}
      .qr-caa-card {{
        background: {palette["surface"]};
        border: 1.5px solid {palette["accent"]};
        border-radius: 18px;
        padding: 0.95rem 1.1rem;
        margin-bottom: 0.5rem;
        box-shadow: {palette["shadow_sm"]};
      }}
      .qr-caa-spotlight {{
        background: {palette["accent_soft"]};
        border: 2.5px solid {palette["accent"]};
        border-radius: 22px;
        padding: 1.35rem 1.45rem;
        margin-bottom: 1rem;
        text-align: center;
      }}
      .qr-journey-hero {{
        background: {palette["surface"]};
        border: 1.5px solid {palette["border"]};
        border-radius: 22px;
        padding: 1.25rem 1.4rem;
        margin-bottom: 1rem;
        box-shadow: {palette["shadow_sm"]};
      }}
      .qr-ctx-kicker {{
        font-size: 0.74rem;
        text-transform: uppercase;
        letter-spacing: 0.06em;
        color: {palette["muted"]};
        font-weight: 800;
        margin-bottom: 0.2rem;
      }}
      .qr-live-pill {{
        display: inline-flex;
        align-items: center;
        gap: 0.4rem;
        padding: 0.4rem 0.85rem;
        border-radius: 999px;
        background: {palette["accent_soft"]};
        color: {palette["accent"]};
        font-size: 0.82rem;
        font-weight: 800;
      }}
      .qr-badge-grid {{
        display: grid;
        grid-template-columns: repeat(auto-fill, minmax(215px, 1fr));
        gap: 0.8rem;
        margin-top: 0.7rem;
      }}
      .qr-badge-card {{
        background: {palette["surface"]};
        border: 1.5px solid {palette["border"]};
        border-radius: 18px;
        padding: 0.95rem 1.08rem;
        box-shadow: {palette["shadow_sm"]};
      }}
      .qr-badge-card.unlocked {{
        border-color: {palette["accent"]};
        background: {palette["accent_soft"]};
      }}
      .qr-badge-card.locked {{
        opacity: 0.66;
      }}
      .qr-how-grid {{
        display: grid;
        grid-template-columns: repeat(3, minmax(0, 1fr));
        gap: 0.9rem;
        margin-top: 0.6rem;
      }}
      @media (max-width: 820px) {{
        .qr-how-grid {{ grid-template-columns: 1fr; }}
        .qr-ctx-pill-row {{ justify-content: flex-start; }}
      }}
      .qr-how-card {{
        background: {palette["surface"]};
        border: 1.5px solid {palette["border"]};
        border-radius: 18px;
        padding: 1.1rem 1.2rem;
        box-shadow: {palette["shadow_sm"]};
      }}

      /* Mascote flutuante Nino (cartão horizontal Apoio / Pausa) */
      @keyframes ninoFloat {{
        0%, 100% {{ transform: translateY(0px); }}
        50% {{ transform: translateY(-4px); }}
      }}
      .nino-dock {{
        position: fixed;
        right: 16px;
        bottom: 72px;
        z-index: 9999;
        display: flex;
        flex-direction: column;
        align-items: flex-end;
      }}
      .nino-details {{
        display: flex;
        flex-direction: column-reverse;
        align-items: flex-end;
      }}
      .nino-avatar-btn {{
        list-style: none;
        cursor: pointer;
        position: relative;
        width: 70px;
        height: 70px;
        border-radius: 50%;
        display: inline-flex;
        align-items: center;
        justify-content: center;
        background: radial-gradient(circle, {palette["surface"]} 55%, {palette["accent_soft"]} 100%);
        border: 2px solid {palette["accent"]};
        box-shadow: 0 10px 28px rgba(26, 94, 78, 0.22);
        user-select: none;
        transition: transform 0.2s ease;
      }}
      .nino-avatar-btn:hover {{ transform: scale(1.07); }}
      .nino-avatar-btn::-webkit-details-marker {{ display: none; }}
      .nino-online-dot {{
        position: absolute;
        right: 4px;
        bottom: 4px;
        width: 13px;
        height: 13px;
        border-radius: 50%;
        background: #22C55E;
        border: 2.5px solid #FFFFFF;
      }}
      .nino-quick-actions {{
        display: flex;
        flex-wrap: wrap;
        gap: 6px;
        margin-top: 0.7rem;
      }}
      .nino-act-btn {{
        text-decoration: none !important;
        font-size: 0.78rem;
        font-weight: 700;
        padding: 5px 10px;
        border-radius: 999px;
        border: 1.5px solid {palette["border"]};
        background: {palette["surface_soft"]};
        color: {palette["text"]} !important;
        transition: all 0.15s ease;
      }}
      .nino-act-btn:hover {{ border-color: {palette["accent"]}; }}
      .nino-act-btn.primary {{
        background: {palette["accent"]};
        border-color: {palette["accent"]};
        color: {palette["on_accent"]} !important;
      }}
      .nino-trigger-icon {{
        display: flex;
        align-items: center;
        justify-content: center;
        flex-shrink: 0;
      }}
      .nino-trigger-copy {{
        display: flex;
        flex-direction: column;
        line-height: 1.2;
      }}
      @media (prefers-reduced-motion: reduce) {{
        .nino-trigger, .qr-breath-orb {{ animation: none !important; }}
      }}
      .nino-pill-tag {{
        font-family: "Lexend", sans-serif;
        font-weight: 700;
        font-size: 0.84rem;
        color: {palette["text"]};
      }}
      .nino-pill-sub {{
        font-family: "Lexend", sans-serif;
        font-weight: 500;
        font-size: 0.74rem;
        color: {palette["muted"]};
      }}
      .nino-bubble {{
        max-width: min(320px, calc(100vw - 36px));
        background: {palette["surface"]};
        color: {palette["text"]};
        border: 1.5px solid {palette["border"]};
        border-radius: 20px 20px 6px 20px;
        padding: 0.95rem 1.05rem;
        margin-bottom: 10px;
        box-shadow: 0 14px 34px rgba(15, 23, 42, 0.14);
      }}
      .nino-bubble-title {{
        font-family: "Lexend", sans-serif;
        font-weight: 800;
        font-size: 0.84rem;
        margin-bottom: 0.32rem;
      }}
      .nino-bubble-text {{
        font-size: 0.88rem;
        line-height: 1.5;
        color: {palette["text"]};
      }}
      /* Cartões de seleção de rota (Verde Floresta ativo + Névoa Sálvia alternativa) */
      .qr-route-card-active {{
        background: {palette["accent"]};
        color: {palette["on_accent"]};
        border: 2px solid {palette["accent"]};
        border-radius: 18px;
        padding: 0.95rem 1.05rem;
        margin-bottom: 0.55rem;
        box-shadow: 0 8px 22px rgba(26, 94, 78, 0.22);
      }}
      .qr-route-card-alt {{
        background: {palette["surface_soft"]};
        color: {palette["text"]};
        border: 1.5px solid {palette["border"]};
        border-radius: 18px;
        padding: 0.9rem 1.05rem;
        margin-bottom: 0.45rem;
      }}
      /* Cartão de alerta suave na Previsão Sensorial (Âmbar Caloroso) */
      .qr-step-alert {{
        background: {palette["warn_soft"]};
        border: 1.5px solid {palette["warn"]};
        border-left: 5px solid {palette["warn"]};
        border-radius: 16px;
        padding: 0.9rem 1.05rem;
        margin-bottom: 0.65rem;
      }}
      /* Tela dedicada Modo Pausa - Respire com o Nino (Screen 3) */
      .qr-pause-stage {{
        max-width: 560px;
        margin: 1rem auto 1.2rem auto;
        background: {palette["surface"]};
        border: 1.5px solid {palette["border"]};
        border-radius: 28px;
        padding: 2rem 1.6rem 1.8rem 1.6rem;
        text-align: center;
        box-shadow: {palette["shadow"]};
      }}
      .qr-pause-ring {{
        display: inline-flex;
        align-items: center;
        justify-content: center;
        width: 176px;
        height: 176px;
        border-radius: 50%;
        background: radial-gradient(circle, {palette["accent_soft"]} 0%, transparent 72%);
        animation: {breath_anim};
        margin: 0.6rem auto 1rem auto;
      }}
      .qr-pause-bar-track {{
        height: 10px;
        border-radius: 999px;
        background: {palette["surface_soft"]};
        overflow: hidden;
        max-width: 340px;
        margin: 0.85rem auto 1.25rem auto;
      }}
      .qr-pause-bar-fill {{
        width: 58%;
        height: 100%;
        border-radius: 999px;
        background: linear-gradient(90deg, {palette["accent"]} 0%, {palette.get("eucalyptus", palette["accent_2"])} 100%);
      }}
      .nino-bubble-hint {{
        margin-top: 0.45rem;
        font-size: 0.73rem;
        color: {palette["muted"]};
      }}
      /* Tela de Login full-viewport split-screen estilo Dontpad */
      [data-testid="stMainBlockContainer"]:has(.qr-login-shell-anchor),
      section.main .block-container:has(.qr-login-shell-anchor),
      .block-container:has(.qr-login-shell-anchor) {{
        min-height: 92vh !important;
        max-width: 1260px !important;
        margin: 0 auto !important;
        display: flex !important;
        flex-direction: column !important;
        justify-content: center !important;
        padding: 2rem 2.5rem !important;
      }}
      div[data-testid="stHorizontalBlock"]:has(.qr-login-hero) {{
        align-items: center !important;
      }}
      .qr-login-hero {{
        position: relative;
        overflow: hidden;
        background: linear-gradient(145deg, {palette["accent_soft"]} 0%, {palette["surface"]} 100%);
        border: 1.5px solid {palette["border"]};
        border-radius: 28px;
        padding: 2.4rem 2.5rem;
        box-shadow: {palette["shadow"]};
      }}
      .qr-login-hero-bg {{
        position: absolute;
        right: -36px;
        bottom: -36px;
        width: 240px;
        height: 240px;
        opacity: 0.14;
        pointer-events: none;
      }}
      .qr-login-brand-row {{
        display: inline-flex;
        align-items: center;
        gap: 0.7rem;
        background: {palette["surface"]};
        border: 1px solid {palette["border"]};
        border-radius: 999px;
        padding: 0.4rem 0.95rem 0.4rem 0.55rem;
        margin-bottom: 1.35rem;
        box-shadow: {palette["shadow_sm"]};
      }}
      .qr-login-hero-title {{
        font-size: 2.05rem;
        font-weight: 800;
        color: {palette["text"]};
        line-height: 1.18;
        letter-spacing: -0.02em;
        margin: 0 0 0.85rem 0;
      }}
      .qr-login-hero-sub {{
        font-size: 0.98rem;
        color: {palette["muted"]};
        line-height: 1.6;
        margin: 0 0 1.65rem 0;
        max-width: 52ch;
      }}
      .qr-login-feature-list {{
        display: flex;
        flex-direction: column;
        gap: 0.85rem;
      }}
      .qr-login-feature-item {{
        display: flex;
        align-items: flex-start;
        gap: 0.85rem;
        background: {palette["surface"]};
        border: 1px solid {palette["border"]};
        border-radius: 18px;
        padding: 0.85rem 1rem;
      }}
      .qr-login-feature-ico {{
        width: 38px;
        height: 38px;
        border-radius: 12px;
        background: {palette["accent_soft"]};
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 1.15rem;
        flex-shrink: 0;
      }}
      .qr-login-feature-title {{
        font-size: 0.92rem;
        font-weight: 700;
        color: {palette["text"]};
        line-height: 1.25;
        margin-bottom: 0.16rem;
      }}
      .qr-login-feature-desc {{
        font-size: 0.82rem;
        color: {palette["muted"]};
        line-height: 1.42;
      }}
      div[data-testid="stVerticalBlockBorderWrapper"]:has(.qr-login-form-anchor) {{
        background: {palette["surface"]} !important;
        border: 1.5px solid {palette["border"]} !important;
        border-radius: 28px !important;
        padding: 2.1rem 2.1rem 1.85rem 2.1rem !important;
        box-shadow: {palette["shadow"]} !important;
      }}
      .qr-login-form-title {{
        font-size: 1.45rem;
        font-weight: 800;
        color: {palette["text"]};
        line-height: 1.2;
        margin-bottom: 0.35rem;
      }}
      .qr-login-form-sub {{
        font-size: 0.9rem;
        color: {palette["muted"]};
        line-height: 1.5;
        margin-bottom: 1.15rem;
      }}
      .qr-login-divider {{
        display: flex;
        align-items: center;
        gap: 0.75rem;
        margin: 0.55rem 0 0.55rem 0;
        color: {palette["muted"]};
        font-size: 0.8rem;
        font-weight: 600;
      }}
      .qr-login-divider::before,
      .qr-login-divider::after {{
        content: "";
        flex: 1;
        height: 1px;
        background: {palette["border"]};
      }}
      .qr-login-footnote {{
        margin-top: 1.1rem;
        padding-top: 0.85rem;
        border-top: 1px solid {palette["border"]};
        font-size: 0.8rem;
        color: {palette["muted"]};
        text-align: center;
        line-height: 1.45;
      }}
      .qr-login-url-pill {{
        display: inline-flex;
        align-items: center;
        gap: 0.4rem;
        background: {palette["accent_soft"]};
        color: {palette["accent"]};
        border: 1px solid {palette["border"]};
        border-radius: 999px;
        padding: 0.34rem 0.85rem;
        font-size: 0.83rem;
        font-weight: 700;
        margin-top: 0.35rem;
        word-break: break-all;
      }}
      @media (max-width: 900px) {{
        [data-testid="stMainBlockContainer"]:has(.qr-login-shell-anchor),
        section.main .block-container:has(.qr-login-shell-anchor),
        .block-container:has(.qr-login-shell-anchor) {{
          min-height: auto !important;
          padding: 1.2rem 1rem !important;
        }}
        .qr-login-hero {{
          padding: 1.5rem 1.4rem;
        }}
        .qr-login-hero-title {{
          font-size: 1.55rem;
        }}
      }}
      /* Cartões de Espaços Marcados (Sobrecarga / Ajuda) */
      .qr-space-card {{
        background: {palette["surface"]};
        border: 1.5px solid {palette["border"]};
        border-left: 5px solid {palette["accent"]};
        border-radius: 16px;
        padding: 0.9rem 1rem;
        margin-bottom: 0.65rem;
        box-shadow: {palette["shadow_sm"]};
      }}
      .qr-space-overload {{
        border-left-color: #DC2626;
        background: {palette["warn_soft"]};
      }}
      .qr-space-help {{
        border-left-color: {palette["good"]};
        background: {palette["good_soft"]};
      }}
      .qr-reason-chip {{
        display: inline-block;
        background: {palette["surface"]};
        border: 1px solid {palette["border"]};
        color: {palette["text"]};
        border-radius: 999px;
        padding: 0.16rem 0.58rem;
        font-size: 0.76rem;
        font-weight: 600;
        margin: 0.22rem 0.25rem 0 0;
      }}

      /* ===== Limpeza Visual Web & Mobile (Baixa Carga Cognitiva) ===== */

      /* Barra superior mais leve e discreta (sem excesso de bordas) */
      div[data-testid="stVerticalBlockBorderWrapper"]:has(.qr-topnav-anchor) {{
        padding: 0.42rem 0.72rem !important;
        margin-bottom: 0.7rem !important;
      }}
      div[data-testid="stVerticalBlockBorderWrapper"]:has(.qr-topnav-anchor) .stButton > button {{
        min-height: 2.1rem !important;
        padding: 0.28rem 0.55rem !important;
        font-size: 0.82rem !important;
        border-radius: 999px !important;
        border-color: transparent !important;
        background-color: transparent !important;
        box-shadow: none !important;
      }}
      div[data-testid="stVerticalBlockBorderWrapper"]:has(.qr-topnav-anchor) .stButton > button:hover {{
        background-color: {palette["surface_soft"]} !important;
        border-color: transparent !important;
      }}
      div[data-testid="stVerticalBlockBorderWrapper"]:has(.qr-topnav-anchor) .stButton > button[kind="primary"] {{
        background: {palette["accent_soft"]} !important;
        color: {palette["accent"]} !important;
        border: 1px solid {palette["accent"]} !important;
        box-shadow: none !important;
      }}

      /* Cartão de planejamento: pílulas suaves e compactas em vez de botões pesados */
      div[data-testid="stVerticalBlockBorderWrapper"]:has(.qr-plan-card-anchor) {{
        padding: 0.85rem 1rem 0.9rem 1rem !important;
        margin-bottom: 0.7rem !important;
      }}
      div[data-testid="stVerticalBlockBorderWrapper"]:has(.qr-plan-card-anchor) div[data-testid="stVerticalBlock"] {{
        gap: 0.45rem !important;
      }}
      div[data-testid="stVerticalBlockBorderWrapper"]:has(.qr-plan-card-anchor) .stButton > button {{
        min-height: 2.1rem !important;
        padding: 0.28rem 0.62rem !important;
        font-size: 0.82rem !important;
        font-weight: 500 !important;
        border-radius: 999px !important;
        background-color: {palette["surface_soft"]} !important;
        border-color: transparent !important;
        box-shadow: none !important;
      }}
      div[data-testid="stVerticalBlockBorderWrapper"]:has(.qr-plan-card-anchor) .stButton > button:hover {{
        border-color: {palette["accent"]} !important;
        background-color: {palette["accent_soft"]} !important;
      }}
      div[data-testid="stVerticalBlockBorderWrapper"]:has(.qr-plan-card-anchor) .stButton > button[kind="primary"] {{
        background: {palette["accent"]} !important;
        color: {palette["on_accent"]} !important;
        font-weight: 600 !important;
        box-shadow: 0 3px 10px rgba(26, 94, 78, 0.16) !important;
      }}

      /* Pílulas de contexto mais leves acima do mapa */
      .qr-ctx-pill {{
        padding: 0.28rem 0.66rem;
        font-size: 0.76rem;
        background: {palette["surface_soft"]};
        border: 1px solid transparent;
        box-shadow: none;
        white-space: nowrap;
      }}
      .qr-legend {{
        gap: 0.65rem;
        padding: 0.48rem 0.8rem;
        font-size: 0.78rem;
      }}

      /* ===== Responsivo Mobile (<= 768px): Grade compacta de chips sem empilhar 12 botões gigantes ===== */
      @media (max-width: 768px) {{
        [data-testid="stMainBlockContainer"], section.main .block-container, .block-container {{
          padding-top: 0.55rem !important;
          padding-left: 0.75rem !important;
          padding-right: 0.75rem !important;
          padding-bottom: 5rem !important;
        }}

        /* Barra de navegação superior em pílulas horizontais compactas */
        div[data-testid="stVerticalBlockBorderWrapper"]:has(.qr-topnav-anchor) div[data-testid="stHorizontalBlock"] {{
          flex-direction: row !important;
          flex-wrap: wrap !important;
          gap: 0.32rem !important;
          align-items: center !important;
        }}
        div[data-testid="stVerticalBlockBorderWrapper"]:has(.qr-topnav-anchor) div[data-testid="stColumn"] {{
          width: auto !important;
          min-width: 0 !important;
          flex: 1 1 auto !important;
        }}
        div[data-testid="stVerticalBlockBorderWrapper"]:has(.qr-topnav-anchor) div[data-testid="stColumn"]:first-child {{
          flex: 1 0 100% !important;
          margin-bottom: 0.25rem !important;
        }}
        div[data-testid="stVerticalBlockBorderWrapper"]:has(.qr-topnav-anchor) .stButton > button,
        div[data-testid="stVerticalBlockBorderWrapper"]:has(.qr-topnav-anchor) [data-testid="stPopover"] > button {{
          font-size: 0.78rem !important;
          padding: 0.35rem 0.62rem !important;
          min-height: 2.6rem !important;
        }}

        /* Cartão de planejamento: inputs em cima, botões de transporte e filtros em grade limpa 3x2 */
        div[data-testid="stVerticalBlockBorderWrapper"]:has(.qr-plan-card-anchor) {{
          padding: 0.72rem 0.75rem !important;
          border-radius: 18px !important;
        }}
        div[data-testid="stVerticalBlockBorderWrapper"]:has(.qr-plan-card-anchor) div[data-testid="stHorizontalBlock"] {{
          flex-direction: row !important;
          flex-wrap: wrap !important;
          gap: 0.36rem !important;
          align-items: center !important;
        }}
        div[data-testid="stVerticalBlockBorderWrapper"]:has(.qr-plan-card-anchor) div[data-testid="stColumn"] {{
          width: auto !important;
          min-width: 96px !important;
          flex: 1 1 calc(33.33% - 0.36rem) !important;
        }}
        /* Campos de texto e selectbox ocupam largura total para digitação confortável */
        div[data-testid="stVerticalBlockBorderWrapper"]:has(.qr-plan-card-anchor) div[data-testid="stColumn"]:has(input),
        div[data-testid="stVerticalBlockBorderWrapper"]:has(.qr-plan-card-anchor) div[data-testid="stColumn"]:has([data-testid="stSelectbox"]) {{
          flex: 1 0 100% !important;
          min-width: 100% !important;
        }}
        /* Remove espaçadores vazios de desktop acima de GPS/Trocar/Encontrar no mobile */
        div[data-testid="stVerticalBlockBorderWrapper"]:has(.qr-plan-card-anchor) div[style*="height:1.62rem"] {{
          display: none !important;
        }}
        div[data-testid="stVerticalBlockBorderWrapper"]:has(.qr-plan-card-anchor) .stButton > button,
        div[data-testid="stVerticalBlockBorderWrapper"]:has(.qr-plan-card-anchor) [data-testid="stPopover"] > button {{
          font-size: 0.8rem !important;
          padding: 0.36rem 0.6rem !important;
          min-height: 2.65rem !important;
        }}

        /* Faixa de pílulas de contexto em 1 linha rolável sem poluir o topo do mapa */
        .qr-ctx-pill-row {{
          flex-wrap: nowrap !important;
          overflow-x: auto !important;
          justify-content: flex-start !important;
          -webkit-overflow-scrolling: touch;
          scrollbar-width: none;
          padding-bottom: 0.2rem;
          gap: 0.35rem !important;
        }}
        .qr-ctx-pill-row::-webkit-scrollbar {{
          display: none;
        }}
        .qr-ctx-pill {{
          font-size: 0.72rem !important;
          padding: 0.24rem 0.56rem !important;
        }}

        /* Nino mais compacto no mobile para não cobrir textos dos cartões */
        .nino-dock {{
          right: 10px !important;
          bottom: 58px !important;
        }}
        .nino-avatar-btn {{
          width: 56px !important;
          height: 56px !important;
        }}
        .nino-avatar-btn svg {{
          width: 44px !important;
          height: 40px !important;
        }}
      }}


      /* Popovers compactos (barra superior e filtros do mapa) */
      div[data-testid="stPopover"] > button {{
        border-radius: 999px !important;
        font-family: "Lexend", sans-serif !important;
        font-weight: 600 !important;
        font-size: 0.82rem !important;
        min-height: 2.25rem !important;
        padding: 0.3rem 0.8rem !important;
        border: 1.5px solid {palette["border"]} !important;
        background-color: {palette["surface_soft"]} !important;
        color: {palette["text"]} !important;
      }}
      div[data-testid="stPopover"] > button:hover {{
        border-color: {palette["accent"]} !important;
        background-color: {palette["accent_soft"]} !important;
      }}
      .qr-active-summary {{
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        gap: 0.4rem;
        font-size: 0.8rem;
        color: {palette["muted"]};
        padding: 0.35rem 0.1rem;
      }}
      .qr-summary-chip {{
        display: inline-flex;
        align-items: center;
        gap: 0.25rem;
        padding: 0.22rem 0.62rem;
        border-radius: 999px;
        background: {palette["accent_soft"]};
        color: {palette["accent"]};
        font-weight: 700;
        font-size: 0.76rem;
      }}

      /* Cartões de sugestões pré-mapeadas e check-ins ao vivo */
      .qr-suggestion-card {{
        background: {palette["surface"]};
        border: 1.5px dashed {palette["border"]};
        border-left: 5px solid {palette["accent"]};
        border-radius: 18px;
        padding: 0.92rem 1.05rem;
        margin-bottom: 0.6rem;
        box-shadow: {palette["shadow_sm"]};
      }}
      .qr-suggestion-card.overload {{
        border-left-color: {palette["warn"]};
      }}
      .qr-live-badge {{
        display: inline-flex;
        align-items: center;
        gap: 0.35rem;
        margin-top: 0.45rem;
        padding: 0.24rem 0.68rem;
        border-radius: 999px;
        font-size: 0.76rem;
        font-weight: 700;
        background: {palette["accent_soft"]};
        color: {palette["accent"]};
      }}
      .qr-live-badge.warn {{
        background: {palette["warn_soft"]};
        color: {palette["warn"]};
      }}
      .qr-checkin-card {{
        background: {palette["surface"]};
        border: 1.5px solid {palette["border"]};
        border-left: 5px solid {palette["accent"]};
        border-radius: 20px;
        padding: 0.95rem 1.1rem;
        margin: 0.7rem 0;
        box-shadow: {palette["shadow_sm"]};
      }}

      /* GoSkip-inspired calm spatial UI additions */
      .qr-layers-card {{
        background: {palette["surface"]};
        border: 1.5px solid {palette["border"]};
        border-radius: 16px;
        padding: 0.55rem 0.85rem;
        box-shadow: {palette["shadow_sm"]};
      }}
      .qr-pause-pill {{
        display: inline-flex;
        align-items: center;
        gap: 0.35rem;
        background: {palette["lavender_soft"]};
        color: {palette["lavender_text"]};
        border-radius: 999px;
        padding: 0.32rem 0.9rem;
        font-size: 0.8rem;
        font-weight: 700;
      }}
      .qr-report-btn-wrap .stButton > button,
      div[data-testid="stVerticalBlock"]:has(> .element-container .qr-report-anchor) .stButton > button {{
        background: {palette["warn"]} !important;
        color: #FFFFFF !important;
        border: none !important;
        border-radius: 999px !important;
        box-shadow: 0 6px 16px rgba(217, 119, 6, 0.28) !important;
        font-weight: 700 !important;
      }}
      div[data-testid="stVerticalBlock"]:has(> .element-container .qr-report-anchor) .stButton > button:hover {{
        filter: brightness(1.06);
      }}
      .nino-bubble {{
        max-width: min(330px, calc(100vw - 36px));
        background: {palette["surface"]};
        color: {palette["text"]};
        border: 1.5px solid {palette["border"]};
        border-radius: 22px;
        padding: 1rem 1.08rem;
        margin-bottom: 10px;
        box-shadow: 0 16px 38px rgba(15, 23, 42, 0.16);
      }}
      .nino-msg-box {{
        background: {palette["accent_soft"]};
        border: 1px solid {palette["border"]};
        border-radius: 14px;
        padding: 0.72rem 0.85rem;
        font-size: 0.86rem;
        line-height: 1.48;
        color: {palette["text"]};
        margin: 0.55rem 0 0.7rem 0;
      }}
      .nino-pause-link {{
        display: flex;
        align-items: center;
        justify-content: space-between;
        text-decoration: none !important;
        background: {palette["lavender_soft"]};
        color: {palette["lavender_text"]} !important;
        border: 1px solid {palette["border"]};
        border-radius: 14px;
        padding: 0.65rem 0.9rem;
        font-weight: 700;
        font-size: 0.86rem;
        margin-bottom: 0.55rem;
      }}
      .nino-pause-link:hover {{
        filter: brightness(0.97);
      }}
      .qr-modal-sec-lbl {{
        font-size: 0.84rem;
        font-weight: 700;
        color: {palette["text"]};
        margin: 0.55rem 0 0.2rem 0;
      }}

      /* ===== Mapa Full-Screen + Cartões Flutuantes (100% fiel à referência) ===== */
      iframe[title="streamlit_components_v1.html"] {{
        display: block !important;
      }}
      [data-testid="stMainBlockContainer"], section.main .block-container, .block-container {{
        padding-top: 4.3rem !important;
      }}

      /* Topbar fixa, colada nas bordas e enxuta (56px) */
      .st-key-qr_topbar {{
        position: fixed !important;
        top: 0 !important;
        left: 0 !important;
        right: 0 !important;
        z-index: 1000 !important;
        background: {palette["surface"]} !important;
        border-bottom: 1px solid {palette["border"]} !important;
        border-radius: 0 !important;
        padding: 0.32rem 1.15rem !important;
        margin: 0 !important;
        box-shadow: 0 2px 10px rgba(0, 0, 0, 0.08) !important;
      }}
      .st-key-qr_topbar .stButton > button {{
        min-height: 2.05rem !important;
        padding: 0.22rem 0.55rem !important;
        font-size: 0.8rem !important;
        font-weight: 600 !important;
        border-radius: 10px !important;
        border: 1px solid transparent !important;
        background: transparent !important;
        color: {palette["text"]} !important;
        box-shadow: none !important;
      }}
      .st-key-qr_topbar .stButton > button:hover {{
        background: {palette["surface_soft"]} !important;
      }}
      .st-key-qr_topbar .st-key-nav_pausa .stButton > button {{
        border: 1.5px solid {palette["border"]} !important;
        background: {palette["accent_soft"]} !important;
        color: {palette["accent"]} !important;
        border-radius: 999px !important;
        font-weight: 700 !important;
      }}
      .st-key-qr_topbar .st-key-nav_pausa button[kind="primary"],
      .st-key-qr_topbar .stButton > button[kind="primary"] {{
        background: {palette["accent"]} !important;
        color: {palette["on_accent"]} !important;
        border-color: {palette["accent"]} !important;
      }}
      .st-key-qr_topbar [data-testid="stPopover"] > button {{
        min-height: 2.05rem !important;
        padding: 0.2rem 0.5rem !important;
        border-radius: 10px !important;
        border: 1px solid {palette["border"]} !important;
        background: {palette["surface_soft"]} !important;
      }}

      /* Fundo: Mapa em tela cheia edge-to-edge */
      .st-key-qr_map_bg {{
        position: fixed !important;
        top: 54px !important;
        left: 0 !important;
        right: 0 !important;
        bottom: 0 !important;
        width: 100vw !important;
        height: calc(100vh - 54px) !important;
        z-index: 1 !important;
        margin: 0 !important;
        padding: 0 !important;
        overflow: hidden !important;
      }}
      .st-key-qr_map_bg iframe {{
        width: 100vw !important;
        height: calc(100vh - 54px) !important;
        border: none !important;
        border-radius: 0 !important;
        display: block !important;
      }}

      /* Painel Flutuante Esquerdo: Planejar Caminho Tranquilo */
      .st-key-qr_float_left {{
        position: fixed !important;
        top: 68px !important;
        left: 16px !important;
        width: min(372px, calc(100vw - 32px)) !important;
        max-height: calc(100vh - 84px) !important;
        overflow-y: auto !important;
        z-index: 500 !important;
        padding-bottom: 0.4rem !important;
        scrollbar-width: thin;
      }}
      .st-key-card_planejar_box,
      .st-key-card_route_drawer {{
        background: {palette["surface"]} !important;
        border: 1.5px solid {palette["border"]} !important;
        border-radius: 20px !important;
        padding: 0.85rem 0.95rem 0.9rem 0.95rem !important;
        box-shadow: 0 14px 36px rgba(0, 0, 0, 0.22) !important;
      }}
      .st-key-card_route_drawer {{
        padding: 0.35rem 0.55rem !important;
        margin-top: 0.45rem !important;
        border-radius: 16px !important;
      }}
      .qr-plan-title {{
        display: flex;
        align-items: center;
        gap: 0.45rem;
        font-size: 0.95rem;
        font-weight: 800;
        color: {palette["text"]};
        line-height: 1.2;
      }}
      .qr-plan-ico {{
        display: inline-flex;
        align-items: center;
        justify-content: center;
        width: 26px;
        height: 26px;
        border-radius: 50%;
        background: {palette["accent_soft"]};
        color: {palette["accent"]};
        font-size: 0.82rem;
        flex-shrink: 0;
      }}
      .st-key-card_planejar_box .stButton > button {{
        min-height: 2.05rem !important;
        padding: 0.24rem 0.52rem !important;
        font-size: 0.76rem !important;
        border-radius: 999px !important;
        white-space: nowrap !important;
      }}
      .st-key-card_planejar_box .st-key-plan_open_como .stButton > button {{
        background: transparent !important;
        border: none !important;
        box-shadow: none !important;
        color: {palette["muted"]} !important;
        font-size: 0.76rem !important;
        font-weight: 600 !important;
        padding: 0.1rem 0.2rem !important;
        min-height: 1.8rem !important;
        border-radius: 8px !important;
      }}
      .st-key-card_planejar_box .st-key-plan_open_como .stButton > button:hover {{
        color: {palette["accent"]} !important;
      }}
      .st-key-card_planejar_box .st-key-btn_swap_main .stButton > button {{
        min-height: 38px !important;
        height: 38px !important;
        padding: 0 !important;
        border-radius: 12px !important;
        border: 1.5px solid {palette["border"]} !important;
        background: {palette["surface"]} !important;
        color: {palette["accent"]} !important;
      }}
      .st-key-card_planejar_box .st-key-btn_find_route .stButton > button {{
        min-height: 2.65rem !important;
        border-radius: 14px !important;
        font-size: 0.9rem !important;
        font-weight: 700 !important;
        background: {palette["accent"]} !important;
        color: {palette["on_accent"]} !important;
        border: none !important;
        margin-top: 0.2rem !important;
        box-shadow: 0 8px 18px rgba(15, 118, 110, 0.24) !important;
      }}
      /* Checkboxes alinhados à direita (como nos cards da referência) */
      .st-key-card_planejar_box [data-testid="stCheckbox"] label,
      .st-key-qr_layers_box [data-testid="stCheckbox"] label {{
        width: 100% !important;
        display: flex !important;
        flex-direction: row-reverse !important;
        justify-content: space-between !important;
        align-items: center !important;
        gap: 0.5rem !important;
      }}

      /* Painel Flutuante Direito: Camadas do Mapa + Botão Âmbar Reportar */
      .st-key-qr_float_right {{
        position: fixed !important;
        top: 68px !important;
        right: 16px !important;
        width: 248px !important;
        z-index: 500 !important;
      }}
      .st-key-qr_layers_box {{
        background: {palette["surface"]} !important;
        border: 1.5px solid {palette["border"]} !important;
        border-radius: 18px !important;
        padding: 0.7rem 0.85rem 0.5rem 0.85rem !important;
        margin-bottom: 0.55rem !important;
        box-shadow: 0 12px 30px rgba(0, 0, 0, 0.2) !important;
      }}
      .st-key-qr_layers_box label {{
        font-size: 0.8rem !important;
      }}
      .st-key-qr_float_right .st-key-btn_open_report_modal .stButton > button,
      .st-key-btn_open_report_modal .stButton > button,
      .st-key-btn_report_fs .stButton > button {{
        background: {palette["warn"]} !important;
        color: #FFFFFF !important;
        border: none !important;
        border-radius: 999px !important;
        min-height: 2.45rem !important;
        padding: 0.35rem 0.9rem !important;
        font-size: 0.84rem !important;
        font-weight: 700 !important;
        box-shadow: 0 8px 20px rgba(217, 119, 6, 0.36) !important;
      }}
      .st-key-btn_open_report_modal button:hover,
      .st-key-btn_report_fs button:hover {{
        filter: brightness(1.06);
      }}


      /* ===== Topbar refinamentos (separador vertical + pílula 1x) ===== */
      .st-key-qr_topbar .st-key-nav_font .stButton > button {{
        background: {palette["surface_soft"]} !important;
        border: 1px solid {palette["border"]} !important;
        border-radius: 999px !important;
        font-weight: 700 !important;
      }}

      /* ===== Card Rotas Comparadas (fiel à referência) ===== */
      .st-key-card_route_pill_collapsed {{
        background: {palette["surface"]} !important;
        border: 1.5px solid {palette["border"]} !important;
        border-radius: 16px !important;
        padding: 0.25rem 0.35rem !important;
        margin-top: 0.45rem !important;
        box-shadow: 0 10px 26px rgba(0, 0, 0, 0.16) !important;
      }}
      .st-key-card_route_pill_collapsed .stButton > button {{
        background: transparent !important;
        border: none !important;
        color: {palette["accent"]} !important;
        font-weight: 700 !important;
        font-size: 0.82rem !important;
        min-height: 2.1rem !important;
      }}
      .st-key-card_route_drawer .st-key-btn_clear_cmp .stButton > button {{
        background: transparent !important;
        border: none !important;
        box-shadow: none !important;
        color: {palette["muted"]} !important;
        font-size: 0.78rem !important;
        font-weight: 600 !important;
        min-height: 1.8rem !important;
        padding: 0.1rem 0.25rem !important;
      }}
      .qr-cmp-box {{
        background: {palette["surface_soft"]};
        border: 1.5px solid {palette["border"]};
        border-radius: 16px;
        padding: 0.78rem 0.88rem;
        margin: 0.45rem 0;
      }}
      .qr-cmp-box.qr-cmp-active {{
        background: {palette["surface"]};
        border: 2px solid {palette["accent"]};
        box-shadow: 0 6px 18px rgba(15, 118, 110, 0.12);
      }}
      .qr-cmp-top {{
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 0.4rem;
        margin-bottom: 0.45rem;
      }}
      .qr-cmp-pill-calm {{
        display: inline-flex;
        align-items: center;
        gap: 0.3rem;
        background: {palette["accent"]};
        color: {palette["on_accent"]};
        border-radius: 999px;
        padding: 0.22rem 0.68rem;
        font-size: 0.74rem;
        font-weight: 700;
      }}
      .qr-cmp-pill-fast {{
        display: inline-flex;
        align-items: center;
        gap: 0.3rem;
        background: {palette["border"]};
        color: {palette["text"]};
        border-radius: 999px;
        padding: 0.22rem 0.68rem;
        font-size: 0.74rem;
        font-weight: 700;
      }}
      .qr-cmp-onmap {{
        font-size: 0.74rem;
        font-weight: 700;
        color: {palette["accent"]};
      }}
      .qr-cmp-meta {{
        display: flex;
        align-items: baseline;
        gap: 0.55rem;
        padding-bottom: 0.45rem;
        margin-bottom: 0.45rem;
        border-bottom: 1px solid {palette["border"]};
      }}
      .qr-cmp-time {{
        font-size: 1.08rem;
        font-weight: 800;
        color: {palette["text"]};
      }}
      .qr-cmp-dist {{
        font-size: 0.8rem;
        font-weight: 600;
        color: {palette["muted"]};
      }}
      .qr-cmp-bars {{
        display: flex;
        flex-direction: column;
        gap: 0.36rem;
      }}
      .qr-cmp-row {{
        display: grid;
        grid-template-columns: 1.35fr 1.25fr 2.4rem;
        align-items: center;
        gap: 0.45rem;
        font-size: 0.74rem;
      }}
      .qr-cmp-lbl {{
        color: {palette["muted"]};
        font-weight: 500;
      }}
      .qr-cmp-track {{
        width: 100%;
        height: 7px;
        border-radius: 999px;
        background: {palette["border"]};
        overflow: hidden;
      }}
      .qr-cmp-fill {{
        height: 100%;
        border-radius: 999px;
      }}
      .qr-cmp-val {{
        text-align: right;
        font-weight: 700;
        color: {palette["text"]};
      }}
      .qr-cmp-desc {{
        font-size: 0.76rem;
        line-height: 1.42;
        color: {palette["muted"]};
      }}
      .st-key-card_route_drawer .st-key-btn_toggle_map_route .stButton > button {{
        background: transparent !important;
        border: none !important;
        box-shadow: none !important;
        color: {palette["accent"]} !important;
        font-size: 0.78rem !important;
        font-weight: 700 !important;
        min-height: 2rem !important;
        padding: 0.2rem 0.3rem !important;
      }}

      /* ===== Modal Reportar Condição Agora: pílulas coloridas por categoria ===== */
      .st-key-modal_grp_crowd .stButton > button,
      .st-key-modal_grp_noise .stButton > button,
      .st-key-modal_grp_temp .stButton > button,
      .st-key-modal_grp_light .stButton > button {{
        border-radius: 14px !important;
        min-height: 2.55rem !important;
        font-size: 0.8rem !important;
        font-weight: 700 !important;
      }}
      .st-key-modal_grp_crowd .stButton > button[kind="primary"] {{
        background: #9333EA !important;
        border-color: #9333EA !important;
        color: #FFFFFF !important;
      }}
      .st-key-modal_grp_noise .stButton > button[kind="primary"] {{
        background: #2563EB !important;
        border-color: #2563EB !important;
        color: #FFFFFF !important;
      }}
      .st-key-modal_grp_temp .stButton > button[kind="primary"] {{
        background: #059669 !important;
        border-color: #059669 !important;
        color: #FFFFFF !important;
      }}
      .st-key-modal_grp_light .stButton > button[kind="primary"] {{
        background: #D97706 !important;
        border-color: #D97706 !important;
        color: #FFFFFF !important;
      }}
      .st-key-modal_ck_cancel .stButton > button {{
        background: transparent !important;
        border: none !important;
        box-shadow: none !important;
        color: {palette["muted"]} !important;
      }}

      /* Nino flutuante no canto inferior direito sobre o mapa */
      .nino-dock {{
        right: 18px !important;
        bottom: 18px !important;
        z-index: 600 !important;
      }}

      /* Fallback responsivo para celulares (<= 768px) */
      @media (max-width: 768px) {{
        .st-key-qr_topbar {{
          position: relative !important;
        }}
        [data-testid="stMainBlockContainer"], section.main .block-container, .block-container {{
          padding-top: 0.6rem !important;
        }}
        .st-key-qr_map_bg {{
          position: relative !important;
          top: auto !important;
          width: 100% !important;
          height: 52vh !important;
          margin-bottom: 0.75rem !important;
          border-radius: 16px !important;
        }}
        .st-key-qr_map_bg iframe {{
          width: 100% !important;
          height: 52vh !important;
        }}
        .st-key-qr_float_left,
        .st-key-qr_float_right {{
          position: relative !important;
          top: auto !important;
          left: auto !important;
          right: auto !important;
          width: 100% !important;
          max-height: none !important;
          margin-bottom: 0.75rem !important;
        }}
      }}
    </style>
    """
