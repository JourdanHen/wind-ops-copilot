# Definição Consolidada do Projeto — Wind Ops Copilot (`CARE to Compare v6`)

> Documento de arquitetura e engenharia evoluído e auditado a partir da [proposta original](references/proposta_original.md), alinhado ao benchmark **CARE to Compare v6** (*Zenodo `15846963` / Gück et al., 2024*) e ao toolkit oficial **EnergyFaultDetector** + **ARCANA** (*Roelofs et al., 2021*, Fraunhofer IEE).

---

## 1. Tese de Engenharia: Por que Separar NBM + ARCANA de IA Agêntica?

Em parques eólicos onshore e offshore, sistemas SCADA amostram variáveis térmicas, elétricas, hidráulicas e aerodinâmicas a cada `10 minutos` (`54` sensores / `81` features no **Wind Farm A**, escalando até `952` features no **Wind Farm C**). Falhas severas em componentes de *drivetrain* e potência — como caixa multiplicadora (`€ 230.000` por substituição), transformador AT (`€ 70.000`), gerador (`€ 60.000`) ou grupo hidráulico de *pitch* (`€ 14.000`) — raramente são eventos instantâneos: elas exibem **derivas térmicas ou funcionais graduais dias ou semanas antes da parada**.

* **O que LLMs fazem mal:** inferência contínua em dezenas de colunas numéricas SCADA sujeitas a variações de vento, carga e sazonalidade ambiental (custo alto, latência e alucinação numérica).
* **O que um Autoencoder isolado faz mal:** um erro global de reconstrução (MSE ou distância de Mahalanobis) sofre **espalhamento (*smearing*)** entre variáveis correlacionadas (*Roelofs et al., 2021*) e não diz ao planejador de O&M *qual subsistema RDS-PP* degradou, *qual trava LOTO aplicar* nem *qual Ordem de Serviço agendar*.

**A arquitetura deste projeto separa rigorosamente cálculo matemático de raciocínio operacional:**
1. **Caminho crítico matemático (Camadas 1 e 2):** pré-processamento físico ($\sin/\cos$ angular, filtragem de `status_type_id`, sanidade `Min/Max/Std`), **Autoencoder NBM** calibrado cronologicamente sem vazamento, acumulador discreto de **Criticality** ($t_c = 72$, i.e., `12 h`), máquina de estados de alarme **ISA-18.2** e atribuição esparsa de causa raiz via **ARCANA** ($L_2 + L_1$).
2. **Caminho cognitivo sob demanda (Camada 3):** **Single Agent + Tool Calling (`Pydantic v2`) + Hybrid RAG (`BM25 + Dense RRF`)** acionado *uma única vez* na confirmação ou escalonamento do alarme, cruzando os *top-k* sensores do ARCANA com a base normativa **FMEA / RDS-PP** para emitir um rascunho auditável de Ordem de Serviço.

---

## 2. Arquitetura Consolidada (4 Camadas + Gate Criticality/ISA-18.2 + ARCANA)

