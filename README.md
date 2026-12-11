# QRota

Motor de roteamento urbano com protecao sensorial baseado em **IBM Qiskit (QAOA / QUBO)** para deslocamentos diarios com menor exposicao a ruido, aglomeracao e excesso de luminosidade.

## Visao Geral

Aplicativos convencionais priorizam apenas o menor tempo ou menor distancia, levando pessoas neurodivergentes por avenidas barulhentas, estacoes lotadas e trechos sem pontos de pausa. O **QRota** modela trechos urbanos por custo sensorial objetivo (ruido em dB, densidade de fluxo, brilho intenso e presenca de refugios calmos) e seleciona a rota otima via **QAOA** com exportacao **OpenQASM 3.0**.

## Estrutura do Repositorio

```text
src/
  graph_qubo.py   # Grafo urbano sensorial e matriz QUBO
  qaoa_router.py  # Motor QAOA com IBM Qiskit 1.x, OpenQASM 3.0 e simulador exato NumPy
web/
  index.html      # Mapa SVG interativo acessivel com Barra de Conforto Sensorial
tests/
  test_qrota.py   # Teste automatizado de selecao de rota calma e sintaxe OpenQASM 3.0
```

## Como Executar

```bash
python3 -m unittest discover -s tests -v
```

Para abrir o simulador visual, abra `web/index.html` diretamente no navegador (sem login e sem servidor obrigatorio).
