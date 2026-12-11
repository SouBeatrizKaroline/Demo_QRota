"""Atmosfera sazonal, festividades sutis, estado emocional e mascote Nuvem Viva do QRota.

Conecta estação do ano (Hemisfério Sul), festividades brasileiras e de acessibilidade,
clima em tempo real, trânsito, perfil escolhido e nível de sobrecarga emocional para
adaptar suavemente os detalhes visuais do app e o formato/cor da nuvem flutuante.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
import html
from typing import Dict, Optional, Tuple

from .realtime_context import RealtimeWeather, RouteEvaluation, TrafficContext


@dataclass(frozen=True)
class SeasonInfo:
    key: str  # "verao" | "outono" | "inverno" | "primavera"
    name: str
    icon: str
    subtle_tint: str  # Cor pastel ultra-sutil para detalhes (filete, badge, aura)
    accent_blend: str
    note: str


@dataclass(frozen=True)
class FestivalInfo:
    key: str  # "nenhuma" | "natal" | "ano_novo" | "carnaval" | "abril_azul" | "sao_joao" | "setembro_amarelo"
    name: str
    icon: str
    subtle_tint: str
    sensory_tip: str
    badge_text: str


@dataclass(frozen=True)
class EmotionalStateInfo:
    key: str  # "calmo" | "cansado" | "sensivel" | "sobrecarga"
    label: str
    short_desc: str
    cloud_grad_start: str
    cloud_grad_end: str
    cloud_stroke: str
    cheek_color: str
    noise_bonus: int
    crowd_bonus: int
    glare_bonus: int
    breathing_seconds: float
    mascot_tone: str


@dataclass(frozen=True)
class CloudMascotState:
    shape: str  # "fofa" | "abafador" | "abrigo" | "solar" | "brisa" | "acolhimento"
    grad_start: str
    grad_end: str
    stroke: str
    cheek: str
    accessory: str  # "folha" | "fones" | "oculos" | "bussola" | "gotinhas" | "lua"
    seasonal_detail: str  # "sol" | "folha_outono" | "cachecol" | "flor" | "estrela_natal" | "bandeirinhas" | "infinito_azul"
    expression: str  # "serena" | "suave" | "respirando" | "atenta"
    mood_label: str
    breathing_seconds: float
    message: str


SEASONS: Dict[str, SeasonInfo] = {
    "verao": SeasonInfo(
        key="verao",
        name="Verão",
        icon="☀️",
        subtle_tint="#F7EFE0",
        accent_blend="#C98A3A",
        note="Dias mais claros e quentes — priorizamos sombra e hidratação.",
    ),
    "outono": SeasonInfo(
        key="outono",
        name="Outono",
        icon="🍂",
        subtle_tint="#F5EDE6",
        accent_blend="#B6734E",
        note="Luz mais amena e brisa leve — ótimo ritmo para caminhar com calma.",
    ),
    "inverno": SeasonInfo(
        key="inverno",
        name="Inverno",
        icon="❄️",
        subtle_tint="#EAF1F6",
        accent_blend="#5C85A6",
        note="Ar mais fresco e luz suave — atenção a chuvas rápidas e vento.",
    ),
    "primavera": SeasonInfo(
        key="primavera",
        name="Primavera",
        icon="🌸",
        subtle_tint="#F5EDF2",
        accent_blend="#B06E8B",
        note="Estação de áreas verdes e praças agradáveis para pequenas pausas.",
    ),
}

FESTIVALS: Dict[str, FestivalInfo] = {
    "nenhuma": FestivalInfo(
        key="nenhuma",
        name="Sem festividade ativa",
        icon="🌿",
        subtle_tint="",
        sensory_tip="",
        badge_text="",
    ),
    "natal": FestivalInfo(
        key="natal",
        name="Clima de Natal",
        icon="✨",
        subtle_tint="#F6EFE2",
        sensory_tip="Dezembro costuma ter ruas comerciais mais cheias e luzes fortes; priorizamos trechos mais tranquilos.",
        badge_text="✨ Fim de ano tranquilo",
    ),
    "ano_novo": FestivalInfo(
        key="ano_novo",
        name="Virada de Ano",
        icon="🌟",
        subtle_tint="#EEF2F8",
        sensory_tip="Período com mais movimento e possíveis fogos; o modo silêncio e os fones podem ajudar.",
        badge_text="🌟 Virada serena",
    ),
    "carnaval": FestivalInfo(
        key="carnaval",
        name="Período de Carnaval",
        icon="🎭",
        subtle_tint="#F3EEF8",
        sensory_tip="Blocos e música alta podem se concentrar no centro e avenidas; damos preferência a ruas internas.",
        badge_text="🎭 Cuidado extra com som",
    ),
    "abril_azul": FestivalInfo(
        key="abril_azul",
        name="Abril Azul",
        icon="💙",
        subtle_tint="#EAF2FA",
        sensory_tip="Mês de conscientização e respeito às pessoas autistas: a cidade fica melhor quando é previsível e acolhedora.",
        badge_text="💙 Abril Azul • Respeito e calma",
    ),
    "sao_joao": FestivalInfo(
        key="sao_joao",
        name="Festas Juninas",
        icon="🎏",
        subtle_tint="#F8EFE4",
        sensory_tip="Época de arraiais, forró e fogos em praças; vale atenção redobrada ao som no fim da tarde.",
        badge_text="🎏 São João tranquilo",
    ),
    "setembro_amarelo": FestivalInfo(
        key="setembro_amarelo",
        name="Setembro Amarelo",
        icon="💛",
        subtle_tint="#F8F5E6",
        sensory_tip="Vá no seu tempo. Fazer pausas e cuidar do seu ritmo também faz parte do caminho.",
        badge_text="💛 Cuidado e acolhimento",
    ),
}

EMOTIONAL_STATES: Dict[str, EmotionalStateInfo] = {
    "calmo": EmotionalStateInfo(
        key="calmo",
        label="😌 Calmo(a)",
        short_desc="Energia boa e confortável para caminhar no seu ritmo.",
        cloud_grad_start="#EAF6F0",
        cloud_grad_end="#D1EAE0",
        cloud_stroke="#1A5E4E",
        cheek_color="#F0A8A0",
        noise_bonus=0,
        crowd_bonus=0,
        glare_bonus=0,
        breathing_seconds=4.8,
        mascot_tone="sereno",
    ),
    "cansado": EmotionalStateInfo(
        key="cansado",
        label="🌤️ Um pouco cansado(a)",
        short_desc="Prefere menos esforço visual e um trajeto mais direto e macio.",
        cloud_grad_start="#EFEBF7",
        cloud_grad_end="#DCD5EC",
        cloud_stroke="#685D8A",
        cheek_color="#E7B3B8",
        noise_bonus=1,
        crowd_bonus=1,
        glare_bonus=1,
        breathing_seconds=5.4,
        mascot_tone="gentil",
    ),
    "sensivel": EmotionalStateInfo(
        key="sensivel",
        label="🫧 Sensível ao ambiente",
        short_desc="Sons, luzes ou multidões incomodam mais agora — reforçamos a calma.",
        cloud_grad_start="#E6F0FA",
        cloud_grad_end="#CDE0F5",
        cloud_stroke="#3E6B94",
        cheek_color="#D9A8C7",
        noise_bonus=2,
        crowd_bonus=2,
        glare_bonus=2,
        breathing_seconds=6.0,
        mascot_tone="protetor",
    ),
    "sobrecarga": EmotionalStateInfo(
        key="sobrecarga",
        label="🫂 Precisando de calma",
        short_desc="Sobrecarga alta: priorizamos silêncio máximo, menos estímulos e respiração guiada.",
        cloud_grad_start="#E4EFEA",
        cloud_grad_end="#C9DFD6",
        cloud_stroke="#2B6459",
        cheek_color="#E5B4A8",
        noise_bonus=3,
        crowd_bonus=3,
        glare_bonus=2,
        breathing_seconds=8.0,
        mascot_tone="acolhedor",
    ),
}


def detect_southern_season(today: Optional[date] = None) -> SeasonInfo:
    """Identifica a estação do ano no Brasil (Hemisfério Sul)."""
    d = today or date.today()
    md = (d.month, d.day)
    if md >= (12, 21) or md <= (3, 20):
        return SEASONS["verao"]
    if (3, 21) <= md <= (6, 20):
        return SEASONS["outono"]
    if (6, 21) <= md <= (9, 22):
        return SEASONS["inverno"]
    return SEASONS["primavera"]


def detect_festival(today: Optional[date] = None) -> FestivalInfo:
    """Identifica festividades ou campanhas sutis relevantes no calendário brasileiro."""
    d = today or date.today()
    md = (d.month, d.day)
    if (12, 10) <= md <= (12, 26):
        return FESTIVALS["natal"]
    if md >= (12, 27) or md <= (1, 3):
        return FESTIVALS["ano_novo"]
    if (2, 10) <= md <= (3, 5):
        return FESTIVALS["carnaval"]
    if d.month == 4:
        return FESTIVALS["abril_azul"]
    if (6, 12) <= md <= (6, 30):
        return FESTIVALS["sao_joao"]
    if (9, 1) <= md <= (9, 30):
        return FESTIVALS["setembro_amarelo"]
    return FESTIVALS["nenhuma"]


def resolve_atmosphere(
    season_override: str = "auto",
    festival_override: str = "auto",
    today: Optional[date] = None,
) -> Tuple[SeasonInfo, FestivalInfo]:
    """Resolve estação e festividade respeitando modo automático ou demonstração manual."""
    season = detect_southern_season(today) if season_override == "auto" else SEASONS.get(season_override, detect_southern_season(today))
    festival = detect_festival(today) if festival_override == "auto" else FESTIVALS.get(festival_override, FESTIVALS["nenhuma"])
    return season, festival


def build_cloud_mascot_state(
    profile_name: str,
    emotion_key: str,
    weather: RealtimeWeather,
    traffic: TrafficContext,
    chosen: RouteEvaluation,
    season: SeasonInfo,
    festival: FestivalInfo,
    refuges_count: int,
) -> CloudMascotState:
    """Conecta perfil, emoção/sobrecarga, clima, trânsito, estação e festividade na Nuvem Viva."""
    emo = EMOTIONAL_STATES.get(emotion_key, EMOTIONAL_STATES["calmo"])
    is_raining = weather.precipitation_mm >= 0.2 or weather.weather_code in (51, 53, 55, 61, 63, 65, 80, 81, 82, 95, 96, 99)
    strong_sun = weather.is_day and (weather.uv_index >= 6.0 or weather.feels_like_c >= 30.0)

    # 1. Formato da nuvem responde ao estado emocional e ao perfil escolhido
    if emotion_key == "sobrecarga":
        shape = "acolhimento"
    elif profile_name == "Mais silêncio":
        shape = "abafador"
    elif profile_name == "Menos multidão":
        shape = "abrigo"
    elif profile_name in ("Menos sol e luz", "Mais sombra"):
        shape = "solar"
    elif profile_name == "Chegar mais rápido":
        shape = "brisa"
    else:
        shape = "fofa"

    # 2. Acessório principal responde aos acontecimentos em tempo real + perfil
    if emotion_key in ("sensivel", "sobrecarga") or profile_name == "Mais silêncio" or traffic.level == "intenso":
        accessory = "fones"
    elif is_raining:
        accessory = "gotinhas"
    elif not weather.is_day:
        accessory = "lua"
    elif profile_name in ("Menos sol e luz", "Mais sombra") or strong_sun:
        accessory = "oculos"
    elif profile_name == "Menos multidão":
        accessory = "bussola"
    else:
        accessory = "folha"

    # 3. Cor sutil mescla emoção + clima + conforto da rota (sempre pastel e calmo)
    grad_start, grad_end, stroke = emo.cloud_grad_start, emo.cloud_grad_end, emo.cloud_stroke
    if emotion_key == "calmo":
        if is_raining:
            grad_start, grad_end, stroke = "#E3EEF8", "#C5DCF2", "#3B6B92"
        elif not weather.is_day:
            grad_start, grad_end, stroke = "#E5E8F6", "#CBD2EE", "#4C5A8A"
        elif strong_sun:
            grad_start, grad_end, stroke = "#F9F2E2", "#EFE0BE", "#9A6B2F"
        elif chosen.comfort_score < 50:
            grad_start, grad_end, stroke = "#F6ECE4", "#EAD5C5", "#9B6240"

    # 4. Detalhe sutil de estação ou festividade
    if festival.key == "natal":
        seasonal_detail = "estrela_natal"
    elif festival.key == "sao_joao":
        seasonal_detail = "bandeirinhas"
    elif festival.key == "abril_azul":
        seasonal_detail = "infinito_azul"
    elif season.key == "inverno":
        seasonal_detail = "cachecol"
    elif season.key == "outono":
        seasonal_detail = "folha_outono"
    elif season.key == "primavera":
        seasonal_detail = "flor"
    else:
        seasonal_detail = "sol"

    # 5. Expressão facial serena
    if emotion_key == "sobrecarga":
        expression = "respirando"
    elif emotion_key == "cansado":
        expression = "suave"
    elif traffic.level == "intenso" or is_raining:
        expression = "atenta"
    else:
        expression = "serena"

    # 6. Fala acolhedora em linguagem simples conectando tudo
    if emotion_key == "sobrecarga":
        msg = (
            f"Oi, eu sou o Nino ☁️ Respire comigo bem devagar. Escolhi o {chosen.candidate.name} "
            f"({chosen.duration_text}) buscando o máximo de silêncio. Se quiser, abra a aba Pausas agora."
        )
    elif emotion_key == "sensivel":
        msg = (
            f"Oi, sou o Nino ☁️ Coloquei meus fones para te acompanhar! O {chosen.candidate.name} "
            f"desvia de trechos agitados agora ({weather.temperature_c:.0f}°C, {traffic.label.lower()})."
        )
    elif is_raining:
        msg = (
            f"Oi, sou o Nino ☁️ Está chovendo ({weather.temperature_c:.0f}°C). "
            f"O {chosen.candidate.name} evita avenidas onde o trânsito fica mais barulhento."
        )
    elif strong_sun:
        msg = (
            f"Oi, sou o Nino ☁️ Sol forte agora (UV {weather.uv_index:.0f}), por isso estou de óculos suaves! "
            f"Priorizei um caminho com menos claridade. Leve água e vá no seu tempo."
        )
    elif festival.key != "nenhuma" and festival.sensory_tip:
        msg = (
            f"Oi, sou o Nino ☁️ {festival.name}: {festival.sensory_tip} "
            f"Separei o {chosen.candidate.name} ({chosen.duration_text}) para você."
        )
    elif refuges_count > 0:
        msg = (
            f"Oi, sou o Nino ☁️ No {season.name.lower()}, separei o {chosen.candidate.name} ({chosen.duration_text}) "
            f"com {refuges_count} pontos de descanso por perto. Bom caminho!"
        )
    else:
        msg = (
            f"Oi, sou o Nino ☁️ O {chosen.candidate.name} ({chosen.duration_text}) está bem equilibrado agora. "
            f"Você pode conferir cada rua com calma na aba Passo a passo."
        )

    mood_label = f"Nino • {emo.label.split(' ', 1)[-1]} • {season.name}"
    return CloudMascotState(
        shape=shape,
        grad_start=grad_start,
        grad_end=grad_end,
        stroke=stroke,
        cheek=emo.cheek_color,
        accessory=accessory,
        seasonal_detail=seasonal_detail,
        expression=expression,
        mood_label=mood_label,
        breathing_seconds=emo.breathing_seconds,
        message=msg,
    )


def render_cloud_mascot_svg(state: CloudMascotState, size: int = 66, show_aura: bool = False, animated: bool = True) -> str:
    """Desenha o SVG da Nuvem Viva adaptando formato, cor sutil, acessórios e detalhes sazonais."""
    # Formatos distintos da nuvem conforme perfil/emoção
    if state.shape == "brisa":
        body_path = (
            "M18 54 C11 54 7 49 9 43 C10 38 15 35 20 35 C23 26 32 21 43 22 "
            "C53 23 61 29 63 37 C69 38 73 43 72 48 C71 52 67 54 61 54 Z"
        )
    elif state.shape == "abrigo":
        body_path = (
            "M17 56 C10 56 6 50 7 42 C8 35 14 30 21 30 C24 20 33 15 43 16 "
            "C53 17 61 23 63 32 C69 33 74 39 73 46 C72 52 67 56 60 56 Z"
        )
    elif state.shape == "acolhimento":
        body_path = (
            "M20 56 C12 56 8 50 9 43 C10 37 14 33 20 32 C23 23 32 18 41 19 "
            "C51 19 59 25 61 33 C67 34 71 39 70 46 C69 52 64 56 57 56 Z"
        )
    else:
        body_path = (
            "M18 55 C11 55 7 50 8 44 C9 38 14 34 20 34 C22 25 30 19 40 20 "
            "C49 20 56 26 59 33 C65 33 71 38 71 45 C71 51 66 55 59 55 Z"
        )

    # Expressões faciais
    if state.expression == "respirando":
        face_svg = (
            f'<path d="M29 40 Q32.5 37 36 40" stroke="{state.stroke}" stroke-width="2.2" stroke-linecap="round" fill="none"/>'
            f'<path d="M44 40 Q47.5 37 51 40" stroke="{state.stroke}" stroke-width="2.2" stroke-linecap="round" fill="none"/>'
            f'<circle cx="40" cy="46.5" r="2.2" fill="{state.stroke}" opacity="0.65"/>'
        )
    elif state.expression == "suave":
        face_svg = (
            f'<path d="M29 40 Q32.5 42.5 36 40" stroke="{state.stroke}" stroke-width="2.2" stroke-linecap="round" fill="none"/>'
            f'<path d="M44 40 Q47.5 42.5 51 40" stroke="{state.stroke}" stroke-width="2.2" stroke-linecap="round" fill="none"/>'
            f'<path d="M36 46 Q40 48.2 44 46" stroke="{state.stroke}" stroke-width="2.1" stroke-linecap="round" fill="none"/>'
        )
    else:
        face_svg = (
            f'<circle cx="32.5" cy="40" r="2.6" fill="{state.stroke}"/>'
            f'<circle cx="47.5" cy="40" r="2.6" fill="{state.stroke}"/>'
            f'<circle cx="33.4" cy="39.1" r="0.9" fill="#FFFFFF"/>'
            f'<circle cx="48.4" cy="39.1" r="0.9" fill="#FFFFFF"/>'
            f'<path d="M35.5 45.8 Q40 49.2 44.5 45.8" stroke="{state.stroke}" stroke-width="2.2" stroke-linecap="round" fill="none"/>'
        )

    # Acessório principal (perfil + clima + trânsito)
    acc_svg = ""
    if state.accessory == "fones":
        acc_svg = (
            f'<path d="M16 39 C16 17 64 17 64 39" stroke="{state.stroke}" stroke-width="3.2" fill="none" stroke-linecap="round"/>'
            f'<rect x="10.5" y="34" width="7.5" height="13.5" rx="3.8" fill="{state.stroke}"/>'
            f'<rect x="62" y="34" width="7.5" height="13.5" rx="3.8" fill="{state.stroke}"/>'
        )
    elif state.accessory == "oculos":
        acc_svg = (
            f'<rect x="25.5" y="36.2" width="12.5" height="7.4" rx="3.5" fill="{state.stroke}" opacity="0.82"/>'
            f'<rect x="42" y="36.2" width="12.5" height="7.4" rx="3.5" fill="{state.stroke}" opacity="0.82"/>'
            f'<line x1="38" y1="39.5" x2="42" y2="39.5" stroke="{state.stroke}" stroke-width="2.1"/>'
        )
    elif state.accessory == "gotinhas":
        acc_svg = (
            '<path d="M28 60 C28 60 25 65 28 66.5 C31 65 28 60 28 60 Z" fill="#60A5FA" opacity="0.85"/>'
            '<path d="M40 61 C40 61 37 66 40 67.5 C43 66 40 61 40 61 Z" fill="#60A5FA" opacity="0.85"/>'
            '<path d="M52 60 C52 60 49 65 52 66.5 C55 65 52 60 52 60 Z" fill="#60A5FA" opacity="0.85"/>'
        )
    elif state.accessory == "lua":
        acc_svg = '<path d="M62 15 A7 7 0 1 0 70 24 A5.5 5.5 0 1 1 62 15 Z" fill="#EAB308" opacity="0.85"/>'
    elif state.accessory == "bussola":
        acc_svg = (
            f'<circle cx="62" cy="54" r="6.5" fill="#FFFFFF" stroke="{state.stroke}" stroke-width="1.8"/>'
            f'<polygon points="62,49.5 64,54 62,58.5 60,54" fill="{state.stroke}"/>'
        )
    else:
        # Folhinha de eucalipto no topo direito (identidade Nino oficial)
        acc_svg = (
            '<path d="M53 23 C54 14 63 12 66 18 C62 24 56 25 53 23 Z" fill="#5FA387" stroke="#1A5E4E" stroke-width="1.3" stroke-linejoin="round"/>'
            '<path d="M53 23 Q58 19 63 17" stroke="#1A5E4E" stroke-width="1.1" stroke-linecap="round" fill="none"/>'
        )

    # Detalhe sutil sazonal ou festivo (nunca gritante ou piscante)
    detail_svg = ""
    if state.seasonal_detail == "estrela_natal":
        detail_svg = '<path d="M61 14 L62.6 18.2 L67 19.5 L62.6 20.8 L61 25 L59.4 20.8 L55 19.5 L59.4 18.2 Z" fill="#D4A44C" opacity="0.88"/>'
    elif state.seasonal_detail == "bandeirinhas":
        detail_svg = (
            '<path d="M18 14 Q40 19 62 14" stroke="#B68B6B" stroke-width="1.2" fill="none"/>'
            '<polygon points="24,15 29,16 26.5,20.5" fill="#E39B7E" opacity="0.85"/>'
            '<polygon points="37,16.8 42,16.8 39.5,21.5" fill="#7AB3A4" opacity="0.85"/>'
            '<polygon points="50,16 55,15 52.5,20.5" fill="#E2C07A" opacity="0.85"/>'
        )
    elif state.seasonal_detail == "infinito_azul":
        detail_svg = '<path d="M55 19 C55 16.5 59 16.5 61 19 C63 21.5 67 21.5 67 19 C67 16.5 63 16.5 61 19 C59 21.5 55 21.5 55 19 Z" stroke="#4F83B8" stroke-width="2" fill="none"/>'
    elif state.seasonal_detail == "cachecol":
        detail_svg = '<rect x="27" y="51.5" width="26" height="4.8" rx="2.4" fill="#84A9C0" opacity="0.82"/>'
    elif state.seasonal_detail == "folha_outono":
        detail_svg = '<path d="M58 22 C60 17 66 17 67 22 C63 24 60 23.5 58 22 Z" fill="#C98A5B" opacity="0.85"/>'
    elif state.seasonal_detail == "flor":
        detail_svg = (
            '<circle cx="58" cy="21" r="2.6" fill="#E8B4C8" opacity="0.88"/>'
            '<circle cx="62.5" cy="21" r="2.6" fill="#E8B4C8" opacity="0.88"/>'
            '<circle cx="60.2" cy="18.2" r="2.6" fill="#E8B4C8" opacity="0.88"/>'
            '<circle cx="60.2" cy="21" r="1.5" fill="#E7C26B"/>'
        )
    else:
        detail_svg = '<circle cx="61" cy="20" r="4.5" fill="#F2CF7E" opacity="0.72"/>'

    grad_id = f"ninoCloudGrad_{abs(hash((state.grad_start, state.grad_end, size))) % 100000}"
    aura_cls = ' class="nino-svg-aura"' if animated else ""
    body_cls = ' class="nino-svg-body"' if animated else ""
    face_cls = ' class="nino-svg-face"' if animated else ""
    acc_cls = ' class="nino-svg-acc"' if animated else ""

    svg_style = (
        "<style>"
        ".nino-svg-body{transform-origin:40px 44px;animation:ninoSvgBreath 4.6s ease-in-out infinite;}"
        ".nino-svg-face{transform-origin:40px 41px;animation:ninoSvgBlink 5.2s ease-in-out infinite;}"
        ".nino-svg-acc{transform-origin:56px 22px;animation:ninoSvgSway 4.2s ease-in-out infinite;}"
        ".nino-svg-aura{transform-origin:40px 39px;animation:ninoSvgAura 4.6s ease-in-out infinite;}"
        "@keyframes ninoSvgBreath{0%,100%{transform:scale(1,1);}50%{transform:scale(1.03,0.985) translateY(-0.8px);}}"
        "@keyframes ninoSvgBlink{0%,92%,100%{transform:scaleY(1);}96%{transform:scaleY(0.14);}}"
        "@keyframes ninoSvgSway{0%,100%{transform:rotate(0deg);}50%{transform:rotate(4deg);}}"
        "@keyframes ninoSvgAura{0%,100%{transform:scale(0.95);opacity:0.55;}50%{transform:scale(1.06);opacity:0.9;}}"
        "@media (prefers-reduced-motion:reduce){.nino-svg-body,.nino-svg-face,.nino-svg-acc,.nino-svg-aura{animation:none!important;}}"
        "</style>"
        if animated
        else ""
    )

    aura_svg = (
        f'<g{aura_cls}>'
        '<circle cx="40" cy="39" r="35" fill="none" stroke="#DCE6DD" stroke-width="2.5" opacity="0.75"/>'
        '<circle cx="40" cy="39" r="29" fill="#E8F1EB" opacity="0.55"/>'
        '</g>'
        if show_aura
        else ""
    )
    return (
        f'<svg viewBox="0 0 80 72" width="{size}" height="{int(size * 0.9)}" role="img" '
        f'aria-label="{html.escape(state.mood_label)}">'
        f'{svg_style}'
        '<defs>'
        f'<linearGradient id="{grad_id}" x1="0" y1="0" x2="0" y2="1">'
        f'<stop offset="0%" stop-color="#FFFFFF"/>'
        f'<stop offset="52%" stop-color="{state.grad_start}"/>'
        f'<stop offset="100%" stop-color="{state.grad_end}"/>'
        '</linearGradient>'
        '</defs>'
        f'{aura_svg}'
        f'<g{body_cls}>'
        f'{detail_svg}'
        f'<path d="{body_path}" fill="url(#{grad_id})" stroke="{state.stroke}" stroke-width="2.2" stroke-linejoin="round"/>'
        f'<ellipse cx="26.5" cy="44.2" rx="3.5" ry="2.1" fill="{state.cheek}" opacity="0.52"/>'
        f'<ellipse cx="53.5" cy="44.2" rx="3.5" ry="2.1" fill="{state.cheek}" opacity="0.52"/>'
        f'<g{face_cls}>{face_svg}</g>'
        f'<g{acc_cls}>{acc_svg}</g>'
        '</g>'
        '</svg>'
    )


@dataclass(frozen=True)
class CalmBadge:
    key: str
    icon: str
    title: str
    description: str
    unlocked: bool


@dataclass(frozen=True)
class CalmJourneySummary:
    drops: int
    level_name: str
    next_level_name: str
    progress_pct: int
    badges: Tuple[CalmBadge, ...]
    unlocked_count: int
    gentle_note: str


def build_pre_walk_checklist(weather: RealtimeWeather) -> Tuple[Tuple[str, str], ...]:
    """Gera itens curtos e úteis de preparo antes de sair, adaptados ao clima real."""
    items = [
        ("chk_audio", "🎧 Fone ou abafador separado"),
        ("chk_water", "💧 Garrafinha de água na bolsa"),
    ]
    if weather.precipitation_mm >= 0.2:
        items.append(("chk_weather", "☂️ Guarda-chuva ou capa leve"))
    elif weather.is_day and weather.uv_index >= 5.5:
        items.append(("chk_weather", "🕶️ Óculos escuros ou boné para o sol"))
    else:
        items.append(("chk_weather", "🧥 Roupa confortável para o clima"))
    items.append(("chk_pause", "🌿 Já olhei os pontos de pausa do trajeto"))
    return tuple(items)


def compute_calm_journey(
    walks_logged: int,
    pauses_logged: int,
    checklist_done: int,
    checklist_total: int,
    emotion_checked: bool,
    routes_compared: bool,
) -> CalmJourneySummary:
    """Gamificação gentil (sem pressão ou punição): celebra preparo, pausas e autocuidado."""
    drops = (
        10
        + walks_logged * 25
        + pauses_logged * 15
        + checklist_done * 5
        + (10 if emotion_checked else 0)
        + (10 if routes_compared else 0)
    )

    levels = [
        (0, "Brisa Leve", "Nuvem Serena", 45),
        (45, "Nuvem Serena", "Céu de Calma", 95),
        (95, "Céu de Calma", "Guardião do Silêncio", 160),
        (160, "Guardião do Silêncio", "Sintonia Plena", 240),
    ]
    level_name, next_name, progress_pct = "Brisa Leve", "Nuvem Serena", 20
    for low, name, nxt, high in levels:
        if drops >= low:
            level_name = name
            next_name = nxt
            span = max(1, high - low)
            progress_pct = min(100, int(round(((drops - low) / span) * 100)))

    badges = (
        CalmBadge(
            key="primeiro_passo",
            icon="🌱",
            title="Primeiro passo calmo",
            description="Planejou um trajeto priorizando seu conforto.",
            unlocked=True,
        ),
        CalmBadge(
            key="saida_previsivel",
            icon="🎒",
            title="Saída previsível",
            description="Completou a lista de preparo antes de sair.",
            unlocked=checklist_total > 0 and checklist_done >= checklist_total,
        ),
        CalmBadge(
            key="guardiao_pausa",
            icon="🫁",
            title="Guardião da pausa",
            description="Separou um momento para respirar com calma.",
            unlocked=pauses_logged >= 1,
        ),
        CalmBadge(
            key="sintonia_nino",
            icon="☁️",
            title="Sintonia com o Nino",
            description="Marcou como está se sentindo para adaptar o app.",
            unlocked=emotion_checked,
        ),
        CalmBadge(
            key="caminhada_registrada",
            icon="🧭",
            title="Caminho no seu ritmo",
            description="Registrou uma caminhada ou comparou alternativas no mapa.",
            unlocked=walks_logged >= 1 or routes_compared,
        ),
    )
    unlocked_count = sum(1 for b in badges if b.unlocked)

    if unlocked_count >= 4:
        gentle_note = "Você está cuidando muito bem do seu ritmo hoje. Siga sem pressa!"
    elif pauses_logged >= 1:
        gentle_note = "Fazer pausas conta pontos de cuidado aqui — ótimo trabalho."
    elif checklist_done > 0:
        gentle_note = "Preparar pequenos detalhes antes de sair deixa o trajeto muito mais leve."
    else:
        gentle_note = "Cada pequeno cuidado soma Gotinhas de Calma com o Nino, no seu tempo."

    return CalmJourneySummary(
        drops=drops,
        level_name=level_name,
        next_level_name=next_name,
        progress_pct=progress_pct,
        badges=badges,
        unlocked_count=unlocked_count,
        gentle_note=gentle_note,
    )
