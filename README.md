# QRota

Motor de roteamento urbano real com protecao sensorial baseado em **IBM Qiskit (QAOA / QUBO)** conectado diretamente a **APIs publicas abertas** (OpenStreetMap, Nominatim, OSRM e Overpass API).

## APIs Publicas Integradas (Sem Chave Paga)
- **Nominatim (OpenStreetMap):** geocodificacao real de enderecos digitados pelo usuario.
- **OSRM (`router.project-osrm.org`):** calculo real de rotas alternativas a pe com geometria GeoJSON e etapas de ruas.
- **Overpass API (OpenStreetMap):** localizacao real de parques, jardins e bibliotecas (refugios calmos) ao longo do trajeto.
- **Leaflet + OpenStreetMap Tiles:** mapa interativo real com comparacao visual entre a rota mais calma (QAOA) e alternativas de maior estimulo.

## Estrutura do Repositorio

```text
src/
  live_map_client.py # Cliente Python conectado a Nominatim, OSRM e Overpass
  graph_qubo.py      # Grafo urbano sensorial e matriz QUBO
  qaoa_router.py     # Motor QAOA com IBM Qiskit 1.x e exportacao OpenQASM 3.0
web/
  index.html         # Mapa Leaflet real conectado as APIs publicas + OpenQASM 3.0 dinamico
tests/
  test_qrota.py      # Testes automatizados do motor QAOA/QUBO
```

## Como Executar

```bash
python3 -m unittest discover -s tests -v
```

Para usar o mapa real no navegador, abra `web/index.html` diretamente (sem login e sem servidor obrigatorio).
