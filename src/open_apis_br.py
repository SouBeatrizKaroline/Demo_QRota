"""Integração com APIs públicas abertas e gratuitas (nacionais e internacionais) sem API key.

Inclui:
- BrasilAPI (Feriados Nacionais e CEP v2 com coordenadas)
- IBGE (API de Serviço de Dados — Localidades)
- Open-Meteo Geocoding API (fallback internacional sem chave)
"""

from __future__ import annotations

import datetime as _dt
import json
import re
import urllib.parse
import urllib.request
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple

USER_AGENT = "QRotaSensoryNav/1.0 (https://github.com/SouBeatrizKaroline/Demo_QRota)"
_CEP_RE = re.compile(r"^\s*(\d{5})-?(\d{3})\s*$")


@dataclass(frozen=True)
class HolidayContext:
    """Contexto de feriado nacional brasileiro (BrasilAPI)."""

    is_holiday: bool
    name: str
    crowd_note: str
    crowd_modifier: float  # negativo = menos trânsito comercial; positivo = mais movimento lazer


def _get_json(url: str, timeout: int = 8) -> Any:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def parse_brazil_cep(query: str) -> Optional[str]:
    """Extrai um CEP brasileiro de 8 dígitos quando o usuário digita apenas o CEP."""
    m = _CEP_RE.match(query or "")
    if not m:
        return None
    return f"{m.group(1)}{m.group(2)}"


def geocode_brazil_cep(query: str) -> Tuple[Optional[Tuple[float, float, str]], Optional[str]]:
    """Resolve um CEP brasileiro via BrasilAPI v2 (sem API key).

    Retorna:
        ((lat, lon, label), None) se a BrasilAPI retornar coordenadas diretas;
        (None, endereco_formatado) se retornar apenas o endereço sem lat/lon;
        (None, None) se não for CEP ou se a consulta falhar.
    """
    cep = parse_brazil_cep(query)
    if not cep:
        return None, None
    try:
        data = _get_json(f"https://brasilapi.com.br/api/cep/v2/{cep}", timeout=7)
        if not isinstance(data, dict):
            return None, None
        parts = [
            data.get("street"),
            data.get("neighborhood"),
            data.get("city"),
            data.get("state"),
        ]
        addr = ", ".join(str(p).strip() for p in parts if p and str(p).strip()) or f"CEP {cep}"
        loc = data.get("location") or {}
        coords = loc.get("coordinates") or {}
        lat_s = coords.get("latitude")
        lon_s = coords.get("longitude")
        if lat_s is not None and lon_s is not None:
            return (float(lat_s), float(lon_s), addr), None
        return None, addr
    except Exception:
        return None, None


def geocode_open_meteo(query: str) -> Optional[Tuple[float, float, str]]:
    """Fallback internacional de geocodificação via Open-Meteo Geocoding API (sem API key)."""
    q = (query or "").strip()
    if len(q) < 2:
        return None
    # Usa a parte principal (cidade/bairro) para maximizar acerto na API de cidades
    first_chunk = q.split(",")[0].strip()
    try:
        enc = urllib.parse.urlencode({"name": first_chunk, "count": 1, "language": "pt", "format": "json"})
        data = _get_json(f"https://geocoding-api.open-meteo.com/v1/search?{enc}", timeout=7)
        results = data.get("results", []) if isinstance(data, dict) else []
        if not results:
            return None
        item = results[0]
        label = ", ".join(
            str(x)
            for x in (item.get("name"), item.get("admin1"), item.get("country"))
            if x
        )
        return float(item["latitude"]), float(item["longitude"]), label or q
    except Exception:
        return None


def fetch_brazil_holiday_context(target_date: Optional[_dt.date] = None) -> HolidayContext:
    """Consulta feriados nacionais na BrasilAPI para calibrar previsão de movimento urbano."""
    day = target_date or _dt.date.today()
    iso = day.isoformat()
    try:
        items = _get_json(f"https://brasilapi.com.br/api/feriados/v1/{day.year}", timeout=6)
        if isinstance(items, list):
            for entry in items:
                if str(entry.get("date", "")) == iso:
                    h_name = str(entry.get("name", "Feriado Nacional"))
                    return HolidayContext(
                        is_holiday=True,
                        name=h_name,
                        crowd_note=(
                            f"Feriado nacional ({h_name}): vias comerciais costumam ficar mais calmas, "
                            "mas parques e áreas de lazer podem ter mais movimento."
                        ),
                        crowd_modifier=-0.12,
                    )
    except Exception:
        pass
    return HolidayContext(
        is_holiday=False,
        name="",
        crowd_note="",
        crowd_modifier=0.0,
    )


def fetch_ibge_state_summary(uf_sigla: str) -> Optional[Dict[str, str]]:
    """Consulta metadados oficiais de uma UF na API de Localidades do IBGE (sem API key)."""
    uf = (uf_sigla or "").strip().upper()
    if len(uf) != 2 or not uf.isalpha():
        return None
    try:
        data = _get_json(f"https://servicodados.ibge.gov.br/api/v1/localidades/estados/{uf}", timeout=6)
        if isinstance(data, dict) and data.get("nome"):
            reg = (data.get("regiao") or {}).get("nome", "")
            return {
                "uf": str(data.get("sigla", uf)),
                "nome": str(data.get("nome", "")),
                "regiao": str(reg),
            }
    except Exception:
        return None
    return None
