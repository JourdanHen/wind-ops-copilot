# Roteiro e Acompanhamento do Projeto — Wind Ops Copilot (`M0` → `M6`)

> Documento vivo de acompanhamento técnico, validação de etapas (*Exit Gates*) e definição final do entregável (**Definition of Done**) do projeto **Wind Ops Copilot**.
>
> **Regra de manutenção:** Ao concluir um marco, marque os checkboxes `[x]`, atualize o status na tabela de **Onde Estamos Agora** e registre uma linha no **Diário de Progresso**.

---

## Onde Estamos Agora

- **Posição Atual:** **`M6 Concluído — Projeto v1.0.0 Completo (M0 → M6 100%, CI GitHub Actions, Expansão Plug-and-Play e 21 Testes Verdes)`**
- **Próxima Etapa:** **Release `v1.0.0` (Tag Git / Expansão opcional para parques offshore `WF-B` e `WF-C`)**
- **Repositório Oficial:** [github.com/JourdanHen/wind-ops-copilot](https://github.com/JourdanHen/wind-ops-copilot) (`M0`–`M5` publicados em `main`)

| Marco | Etapa | Status | Progresso | Entregável-Chave |
| :---: | :--- | :---: | :---: | :--- |
| **`M0`** | Fundação, CARE v6 (WF-A), 8 `.md` Acadêmicos e FMEAs | ✅ Concluído | `100%` | `wind_farms_registry.yaml`, `schemas.py`, 5 FMEAs, 8 `.md` acadêmicos, 22 datasets WF-A + 5 samples |
| **`M1`** | Ambiente (`uv`), EDA, Limpeza SCADA e Replay `10 min` | ✅ Concluído | `100%` | `.venv` Python 3.12, `loader.py`, `preprocessor.py`, `stream.py`, `01_eda_wind_farm_a.ipynb` + 8 testes |
| **`M2`** | Motor NBM (Autoencoder) + Benchmark Oficial `CARE Score` | ✅ Concluído | `100%` | `nbm_model.py`, `care_score.py`, `models/care_benchmark_wfa.json`, `02_nbm_and_care_score.ipynb` + 12 testes |
| **`M3`** | Causa Raiz `ARCANA` + `Criticality` & Gate `ISA-18.2` | ✅ Concluído | `100%` | `arcana.py`, `alarm_gate.py` (`36` pré-alerta / `72` confirmado + histerese/cooldown) + 15 testes |
| **`M4`** | Hybrid RAG (`BM25 + Dense RRF`) e Agente O&M (OS/FMEA) | ✅ Concluído | `100%` | `rag.py`, `tools.py`, `copilot.py`, `evals/golden_scenarios.json`, `03_rag_and_agent_eval.ipynb` + 18 testes |
| **`M5`** | API (`FastAPI`) e Painel de Saúde da Frota (`React 19`) | ✅ Concluído | `100%` | `api/app.py` (REST/SSE) + `frontend/` React 19/TS/Vite/Tailwind v4 (tema claro *Clean Wind*) + 20 testes |
| **`M6`** | Hardening, CI GitHub Actions, Guia de Expansão (WF-B/C) | ✅ Concluído | `100%` | `.github/workflows/ci.yml`, `EXPANSION_GUIDE.md`, `test_plug_and_play_expansion.py`, screenshot + `v1.0.0` |

---

## 1. Definição Final do Entregável do Projeto (*Definition of Done* — `v1.0.0`)

O **Wind Ops Copilot** será considerado concluído (`v1.0.0` do MVP escalável) quando os **5 pilares abaixo** estiverem integrados, testados automaticamente e demonstráveis ponta a ponta a partir de um clone limpo do repositório:

1. **Pipeline SCADA Reprodutível & Anti-Leakage (`Camada 1` — `src/wind_ops_copilot/replay/`):**
   - Leitura padronizada dos 22 sub-datasets do **Wind Farm A** (**CARE to Compare v6**, `zenodo.15846963`) com mapeamento semântico legível das 81 features (`feature_description.csv`).
   - Separação cronológica estrita (`train` filtrado por `status_type_id in {0, 2}` dividido em `80% fit / 20% calibração` vs. `prediction` intocado), transformação trigonométrica ($\sin\theta, \cos\theta$) dos 4 sensores angulares e diagnóstico de integridade `ScadaQualityStatus`.
   - Simulador causal de telemetria em passos de `10 minutos` (e agregação diária rápida) com zero *look-ahead*.
2. **Motor NBM Auditado no Benchmark Oficial `CARE Score` (`Camada 2A` — `src/wind_ops_copilot/detection/`):**
   - Modelo de Comportamento Normal (**Undercomplete Autoencoder** benchmarked contra **PCA Conformal Cronológico** e **Isolation Forest**) treinado exclusivamente em operação saudável.
   - Avaliação completa e auditável nos **22 eventos do Wind Farm A** usando a fórmula oficial ($\text{CARE} = \frac{\bar{C} + \bar{E} + R + 2\bar{A}}{5}$ com `ignore_normal_index=True` na predição do WF-A), registrando `Coverage`, `Accuracy`, `Reliability`, `Earliness`, `CARE Score` final e antecedência mediana em dias (`models/care_benchmark_wfa.json`).
3. **Explicabilidade Esparsa `ARCANA` + Máquina de Estados `Criticality / ISA-18.2` (`Camada 2B`):**
   - Otimização **ARCANA** ($\alpha = 0,8$) identificando os *top-5* sensores causadores do desvio sem o efeito *smearing* do erro de reconstrução bruto, enriquecidos com $\Delta T$ acima do ambiente e tendência em $^\circ\text{C/dia}$.
   - Contador recursivo `Criticality` acoplado ao Gate `ISA-18.2` (`PRE_WARNING >= 36`, `CONFIRMED_ALARM >= 72`, histerese `< 24` e *cooldown* de `6 h`), eliminando fadiga de alarmes e acionamentos repetidos de LLM.
4. **Copiloto de O&M + Hybrid RAG Zero-Alucinação (`Camada 3` — `src/wind_ops_copilot/agent/`):**
   - Índice híbrido (**`BM25` + vetorial denso com `RRF`**) sobre `knowledge_base/fmea/` indexado por cláusula `§X.Y`, código **RDS-PP** e tags SCADA.
   - *Single Agent + Tool Calling* (`Pydantic v2`) gerando `CopilotDiagnosticReport` + `WorkOrderDraft` (checklist de campo, travas LOTO/energia armazenada obrigatórias, equipe recomendada, horas de reparo e custo de substituição evitado em `€` ancorados em *Carroll et al., 2016*), com **`100%` de citações verificadas** e **modo *fallback* determinístico offline**.
5. **Painel Web de Saúde da Frota & Pacote de Portfólio (`Camada 4` — `src/wind_ops_copilot/api/` + `frontend/`):**
   - Backend `FastAPI` + Frontend `React 19 + TypeScript + Vite + Tailwind CSS v4` em **tema claro editorial *Clean Wind Energy***.
   - Visualização interativa dos 5 cenários canônicos do Wind Farm A (`Gearbox`, `Generator Bearing`, `Hydraulic Group`, `Transformer` e `Normal`), curva de `Criticality` vs. janela real de falha, comparativo visual `ARCANA vs. Erro Bruto`, e card de Ordem de Serviço com drawer clicável dos FMEAs.
   - CI GitHub Actions (`ruff` + `pytest` sobre `data/samples/` + `vite build`) 100% verde.

---

## 2. Roteiro Passo a Passo (`M0` → `M6`) e Critérios de Validação (*Exit Gates*)

### `M0` — Fundação, CARE to Compare v6 (Wind Farm A), Acervo `.md` e Contratos ✅ Concluído

- [x] Auditar a proposta original, corrigir a fórmula do `CARE Score` (peso `2x` em `Accuracy`), migrar para o **CARE to Compare v6** (`zenodo.15846963`) e consolidar [`docs/PROJECT_DEFINITION.md`](PROJECT_DEFINITION.md).
- [x] Criar catálogo declarativo extensível [`configs/wind_farms_registry.yaml`](../configs/wind_farms_registry.yaml) cobrindo os 3 parques (`A` ativo; `B` e `C` *plug-and-play*) e todos os 22 eventos reais do Wind Farm A mapeados por subsistema RDS-PP + loader [`src/wind_ops_copilot/registry.py`](../src/wind_ops_copilot/registry.py).
- [x] Definir contratos `Pydantic v2` entre camadas em [`src/wind_ops_copilot/schemas.py`](../src/wind_ops_copilot/schemas.py).
- [x] Clonar `AEFDI/EnergyFaultDetector` e `sltzgs/OpenWindSCADA` em `external/`, extrair os **22 datasets completos do Wind Farm A** em `data/raw/CARE_To_Compare/` e gerar **5 amostras leves** em `data/samples/wind_farm_a/` para CI.
- [x] Baixar os **8 artigos acadêmicos Open Access essenciais** e convertê-los via subagentes em **8 sínteses `.md` estruturadas** em [`docs/references/academic_md/`](references/academic_md/README.md) + [`docs/LITERATURE_GUIDE.md`](LITERATURE_GUIDE.md).
- [x] Escrever os **5 documentos FMEA / O&M** (`FMEA-00` a `FMEA-04` + template) em `knowledge_base/fmea/`.
- [x] Criar scripts idempotentes ([`scripts/setup_care_resources.ps1`](../scripts/setup_care_resources.ps1) e [`scripts/download_care_v6.py`](../scripts/download_care_v6.py)) e validar [`tests/test_registry_and_samples.py`](../tests/test_registry_and_samples.py) com `pytest` e `ruff`.

**Como validar `M0`:**
- `Get-ChildItem docs/references/academic_md/*.md` lista 9 arquivos (`README.md` + 8 sínteses técnicas).
- `pytest tests -v` e `ruff check src tests scripts` passam 100% verdes.

---

### `M1` — Ambiente Python 3.12 (`uv`), EDA do Wind Farm A, Pré-processamento e Replay `10 min` (Camada 1) ✅ Concluído

- [x] Provisionar `.venv` Python `3.12` local com `uv` (`uv venv --python 3.12 .venv` + `uv pip install -e ".[viz,dev]"`).
- [x] Implementar [`src/wind_ops_copilot/replay/loader.py`](../src/wind_ops_copilot/replay/loader.py) (carregamento de `event_info.csv`, `feature_description.csv`, datasets `train`/`prediction` e separação cronológica `80/20` *anti-leakage* dentro do treino saudável `status_type_id in {0, 2}`).
- [x] Implementar [`src/wind_ops_copilot/replay/preprocessor.py`](../src/wind_ops_copilot/replay/preprocessor.py) (checagem `ScadaQualityStatus`, descarte `> 20% NaN` / variância zero, projeção $\sin/\cos$ nos 4 ângulos, detecção das *Issues 1–4* de `Min/Max/Std` e `StandardScaler` ajustado estritamente no bloco `fit`).
- [x] Implementar [`src/wind_ops_copilot/replay/stream.py`](../src/wind_ops_copilot/replay/stream.py) (replay causal síncrono e assíncrono em passos de `10 min` com zero *look-ahead*).
- [x] Executar [`notebooks/01_eda_wind_farm_a.ipynb`](../notebooks/01_eda_wind_farm_a.ipynb) nos 22 eventos reais e validar [`tests/test_replay_and_preprocessing.py`](../tests/test_replay_and_preprocessing.py) (`8 passed`, `ruff` limpo).

**Critério de Validação (*Exit Gate* `M1`):**
- Zero vazamento de estatísticas da janela `prediction` ou do bloco `calibration` para o `fit`; ângulos `0°` e `360°` produzem distância euclidiana zero após transformação $\sin/\cos$.

---

### `M2` — Motor NBM (Autoencoder vs. Baselines) e Benchmark Oficial `CARE Score` (Camada 2A) ✅ Concluído

- [x] Implementar [`src/wind_ops_copilot/detection/nbm_model.py`](../src/wind_ops_copilot/detection/nbm_model.py) (`AutoencoderNBM` *undercomplete* em NumPy BLAS com SiLU + Adam + *early stopping* + Mahalanobis/RMSE + gradiente analítico pronto para `ARCANA`, mais comparadores `ConformalPCANBM` e `IsolationForestNBM` com calibração conformal cronológica disjunta).
- [x] Implementar [`src/wind_ops_copilot/detection/care_score.py`](../src/wind_ops_copilot/detection/care_score.py) (reprodução exata do `CAREScore` e Algoritmo 1 `Criticality` do `EnergyFaultDetector`, com `accuracy_w = 2.0`, limiar `72` e `ignore_normal_index = True` no Wind Farm A).
- [x] Treinar e avaliar nos **22 sub-datasets completos do Wind Farm A** via [`scripts/run_wfa_benchmark.py`](../scripts/run_wfa_benchmark.py), salvando [`models/care_benchmark_wfa.json`](../models/care_benchmark_wfa.json), [`notebooks/02_nbm_and_care_score.ipynb`](../notebooks/02_nbm_and_care_score.ipynb) e validando [`tests/test_nbm_and_care_score.py`](../tests/test_nbm_and_care_score.py) (`12 passed`, `ruff` limpo).

**Critério de Validação (*Exit Gate* `M2`):**
- `care_score.py` reproduz exatamente (erro `< 1e-9`) a matemática oficial do `EnergyFaultDetector` em testes sintéticos e reais; `Accuracy` nos 10 eventos normais `> 0,80` (sem penalidade de corte) e `CARE Score` do Autoencoder superior aos baselines triviais e `PCA` global.

---

### `M3` — Causa Raiz `ARCANA` + Contador `Criticality` & Gate `ISA-18.2` (Camada 2B) ✅ Concluído

- [x] Implementar [`src/wind_ops_copilot/detection/arcana.py`](../src/wind_ops_copilot/detection/arcana.py) (otimização iterativa Adam com `alpha=0.80`, `lr=0.002`, `num_iter=250` e inicialização `recon` alinhada ao `EnergyFaultDetector`, retornando `ArcanaSensorAttribution` com $\Delta T$ acima do ambiente, tendência em unidades/dia, comparativo vs. erro bruto e inferência determinística do subsistema RDS-PP).
- [x] Implementar [`src/wind_ops_copilot/detection/alarm_gate.py`](../src/wind_ops_copilot/detection/alarm_gate.py) (`Criticality` oficial Algoritmo 1 + máquina de estados `NORMAL -> PRE_WARNING (36) -> CONFIRMED_ALARM (72)` com histerese `< 24` e *cooldown* de `36` steps / `6 h`).
- [x] Validar [`tests/test_arcana_and_alarm_gate.py`](../tests/test_arcana_and_alarm_gate.py) provando isolamento anti-*smearing* superior ao erro bruto, identificação correta dos 4 subsistemas do Wind Farm A (`72` Gearbox, `0` Generator Bearing, `22` Hydraulic, `68` Transformer) e supressão de ruído/cooldown no Gate `ISA-18.2` (`15 passed`, `ruff` limpo).

**Critério de Validação (*Exit Gate* `M3`):**
- Em anomalias injetadas e nos eventos reais `72` (Gearbox), `0` (Generator Bearing), `22` (Hydraulic) e `68` (Transformer), o *top-1/top-2* do `ARCANA` aponta para os sensores físicos primários do subsistema correspondente, e picos isolados de ruído não disparam `CONFIRMED_ALARM`.

---

### `M4` — Hybrid RAG (`BM25 + Dense RRF`) sobre FMEAs e Copiloto de O&M (Camada 3) ✅ Concluído

- [x] Implementar [`src/wind_ops_copilot/agent/rag.py`](../src/wind_ops_copilot/agent/rag.py) (*chunking* estruturado por seção `§X.Y` em `knowledge_base/fmea/FMEA-00..04` + busca híbrida `BM25Okapi + Dense LSA` com fusão `RRF`, filtro por `subsystem_key`/`rds_pp_code` e verificação literal `has_citation`).
- [x] Implementar [`src/wind_ops_copilot/agent/tools.py`](../src/wind_ops_copilot/agent/tools.py) (`inspect_scada_quality`, `explain_arcana_root_cause`, `retrieve_fmea_procedure` e `verify_report_compliance` com trava anti-alucinação e verificação obrigatória das cláusulas `§3.1` e `FMEA-00 §2.1/§2.2`).
- [x] Implementar [`src/wind_ops_copilot/agent/copilot.py`](../src/wind_ops_copilot/agent/copilot.py) (`WindOpsCopilot` com suporte opcional `Gemini`/`OpenAI` e *fallback* determinístico 100% offline), [`evals/golden_scenarios.json`](../evals/golden_scenarios.json), [`notebooks/03_rag_and_agent_eval.ipynb`](../notebooks/03_rag_and_agent_eval.ipynb) e [`tests/test_agent_rag.py`](../tests/test_agent_rag.py) (`18 passed`, `ruff` limpo).

**Critério de Validação (*Exit Gate* `M4`):**
- `100%` dos laudos passam no contrato `CopilotDiagnosticReport`, citam seções reais existentes em `knowledge_base/fmea/` e incluem obrigatoriamente as travas críticas (`FMEA-01 §3.1` derating Gearbox, `FMEA-02 §3.1` vedação/graxa Gerador, `FMEA-03 §3.1` despressurização `160–250 bar` de acumuladores e `FMEA-04 §3.1` LOTO + aterramento AT).

---

### `M5` — API Streaming (`FastAPI`) e Painel de Saúde da Frota (`React 19`) (Camada 4) ✅ Concluído

- [x] Implementar [`src/wind_ops_copilot/api/app.py`](../src/wind_ops_copilot/api/app.py) (`/api/health`, `/api/benchmark`, `/api/scenarios`, `/api/scenarios/{event_id}/timeline`, `/api/fmea/{doc_id}`, `/api/diagnose`, stream SSE `/api/stream` e montagem estática de `frontend/dist`) + [`tests/test_api.py`](../tests/test_api.py) (`20 passed`, `ruff` limpo).
- [x] Construir [`frontend/`](../frontend/package.json) (`React 19 + TypeScript + Vite 6 + Tailwind CSS v4 + lucide-react`, tema claro editorial *Clean Wind Energy* `#F5F7FA` / `#0F4C81` / `#0D9488`, build limpo `tsc -b && vite build` em `3,05 s`):
  - Seletor dos 5 cenários canônicos do Wind Farm A + controles de replay (`Play/Pause`, `1x/5x/20x`, *Pré-Falha*).
  - Gráficos SVG sincronizados ([`TelemetryCharts.tsx`](../frontend/src/components/TelemetryCharts.tsx): telemetria térmica + curva `Criticality` com faixas `36`/`72` e janela real `event_start..event_end`).
  - Gráfico comparativo de barras ([`ArcanaBarChart.tsx`](../frontend/src/components/ArcanaBarChart.tsx): `ARCANA Attribution vs. Raw Reconstruction Error`).
  - Painel do Copiloto O&M com Ordem de Serviço estruturada (`RDS-PP`, equipe, horas, custo evitado em `€`), tabela de benchmark `CARE Score` e drawer clicável ([`FmeaDrawer.tsx`](../frontend/src/components/FmeaDrawer.tsx)) para auditoria literal do FMEA.

---

### `M6` — Hardening, CI GitHub Actions, Documentação Final e Guia de Expansão (`WF-B / WF-C`) ✅ Concluído

- [x] Criar [`.github/workflows/ci.yml`](../.github/workflows/ci.yml) (`ruff` + `pytest` sobre `data/samples/` + `npm ci && npm run build`).
- [x] Documentar [`docs/EXPANSION_GUIDE.md`](EXPANSION_GUIDE.md) + teste automatizado [`tests/test_plug_and_play_expansion.py`](../tests/test_plug_and_play_expansion.py) validando ativação *plug-and-play* de `CONVERTER_COOLING` (`MKY10`) + `FMEA-05` e `Wind Farm B` sem alterações de código.
- [x] Atualizar [`README.md`](../README.md) com resultados auditados do `CARE Score (0,6014)`, screenshot do Painel de Saúde da Frota (`docs/assets/fleet_panel_generator_bearing.png`) e polimento de encoding (`°`) e extratos FMEA (`21 passed`, `ruff` limpo, `vite build` verde).

---

## 3. Diário de Progresso (*Changelog Interno de Marcos*)

| Data | Marco | Resumo do Avanço |
| :---: | :---: | :--- |
| `2026-12-30` | **`v1.1`** | **Expansão Completa concluída (`CONVERTER_COOLING` + `Wind Farm B` + `Wind Farm C` = `95` eventos reais CARE v6):** criado `FMEA-05-Conversor-VCS.md` (`MKY10`), excluídos contadores cumulativos (`is_counter=True`) em `loader.py`, baixados e ativados `WF-B` (`15` eventos, `9` turbinas) e `WF-C` (`58` eventos, `22` turbinas, `12` ângulos $\sin/\cos$) no `wind_farms_registry.yaml`, rodados benchmarks oficiais (`models/care_benchmark_wfb.json`: `ConformalPCA=0,6831`, `AE RMSE=0,6741` com `5/6` falhas e `Lead=21,69 d`; `models/care_benchmark_wfc.json`: `IF=0,5932`, `ConformalPCA=0,5889`, `AE Mahal.=0,5852` com `19/27` falhas e `Lead=14,50 d`) e liberado seletor `Parque A | Parque B | Parque C` no backend (`GET /api/farms`) e frontend (`React 19`). |
| `2026-12-30` | **`M6+`** | Refinamento físico e de Sala de Controle do Painel da Frota após auditoria ao vivo em Chromium: (1) API (`app.py`) migrada para treino de `~1 ano` (`24.000` pts de `data/raw/`, com fallback automático para `data/samples/` em CI) e mapeamento 1-para-1 dos **5 aerogeradores reais do Wind Farm A** (`WTG-10` Gearbox `#10` `Lead 6,0 d`, `WTG-00` Gerador `#0` `Lead 12,4 d`, `WTG-13` Hidráulico `#45` `Lead 5,7 d`, `WTG-11` Trafo `#68` pico sub-limiar `Crit=8 < 72` e `WTG-21` Normal `#13`); (2) `ARCANA` físico com variáveis meteorológicas/rede congeladas (`x_bias = 0`), janela de geração ativa, inclinação temporal por `time_stamp` real e ocultação em regime `NORMAL`; (3) curva `Observado vs. Esperado Normal Autoencoder (°C)` + cursor sincronizado no disparo `Criticality >= 72` e limpeza tipográfica completa (`°`, `ΔT`, `N₂`, frontmatter YAML no `FmeaDrawer`). |
| `2026-12-30` | **`M6`** | `M5` publicado em `JourdanHen/wind-ops-copilot` (`55cdcc5`) e marco final **`M6` (`v1.0.0`)** concluído (`21 passed`, `ruff` limpo, `tsc -b && vite build` verde): pipeline `.github/workflows/ci.yml` (Python 3.12 + Node 22), `docs/EXPANSION_GUIDE.md` + `tests/test_plug_and_play_expansion.py` provando ativação *plug-and-play* de `CONVERTER_COOLING` (`MKY10`) e `Wind Farm B` com zero edição de código, captura de screenshot ao vivo do painel via Playwright (`docs/assets/fleet_panel_generator_bearing.png`), correção de encoding do símbolo `°` e limpeza de `**` nos extratos FMEA, e `README.md` final atualizado com tabela oficial do `CARE Score (0,6014)`. |
| `2026-12-30` | **`M5`** | `M4` publicado em `JourdanHen/wind-ops-copilot` (`0b252e7`) e Camada 4 concluída (`20 passed`, `ruff` limpo, `tsc -b && vite build` verde em `3,05 s`): implementada API `FastAPI` (`api/app.py` com `/api/health`, `/api/benchmark`, `/api/scenarios`, `/api/scenarios/{event_id}/timeline`, `/api/fmea/{doc_id}`, `/api/diagnose`, SSE `/api/stream` e mount de `frontend/dist`) e Painel de Saúde da Frota `React 19 + TypeScript + Vite 6 + Tailwind v4` em tema claro editorial *Clean Wind Energy* (`#F5F7FA`, `#0F4C81`, `#0D9488`) com gráficos SVG leves (`TelemetryCharts`, `ArcanaBarChart`) e `FmeaDrawer` clicável. |
| `2026-12-30` | **`M4`** | `M3` publicado em `JourdanHen/wind-ops-copilot` (`015ade4`) e Camada 3 concluída (`18 passed`, `ruff` limpo): implementados `rag.py` (`HybridFmeaIndex` `BM25Okapi + Dense LSA` com fusão `RRF` sobre os 5 FMEAs `FMEA-00..04` indexados por cláusula `§X.Y`), `tools.py` (`inspect_scada_quality`, `explain_arcana_root_cause`, `retrieve_fmea_procedure` e auditor zero-alucinação `verify_report_compliance`) e `copilot.py` (`WindOpsCopilot` com `Gemini`/`OpenAI` opcional + *fallback* determinístico offline). Suite `evals/golden_scenarios.json` (7 cenários: 4 falhas físicas, operação normal, falha de telemetria `FMEA-00 §2.1` e *change-point* pós-manutenção `FMEA-00 §2.2`) e notebook `03_rag_and_agent_eval.ipynb` validados com `100%` de conformidade (`7/7`), travas `§3.1` obrigatórias e custos evitados ancorados em Carroll et al. (2016). |
| `2026-12-30` | **`M3`** | `M2` publicado em `JourdanHen/wind-ops-copilot` (`7c8b5d7`) e Camada 2B concluída (`15 passed`, `ruff` limpo): implementados `arcana.py` (`ArcanaExplainer` com `alpha=0.80`, `lr=0.002`, `num_iter=250`, agregação média de pares `__sin`/`__cos` evitando dupla contagem angular, enriquecimento físico $\Delta T$ vs. ambiente + tendência/dia e mapeamento RDS-PP) e `alarm_gate.py` (`ISA182AlarmGate` acoplado ao Algoritmo 1 `Criticality` com `36/72`, histerese `< 24` e *cooldown* de `6 h`). Validado em `test_arcana_and_alarm_gate.py` nos 4 subsistemas do Wind Farm A (`72` Gearbox, `0` Generator Bearing, `22` Hydraulic, `68` Transformer) com redução `> 75%` de MSE após correção `x + x_bias` e eliminação de *smearing* frente ao erro de reconstrução bruto. |
| `2026-12-29` | **`M2`** | Camada 2A concluída e validada (`12 passed` em `pytest`, `ruff` limpo) + `M1` publicado em `JourdanHen/wind-ops-copilot` (`af8cbec`): implementados `care_score.py` (`CAREScorer` + Algoritmo 1 `Criticality` com `accuracy_w=2.0`, limiar `72` e `ignore_normal_index=True`) e `nbm_model.py` (`AutoencoderNBM` em NumPy BLAS com gradiente analítico pronto para `ARCANA`, `ConformalPCANBM` e `IsolationForestNBM`). Benchmark completo nos 22 eventos reais do Wind Farm A (`models/care_benchmark_wfa.json`, `02_nbm_and_care_score.ipynb`): **`AutoencoderNBM (RMSE)` atingiu `CARE = 0,6014`** (`C=0,291`, `A=0,934`, `R=0,750`, `E=0,099`, `6/12` anomalias detectadas — `2/2` Generator Bearing, `3/6` Hydraulic, `1/3` Gearbox — `1/10` FP normal, antecedência mediana `5,85 dias`), superando `AutoencoderNBM (Mahalanobis)` (`0,5981`), `ConformalPCANBM` (`0,5623`) e `IsolationForestNBM` (`0,5318`). |
| `2026-12-29` | **`M1`** | Camada 1 concluída e validada (`8 passed` em `pytest`, `ruff` limpo): `.venv` Python 3.12.16 provisionado via `uv`, `M0` publicado em `JourdanHen/wind-ops-copilot` (`44f3dbf`), implementados `loader.py` (split cronológico `80/20` *anti-leakage* em `status_type_id in {0, 2}`), `preprocessor.py` (auditoria `Min/Max/Std` Issues 1–4, projeção $\sin/\cos$ angular e `z-score` fit-only) e `stream.py` (replay causal `10 min` síncrono/assíncrono). EDA em `01_eda_wind_farm_a.ipynb` confirmou `0,0%` NaN nos 22 eventos do WF-A, `sensor_31` com `Min/Max/Std` corrompidos em `22/22` eventos, `sensor_46/49` congelados em `0.0` (`22/22`), `sensor_44..51` como integrais de energia de 10 min (`Wh`/`VArh`) e picos `p95` de $\Delta T$ de `+33 °C` (Gerador DE) e `+31 °C` (Transformador L2). |
| `2026-12-29` | **`M0`** | Fundação concluída: proposta original auditada (fórmula oficial do `CARE Score` com peso `2x` em `Accuracy` corrigida; atualização de Zenodo v3 para **CARE v6 `15846963`**; inclusão de `ARCANA`, `Transformer` e `ignore_normal_index=True` no WF-A); clonados `EnergyFaultDetector` e `OpenWindSCADA`; extraídos os 22 datasets reais do Wind Farm A + 5 samples leves; baixados e convertidos em `.md` os 8 artigos Open Access essenciais via subagentes; criados `wind_farms_registry.yaml`, `schemas.py`, 5 FMEAs (`FMEA-00..04`) e testes iniciais `pytest` + `ruff` verdes. |
