# QRota

Roteamento urbano a pé focado em **conforto sensorial e baixa sobrecarga cognitiva**, conectando **mapas reais**, **clima e claridade (UV) em tempo real**, **contexto de trânsito** e **otimização quântica com IBM Qiskit (QAOA / QUBO)**.

## O que o QRota correlaciona em tempo real
- **Open-Meteo (sem chave paga):** temperatura, sensação térmica, chuva, vento, cobertura de nuvens, índice UV e horário local exato da cidade pesquisada.
- **OpenStreetMap + Nominatim + OSRM:** geocodificação de endereços e rotas alternativas reais a pé.
- **Overpass API:** mapeamento real de áreas de pausa (parques, praças, jardins e bibliotecas) e pontos de atenção de trânsito (semáforos e paradas de ônibus) ao longo do corredor.
- **IBM Qiskit (QAOA / QUBO):** equilibra ruído, movimento/trânsito, claridade/ofuscamento, distância e pontos de descanso em uma decisão transparente, com exportação em **OpenQASM 3.0**.

## Experiência pensada para baixa sobrecarga (UI/UX acessível)
- Linguagem simples e direta em português (sem jargão técnico na tela principal).
- Perfis rápidos em 1 clique (*Equilibrado*, *Mais silêncio*, *Menos multidão*, *Menos sol e luz*, *Chegar mais rápido*).
- Três modos de conforto visual (*Calmo*, *Noturno suave* e *Alto Contraste WCAG AAA*), opção de **letra maior** e **Modo Foco** para reduzir estímulos no mapa.

## Estrutura do Repositório

```text
streamlit_app.py         # Interface principal acessível (Streamlit + Leaflet CartoDB)
src/
  realtime_context.py    # Correlação em tempo real: Open-Meteo, UV, trânsito e explicações
  graph_qubo.py          # Grafo urbano sensorial e matriz QUBO
  qaoa_router.py         # Motor QAOA com IBM Qiskit e exportação OpenQASM 3.0
  live_map_client.py     # Cliente Python para Nominatim, OSRM e Overpass
web/
  index.html             # Versão web leve com mapa interativo e Open-Meteo
tests/
  test_qrota.py          # Testes unitários do motor QAOA e da correlação em tempo real
```

## Como Executar

```bash
pip install -r requirements.txt
streamlit run streamlit_app.py
```

Para rodar os testes automatizados:

```bash
python3 -m unittest discover -s tests -v
```