```text
[CSV CARE to Compare v6 @ 10 min (Wind Farm A: 22 eventos, 86 colunas)]
        │
        ▼
┌──────────────────────────────────────────────────────────────────────┐
│ CAMADA 1 — Simulador & Governança SCADA (src/wind_ops_copilot/replay)│
│ • Separação estrita train vs. prediction + calibração cronológica    │
│ • Filtro de treino normal (status_type_id in {0, 2})                 │
│ • Projeção circular (sin θ, cos θ) p/ ângulos (pitch, yaw, vento)    │
│ • Auditoria de qualidade Min/Max/Std e change-points pós-manutenção  │
└──────────────────────────────────┬───────────────────────────────────┘
                                   │
                                   ▼
┌──────────────────────────────────────────────────────────────────────┐
│ CAMADA 2 — Motor NBM, Criticality, CARE Score & ARCANA (detection)   │
│ • Undercomplete Autoencoder NBM + Distância de Mahalanobis / RMSE    │
│ • Acumulador Oficial Criticality (+1 anomalia normal, -1 normal)     │
│ • Gate Operacional ISA-18.2 (Pré-Alerta >= 36 | Confirmado >= 72,    │
│   histerese de retorno < 24 e cooldown para zero fadiga de alarmes)  │
│ • ARCANA Root Cause Analysis: min (1-α)½‖x_c - AE(x_c)‖₂ + α‖x_bias‖₁│
│ • Benchmark Oficial CARE Score (peso 2x em Accuracy normal)          │
└──────────────────────────────────┬───────────────────────────────────┘
                                   │ Aciona SOMENTE na confirmação do alarme
                                   ▼
┌──────────────────────────────────────────────────────────────────────┐
│ CAMADA 3 — Copiloto O&M + Hybrid RAG Zero-Alucinação (agent)         │
│ • Tool Calling tipado (Pydantic v2):                                 │
│   1. inspect_scada_quality()      3. retrieve_fmea_procedure()       │
│   2. explain_arcana_root_cause()  4. emit_om_diagnostic_report()     │
│ • Hybrid Retrieval (BM25 exato p/ tags SCADA/RDS-PP + Dense RRF)     │
│ • Compliance Guard: trava citações [FMEA-0X §3.Y] e LOTO obrigatório │
└──────────────────────────────────┬───────────────────────────────────┘
                                   │
                                   ▼
┌──────────────────────────────────────────────────────────────────────┐
│ CAMADA 4 — Painel de Saúde da Frota (FastAPI + React 19 + Tailwind)  │
│ • Tema claro editorial Clean Wind Energy (#F5F7FA / #FFFFFF)         │
│ • Curva de Criticality + janela real de falha + limiares 36 / 72     │
│ • Barras de atribuição ARCANA vs. Erro Bruto + ΔT sobre ambiente     │
│ • Card estruturado de Ordem de Serviço (RDS-PP, Custo Evitado, FMEA) │
└──────────────────────────────────────────────────────────────────────┘
```

---

## 3. Oito Correções e Melhorias Incorporadas sobre a Proposta Inicial

Durante a auditoria de engenharia da proposta inicial contra o código-fonte oficial do Fraunhofer IEE (`EnergyFaultDetector`) e os registros do Zenodo, identificamos e corrigimos **8 pontos críticos** já na fundação (`M0`):

1. **Correção da Fórmula Oficial do CARE Score (Peso Dobrado em `Accuracy`, não em `Coverage`):**
   A proposta original atribuía peso `2` para *Coverage* ($\bar{C}$). Na publicação oficial (*Gück et al., 2024*, Eq. 4) e na implementação `CAREScore` do Fraunhofer IEE (`accuracy_w = 2.0`), **é a `Accuracy` ($\bar{A}$) nos eventos normais que possui peso dobrado**:
   $$\text{CARE} = \frac{\bar{C} + \bar{E} + R + 2 \cdot \bar{A}}{5}$$
   com as regras de corte: $\text{CARE} = 0$ se nenhuma anomalia for detectada, e $\text{CARE} = \bar{A}$ se $\bar{A} \le 0,50$.
2. **Atualização do Dataset da Versão 3 (`14854959`) para a Versão 6 Oficial (`15846963`):**
   O link original (`zenodo.14854959`, v3) contém um bug documentado de **timestamps duplicados em anos bissextos** e rotulava incorretamente o **Evento `51` do Wind Farm A** como normal. Adotamos o **CARE to Compare v6 (`10.5281/zenodo.15846963`)**, que corrige os timestamps, reclassifica o Evento `51` para anomalia real (*Gearbox bearings damaged*) e limpa `status_type_id == 5` heurístico no Wind Farm A (`22` eventos = **`12` anomalias + `10` normais**).
3. **Regra Oficial de Avaliação `ignore_normal_index = True` no Wind Farm A:**
   Conforme documentado no `care2compare_guide.rst` do Fraunhofer IEE, no **Wind Farm A** o `status_type_id` deriva do livro de falhas da EDP e deve ser usado **apenas para filtrar os dados de treino** (`status_type_id in {0, 2}`). Na janela de predição do Wind Farm A, `CAREScore.evaluate_event` deve rodar com `ignore_normal_index=True` (diferente dos parques offshore B e C).
