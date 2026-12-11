# QRota — Ecossistema de Navegação Sensorial

Roteamento urbano a pé focado em **conforto sensorial e baixa sobrecarga cognitiva** para pessoas autistas e neurodivergentes, conectando **mapas reais**, **clima e claridade (UV) em tempo real**, **contexto de trânsito**, **regulação guiada com o mascote Nino** e **otimização quântica com IBM Qiskit (QAOA / QUBO)**.

## O que o QRota oferece
- **Mapas e contexto em tempo real:** integração com Open-Meteo (clima, UV e horário local), OpenStreetMap/Nominatim/OSRM (rotas a pé reais) e Overpass API (praças, parques, bibliotecas e pontos de atenção de trânsito).
- **Motor sensorial inteligente:** equilibra ruído, movimento/trânsito, claridade/ofuscamento, distância e pontos de descanso em uma decisão transparente, com exportação em **OpenQASM 3.0**.
- **Design sensorial inclusivo (WCAG AAA):** tipografia Lexend, paleta de baixo estímulo (`#FAF8F5`, `#DCE6DD`, `#1A5E4E`, `#D98C40`), cartões rápidos (**Mais calma** vs **Alternativa**), **Previsão Sensorial** com alertas suaves, **Modo Caminhada** guiado e **Modo Pausa — Respire com o Nino**.
- **Aplicativo Android (APK):** projeto Android nativo em `android/` com WebView otimizado, permissão nativa de GPS, tema visual oficial e ícones gerados a partir da marca do QRota.

## Estrutura do Repositório

```text
streamlit_app.py                 # Interface principal acessível (Streamlit + Leaflet)
src/
  realtime_context.py            # Correlação em tempo real: Open-Meteo, UV e trânsito
  sensory_atmosphere.py          # Mascote Nino, atmosfera sazonal e temas calmos
  graph_qubo.py                  # Grafo urbano sensorial e matriz QUBO
  qaoa_router.py                 # Motor QAOA com IBM Qiskit e exportação OpenQASM 3.0
  live_map_client.py             # Cliente Python para Nominatim, OSRM e Overpass
assets/
  qrota_logo.svg                 # Logotipo oficial SVG do QRota
scripts/
  generate_brand_assets.py       # Gera favicon, icon-512 e ícones mipmap do Android
android/                         # Projeto Android completo para gerar QRota-mobile.apk
  build-apk.workflow.yml         # Modelo de workflow GitHub Actions para compilar o APK
web/
  index.html                     # Versão web leve com mapa interativo
tests/
  test_qrota.py                  # Testes unitários do motor QAOA e correlação em tempo real
```

## Como Executar Localmente

```bash
pip install -r requirements.txt
python3 scripts/generate_brand_assets.py
streamlit run streamlit_app.py
```

Para rodar os testes automatizados:

```bash
python3 -m unittest discover -s tests -v
```

## Como Gerar o APK Android (`QRota-mobile.apk`)

### Opção 1 — Pelo GitHub Actions (sem instalar nada)
1. Crie o arquivo `.github/workflows/build-apk.yml` no repositório copiando o conteúdo de `android/build-apk.workflow.yml`.
2. Abra a aba **Actions → Build QRota Android APK → Run workflow** (opcionalmente ajustando a URL do Streamlit Cloud).
3. Baixe o `QRota-mobile.apk` nos artefatos da execução ou na aba **Releases**.

### Opção 2 — Pelo Android Studio
1. Rode `python3 scripts/generate_brand_assets.py` para gerar todos os ícones `mipmap-*`.
2. Abra a pasta `android/` no Android Studio e execute **Build → Build Bundle(s) / APK(s) → Build APK(s)**.
