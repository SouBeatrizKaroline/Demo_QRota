# Base Científica e Arquitetura Híbrida do QRota

O **QRota** combina **otimização combinatória quântica (QAOA / QUBO com IBM Qiskit 1.x)**, **Machine Learning sensorial** e **dados abertos em tempo real** (**OpenStreetMap, Nominatim, OSRM, Overpass API, Open-Meteo, BrasilAPI e IBGE**) para reduzir a sobrecarga sensorial e cognitiva em deslocamentos urbanos de pessoas autistas e neurodivergentes.

## Evidências Científicas
- **Mobilidade e sobrecarga sensorial em TEA e comorbidades (*MDPI Technologies*, 2025):** estudo com dados populacionais reais (INE, n = 241 com TEA, ansiedade e depressão) evidenciou impacto direto na mobilidade e comunicação, apontando a simulação de circuitos quânticos como caminho promissor para tecnologias assistivas adaptativas.
- **Barreiras ambientais e sensoriais no cotidiano e trabalho (*PMC/NIH*, 2025):** revisões sistemáticas destacam que ruído intenso, aglomerações, iluminação forte e imprevisibilidade elevam a fadiga antes mesmo do início da jornada; rotas calmas e refúgios mapeados ampliam autonomia e previsibilidade.
- **QAOA sobre QUBO em roteamento multi-restrição (2025–2026):** algoritmos híbridos quântico-clássicos com QAOA e otimizador COBYLA permitem ponderar simultaneamente ruído ambiente, fluxo de pessoas, ofuscamento solar, distância e proximidade de zonas calmas, com exportação auditável em **OpenQASM 3.0**.

## Camada de IA e Machine Learning Sensorial (`src/sensory_ml.py`)
- **Predição de Conforto (Regressão Ridge):** estima o índice de conforto e nível de confiança por rota a partir de ruído (dB), densidade de pedestres/trânsito, incidência solar/UV, presença de feriados nacionais (BrasilAPI) e relatos comunitários ao vivo.
- **Adaptação Online Personalizada:** ajusta automaticamente os pesos sensoriais com base nos *espaços de sobrecarga* e *refúgios* marcados pelo próprio usuário no **Meu Céu**.
- **Clustering Espacial de Corredor:** identifica bolsões de calma e zonas de atenção ao longo do trajeto para explicar, em linguagem direta e acolhedora, por que a rota recomendada foi escolhida.

## Diretrizes de Design Sensorial (WCAG AAA)
- **Baixa carga cognitiva:** mapa em tela cheia com cartões flutuantes enxutos, tipografia **Lexend**, contraste WCAG AAA, modo escuro acolhedor, **Modo Foco** (zero animações/sombras) e ampliação de texto (`1x`/`1.2x`).
- **Previsibilidade e regulação:** comparação clara entre *Rota Mais Calma* e *Rota Mais Rápida*, tags sensoriais objetivas por local (*Boa sombra*, *Ambiente silencioso*, *Barulho forte*, *Horário de pico*) e **Modo Pausa** com respiração guiada e cartões CAA.
