"""Persistência leve estilo Dontpad para a conta ('Meu Céu') do QRota.

Permite entrar sem senha e sem cadastro escolhendo um nome só seu (ex.: 'ceu-da-bia'),
guardar espaços marcados (que geram sobrecarga e o motivo, ou que ajudam), filtros,
Gotinhas de Calma e anotações — e apagar tudo permanentemente quando quiser.
"""

from __future__ import annotations

import json
import os
import re
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

_SLUG_RE = re.compile(r"[^a-z0-9_-]+")
_DEFAULT_DIR = Path(__file__).resolve().parent.parent / "data" / "skies"

SKY_DECORATIONS = [
    ("nuvens", "☁️ Nuvens fofas", 0, "Sempre presentes no seu céu"),
    ("folhas", "🍃 Folhas ao vento", 20, "Desbloqueia com 20 gotinhas"),
    ("estrelas", "✨ Estrelas serenas", 45, "Desbloqueia com 45 gotinhas"),
    ("arco_iris", "🌈 Arco-íris pastel", 80, "Desbloqueia com 80 gotinhas"),
    ("vagalumes", "🌟 Vagalumes calmos", 120, "Desbloqueia com 120 gotinhas"),
]

OVERLOAD_REASONS: List[str] = [
    "🔊 Barulho forte / trânsito",
    "👥 Muita gente / aglomeração",
    "☀️ Luz ou sol muito intenso",
    "👃 Cheiro forte",
    "⏱️ Fila ou espera imprevisível",
    "🚧 Obra ou sirenes frequentes",
]

HELPFUL_REASONS: List[str] = [
    "🤫 Ambiente silencioso",
    "🌳 Boa sombra / arborizado",
    "🪑 Bancos para sentar",
    "❄️ Climatizado / fresco",
    "💧 Água ou banheiro acessível",
    "📚 Espaço calmo e previsível",
]


def sanitize_sky_slug(raw: str) -> str:
    """Normaliza o nome da conta estilo Dontpad evitando qualquer caractere inseguro."""
    cleaned = _SLUG_RE.sub("-", (raw or "").strip().lower()).strip("-_")
    return cleaned[:40]


def _sky_path(slug: str, base_dir: Optional[Path] = None) -> Path:
    root = base_dir or _DEFAULT_DIR
    root.mkdir(parents=True, exist_ok=True)
    return root / f"{slug}.json"


def sky_exists(raw_slug: str, base_dir: Optional[Path] = None) -> bool:
    """Retorna True se já existir um Céu salvo com esse nome."""
    slug = sanitize_sky_slug(raw_slug)
    if not slug:
        return False
    return _sky_path(slug, base_dir=base_dir).exists()


def create_marked_place(
    name: str,
    kind: str,
    reasons: List[str],
    note: str = "",
    lat: Optional[float] = None,
    lon: Optional[float] = None,
) -> Dict[str, Any]:
    """Cria um registro padronizado de espaço marcado (sobrecarga ou ajuda)."""
    norm_kind = "sobrecarga" if kind == "sobrecarga" else "ajuda"
    clean_reasons = [str(r).strip() for r in (reasons or []) if str(r).strip()]
    item: Dict[str, Any] = {
        "id": uuid.uuid4().hex[:10],
        "name": str(name).strip()[:120],
        "kind": norm_kind,
        "reasons": clean_reasons,
        "note": str(note or "").strip()[:280],
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    if lat is not None and lon is not None:
        item["lat"] = float(lat)
        item["lon"] = float(lon)
    return item


def load_sky(raw_slug: str, base_dir: Optional[Path] = None) -> Optional[Dict[str, Any]]:
    """Carrega um Céu salvo pelo nome; retorna None se não existir."""
    slug = sanitize_sky_slug(raw_slug)
    if not slug:
        return None
    path = _sky_path(slug, base_dir=base_dir)
    if not path.exists():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else None
    except Exception:
        return None


def save_sky(raw_slug: str, payload: Dict[str, Any], base_dir: Optional[Path] = None) -> Optional[str]:
    """Salva o estado da conta/Céu em JSON leve; retorna o slug sanitizado."""
    slug = sanitize_sky_slug(raw_slug)
    if not slug:
        return None
    path = _sky_path(slug, base_dir=base_dir)
    data = dict(payload)
    data["slug"] = slug
    data["updated_at"] = datetime.now(timezone.utc).isoformat()
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return slug


def delete_sky(raw_slug: str, base_dir: Optional[Path] = None) -> bool:
    """Apaga permanentemente o arquivo do Céu do usuário."""
    slug = sanitize_sky_slug(raw_slug)
    if not slug:
        return False
    path = _sky_path(slug, base_dir=base_dir)
    if path.exists():
        os.remove(path)
        return True
    return False
