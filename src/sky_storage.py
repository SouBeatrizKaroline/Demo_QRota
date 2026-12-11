"""Persistência leve estilo Dontpad para 'Meu Céu' do QRota (sem login, com exclusão total).

Permite que cada pessoa escolha um nome/código para o seu Céu (ex.: 'ceu-da-bia'),
salve suas Gotinhas de Calma, selos, anotações e decorações do céu, e apague tudo
permanentemente a qualquer momento com 1 clique.
"""

from __future__ import annotations

import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Optional

_SLUG_RE = re.compile(r"[^a-z0-9_-]+")
_DEFAULT_DIR = Path(__file__).resolve().parent.parent / "data" / "skies"

SKY_DECORATIONS = [
    ("nuvens", "☁️ Nuvens fofas", 0, "Sempre presentes no seu céu"),
    ("folhas", "🍃 Folhas ao vento", 20, "Desbloqueia com 20 gotinhas"),
    ("estrelas", "✨ Estrelas serenas", 45, "Desbloqueia com 45 gotinhas"),
    ("arco_iris", "🌈 Arco-íris pastel", 80, "Desbloqueia com 80 gotinhas"),
    ("vagalumes", "🌟 Vagalumes calmos", 120, "Desbloqueia com 120 gotinhas"),
]


def sanitize_sky_slug(raw: str) -> str:
    """Normaliza o nome do Céu estilo Dontpad evitando qualquer caractere inseguro."""
    cleaned = _SLUG_RE.sub("-", (raw or "").strip().lower()).strip("-_")
    return cleaned[:40]


def _sky_path(slug: str, base_dir: Optional[Path] = None) -> Path:
    root = base_dir or _DEFAULT_DIR
    root.mkdir(parents=True, exist_ok=True)
    return root / f"{slug}.json"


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
    """Salva o estado do Céu em JSON leve; retorna o slug sanitizado."""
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