4. **Cobertura Completa dos 5 Subsistemas Reais do Wind Farm A (`+ Transformador AT`):**
   Além de *Gearbox* (`3` eventos), *Generator Bearing* (`2` eventos), *Hydraulic Group* (`6` eventos) e *Normal* (`10` eventos), o Wind Farm A inclui **Falha de Transformador AT (`Evento 68`)**. O benchmark CARE oficial exige avaliar todos os **22 sub-datasets** do parque; por isso, incluímos `TRANSFORMER` (`FMEA-04`) e todos os 22 eventos em [`configs/wind_farms_registry.yaml`](../configs/wind_farms_registry.yaml).
5. **Substituição do Erro de Reconstrução Bruto pelo Algoritmo ARCANA:**
   Ranquear sensores por $|x_i - \hat{x}_i|$ espalha o erro de um único componente para dezenas de entradas saudáveis correlacionadas. O projeto adota **ARCANA** (*Roelofs et al., 2021*, $\alpha = 0,8$), isolando com parcimônia ($L_1$) apenas os sensores fisicamente responsáveis pela anomalia.
6. **Tratamento de *Angle Wrapping* (`0° ≡ 360°`) e Inconsistências `Min/Max/Std`:**
   Os 4 sensores angulares do Wind Farm A (`sensor_1`, `sensor_2`, `sensor_5`, `sensor_42`) recebem projeção trigonométrica ($\sin\theta, \cos\theta$), e o módulo de qualidade isola as falhas conhecidas de `Min/Max/Std` em `sensor_5` (*Pitch angle*) e `sensor_31` (*Grid reactive power*).
7. **Hybrid RAG (`BM25 + Dense RRF`) + *Compliance Guard* Determinístico:**
   Tags exatas (`sensor_11_avg`, `MDK10`, `[FMEA-01 §3.1]`) exigem busca lexical combinada com semântica. O Agente opera com contratos `Pydantic v2` leves, suporte configurável `Gemini`/`OpenAI` e **fallback determinístico 100% offline**.
8. **Interface Web `FastAPI + React 19` em Tema Claro Editorial (*Clean Wind Energy*):**
   Em vez de um protótipo limitado em Streamlit, padronizamos a Camada 4 com `FastAPI` (REST/SSE em porta única) + `React 19 + TypeScript + Vite + Tailwind CSS v4` em **tema claro editorial limpo** (`#F5F7FA` / `#FFFFFF`, azul-oceano `#0F4C81` e verde-eólico `#0D9488`), consistente com o portfólio `3w-well-copilot`.

---

## 4. Plano de Evolução de Escopo (MVP Onshore → Frota Offshore Multi-Parque)

| Fase | Parques e Subsistemas Ativos | Foco de Engenharia |
| :--- | :--- | :--- |
| **Fase 1 (MVP Escalável)** | **Wind Farm A completo** (`22` eventos: `Normal`, `Gearbox`, `Generator Bearing`, `Hydraulic Group`, `Transformer`) | Pipeline 4 camadas ponta a ponta, calibração cronológica *anti-leakage*, Autoencoder NBM + ARCANA, CARE Score auditado nos 22 datasets, 5 FMEAs no Hybrid RAG e UI React. |
| **Fase 2 (Expansão Offshore I)** | `+ Wind Farm B` (`15` eventos offshore, `257` colunas, filtro `Avg-only`) + `CONVERTER_COOLING` | Adaptação dimensional automática (`252` features) e filtro estrito `prefer_avg_statistics_only: true` para eliminar `Min/Max/Std` corrompidos no WF-B. |
| **Fase 3 (Cobertura Total CARE v6)** | `+ Wind Farm C` (`58` eventos offshore, `957` colunas) — **95 datasets / 89 anos SCADA** | Benchmark consolidado nos 3 parques frente aos baselines oficiais do Fraunhofer IEE (`CARE = 0,66`) e Liu et al. (2026). |
