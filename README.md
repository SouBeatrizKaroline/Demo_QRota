# QRota — Ecossistema de Navegação Sensorial

Roteamento urbano focado em **conforto sensorial e baixa sobrecarga cognitiva** para pessoas autistas e neurodivergentes, combinando **mapa em tela cheia com painéis flutuantes**, **APIs abertas nacionais e internacionais 100% gratuitas (sem chave de API)**, **Machine Learning sensorial**, **otimização quântica com IBM Qiskit (QAOA / QUBO)** e **regulação guiada com o mascote Nino**.

## Principais Funcionalidades (v2.0)

- **Interface espacial de baixo estímulo (WCAG AAA):**
  - **Mapa em tela cheia (`100vw × calc(100vh - 54px)`)** com múltiplos provedores gratuitos sem API key (OpenStreetMap, Esri World Topo e OpenTopoMap) e fallback automático.
  - **Barra superior enxuta e fixa** com atalhos diretos para `Locais`/`Mapa`, `☁️ Meu Céu`, `☕ Modo Pausa`, modo escuro/claro, **Modo Foco** (`👁️`) e ampliação de texto (`1x`/`1.2x`).
  - **Card flutuante "Planejar Caminho Tranquilo"** com GPS do navegador, troca rápida (`⇄`), seleção de transporte (caminhada, corrida, bicicleta, ônibus/metrô, carro e moto) e **Filtros Sensoriais** combináveis.
  - **Card flutuante "Rotas Comparadas"** comparando **✨ Rota Mais Calma (QRota)** (barras de *Conforto sonoro*, *Fluxo de pessoas* e *Zonas calmas / refúgios*) vs. **⚡ Rota Mais Rápida**, com alternância no mapa, **Modo Caminhada** guiado e abertura no Google Maps.
  - **Camadas do Mapa + "Reportar Condição Agora"**: toggle direto de *Zonas Calmas* e *Pontos de Sobrecarga*, botão âmbar flutuante com modal de 1 toque por pílulas coloridas (Lotação, Barulho, Sensação térmica e Iluminação) e **tags sensoriais + horários de pico** nos popups de cada local clicado no mapa.
  - **Mascote Nino & Modo Pausa**: respiração guiada interativa (4-4-4), cartões de comunicação aumentativa (CAA) e progresso gentil em *Gotinhas de Calma*.
  - **Meu Céu (estilo Dontpad)**: salva espaços marcados, filtros e progresso em um apelido pessoal (`?ceu=seu-nome`), sem senha nem e-mail.

- **IA, Machine Learning e Otimização Quântica:**
  - **IBM Qiskit (QAOA / QUBO)** (`src/graph_qubo.py`, `src/qaoa_router.py`): otimiza rotas urbanas equilibrando ruído, multidão, claridade, distância e refúgios, com exportação em **OpenQASM 3.0**.
  - **Machine Learning Sensorial** (`src/sensory_ml.py`): predição de conforto e risco sensorial via regressão Ridge treinada em dados sintéticos/reais, adaptação online aos locais marcados pelo usuário e agrupamento espacial (*clustering*) de bolsões de calma e zonas de atenção.

- **APIs Abertas e Gratuitas (100% sem API key):**
  - **Internacionais:** OpenStreetMap, Nominatim (geocodificação), OSRM (rotas reais), Overpass API (parques, bibliotecas e cruzamentos), Open-Meteo (clima, UV e qualidade do ar AQI), Esri World Topo e OpenTopoMap.
  - **Nacionais (Brasil):** BrasilAPI (feriados nacionais e contexto de movimento comercial) e IBGE Localidades (`src/open_apis_br.py`).

- **Aplicativo Android (APK v2.0):**
  - Projeto Android nativo em `android/` (`versionName 2.0.0`, `versionCode 2`) com WebView otimizado, permissão nativa de GPS, abertura direta de rotas no app nativo do Google Maps e ícones gerados a partir do logotipo oficial do QRota.

## Estrutura do Repositório

```text
streamlit_app.py                 # Entrada principal, topbar fixa, estado e roteamento de telas
src/
  view_planejar.py               # Mapa full-bleed, cards flutuantes, Rotas Comparadas e modal Reportar
  view_locais.py                 # Gestão de locais marcados, sugestões por cidade e relatos ao vivo
  view_extra.py                  # Modo Pausa (Nino + CAA), Meu Céu e tela Como Funciona
  map_and_widgets.py             # Mapa Leaflet sem API key, popups com tags sensoriais e GPS
  app_styles.py                  # Design system WCAG AAA, temas claro/escuro e layout responsivo
  app_helpers.py                 # Camada compartilhada de estado, filtros e links do Google Maps
  ui_components.py               # Paletas acessíveis, presets de trajetos e utilitários de UI
  sensory_ml.py                  # IA/ML sensorial (Ridge, adaptação online e clustering espacial)
  open_apis_br.py                # Integração com BrasilAPI (feriados) e IBGE Localidades
  city_presets.py                # Locais pré-mapeados por cidade e check-ins sensoriais com TTL
  realtime_context.py            # Open-Meteo (clima, UV, AQI) e inferência de movimento
  sensory_atmosphere.py          # Mascote Nino, estações, festividades sutis e Gotinhas de Calma
  graph_qubo.py                  # Grafo urbano sensorial e formulação QUBO
  qaoa_router.py                 # Motor QAOA com IBM Qiskit e exportação OpenQASM 3.0
  live_map_client.py             # Cliente Nominatim, OSRM e Overpass API
  sky_storage.py                 # Persistência leve do "Meu Céu" sem senha
assets/
  qrota_logo.svg                 # Logotipo oficial SVG do QRota
docs/
  EVIDENCIAS_CIENTIFICAS.md      # Base científica, ML sensorial e arquitetura híbrida QAOA
scripts/
  generate_brand_assets.py       # Gera favicon, icon-512 e ícones mipmap do Android
android/                         # Projeto Android v2.0 para gerar QRota-mobile.apk
  build-apk.workflow.yml         # Workflow GitHub Actions para compilar e publicar o APK v2.0
web/
  index.html                     # Versão web leve com mapa interativo
tests/
  test_qrota.py                  # Suíte de testes unitários (QAOA, ML, APIs abertas, mapa e UI)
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

## Como Gerar o APK Android (`QRota-mobile.apk` v2.0)

### Opção 1 — Pelo GitHub Actions (sem instalar nada)
1. Copie `android/build-apk.workflow.yml` para `.github/workflows/build-apk.yml` no repositório (ou execute o workflow existente).
2. Abra a aba **Actions → Build QRota Android APK → Run workflow** e informe, se desejar, a URL do seu app no Streamlit Cloud.
3. Baixe o `QRota-mobile.apk` nos artefatos da execução (`QRota-mobile-apk-v2`) ou na release **`v2.0-mobile`** na aba **Releases**.

### Opção 2 — Pelo Android Studio ou Linha de Comando
1. Rode `python3 scripts/generate_brand_assets.py` para gerar todos os ícones `mipmap-*`.
2. Abra a pasta `android/` no Android Studio e execute **Build → Build Bundle(s) / APK(s) → Build APK(s)** (ou rode `gradle assembleDebug -PQROTA_URL="https://sua-url.streamlit.app"` dentro de `android/`).
