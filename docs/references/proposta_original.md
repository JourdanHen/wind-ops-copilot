# Copiloto de Manutenção Preditiva em Aerogeradores (`wind-ops-copilot`)

> *Arquivo preservado integralmente da proposta original do projeto para rastreabilidade histórica das melhorias arquiteturais consolidadas em [`docs/PROJECT_DEFINITION.md`](../PROJECT_DEFINITION.md).*

Projeto de engenharia ponta a ponta baseado no benchmark **CARE to Compare** (*Gück et al., 2024*), unindo **Modelagem de Comportamento Normal (*Normal Behavior Modeling — NBM*)** para detecção precoce de falhas em turbinas eólicas com um **Agente de IA + RAG** para diagnóstico de causa raiz e geração de planos de manutenção (O&M).

---

## 1. O Problema que o Sistema Resolve

Em parques eólicos, quebras inesperadas em componentes críticos (caixa de engrenagens, rolamentos do gerador, sistema hidráulico ou transformador) geram custos altíssimos de mobilização de guindastes e dias de geração perdida.

Ao contrário de eventos súbitos, a maioria das falhas em aerogeradores apresenta **degradação gradual** dias ou semanas antes da parada. O desafio é duplo:
1. **Detectar o desvio precocemente** usando dados SCADA (amostrados a cada 10 minutos) sem inundar a sala de controle com falsos alarmes.
2. **Traduzir o erro matemático em ação de campo:** dizer ao engenheiro de manutenção *qual subsistema* está degradando, *quais sensores* sustentam a hipótese e *qual inspeção* deve ser agendada.

---

## 2. Arquitetura do Projeto (4 Camadas)

| Camada | Responsabilidade | Diferencial de Engenharia |
| :--- | :--- | :--- |
| **1. Simulador SCADA (Replay)** | Carrega as séries temporais reais (10 min) do *CARE to Compare* e reproduz a operação da turbina dia a dia. | Trata regimes operacionais reais (vento baixo, potência nominal, *curtailment* e paradas). |
| **2. Motor de Detecção Precoce (NBM)** | Aprende o comportamento da turbina saudável (Autoencoder via `EnergyFaultDetector` ou modelo tabular NBM) e calcula o erro de reconstrução + **Índice de Criticidade** (*Criticality Score*). | Permite avaliação direta no benchmark oficial (**CARE Score**) sem depender de grandes volumes de falhas rotuladas no treino. |
| **3. Agente de IA + RAG (Diagnóstico O&M)** | Acionado quando o *Criticality Score* cruza o limiar. Analisa os *Top-K* sensores que mais contribuíram para o erro (*root cause*), consulta a base técnica (FMEA e manuais de O&M via **RAG**) e gera um laudo estruturado. | Separa rigor matemático (NBM) de raciocínio operacional (LLM com *tool calling* e saída validada via Pydantic). |
| **4. Painel de Saúde da Frota (UI)** | Dashboard web interativo exibindo o status da turbina, a curva de criticidade, a contribuição por sensor e o card do Copiloto com a Ordem de Serviço sugerida. | Interface pronta para demonstração em GIF/vídeo no `README.md` do GitHub. |

---

## 3. Escopo Enxuto para o MVP

O dataset completo possui 3 parques eólicos (A, B e C) com 95 séries temporais. Para entregar um MVP sólido e reprodutível:

* **Foco no Wind Farm A:** 86 sensores SCADA bem documentados e falhas reais claras em múltiplos subsistemas.
* **4 Cenários de Demonstração na UI:**
  1. **Caixa de Engrenagens (*Gearbox*):** Degradação térmica gradual dias antes da falha.
  2. **Rolamento do Gerador (*Generator Bearing*):** Anomalia localizada no conjunto gerador.
  3. **Grupo Hidráulico (*Hydraulic Group*):** Desvio de pressão/temperatura no sistema de *pitch* ou freio.
  4. **Operação Normal (Controle):** Turbina saudável para comprovar visualmente a ausência de falsos alarmes.

---

## 4. Stack Técnica Recomendada

* **Linguagem e Gestão de Pacotes:** Python 3.11+, `uv` (gerenciamento rápido de dependências e ambientes), `ruff` (lint/format) e `pytest` (testes automatizados).
* **Dados e Modelagem (NBM):** `pandas`, `polars` (ou `pyarrow`), `scikit-learn`, `EnergyFaultDetector` (ou `PyTorch` para Autoencoder customizado).
* **Agente de IA e RAG:** `LangGraph` ou `PydanticAI` (orquestração com *tool calling* e *structured outputs*), `ChromaDB` ou `FAISS` (busca vetorial leve em documentos Markdown de FMEA/O&M), suporte configurável a API (Gemini / OpenAI) + modo *mock* determinístico para testes sem custo.
* **Interface e Visualização:** `Streamlit` + `Plotly` (para MVP ágil com gráficos interativos de séries temporais e barras de contribuição de sensores) ou `FastAPI` + `React` (caso queira separar backend e frontend).
* **Empacotamento:** `Dockerfile` e `docker-compose.yml` para execução local em um comando.
