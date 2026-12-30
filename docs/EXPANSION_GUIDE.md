# Guia de Expansão *Plug-and-Play* — Novos Subsistemas e Parques Offshore (`WF-B` / `WF-C`)

O **Wind Ops Copilot** foi arquitetado sob o princípio *Open/Closed* em torno de um catálogo declarativo único ([`configs/wind_farms_registry.yaml`](../configs/wind_farms_registry.yaml)) e de uma base FMEA em Markdown ([`knowledge_base/fmea/`](../knowledge_base/fmea/)).

Você pode expandir o sistema para **novos subsistemas** (ex.: `CONVERTER_COOLING` / `MKY10`) ou para os **parques offshore alemães do CARE to Compare v6 (`Wind Farm B` e `Wind Farm C`)** com **zero alteração no código-fonte** das 4 camadas.

---

## 1. Como Ativar um Novo Subsistema (Ex.: `CONVERTER_COOLING` — `MKY10`)

1. **Crie o documento FMEA** em `knowledge_base/fmea/FMEA-05-Conversor-VCS.md` seguindo [`_TEMPLATE-FMEA-Novo-Subsistema.md`](../knowledge_base/fmea/_TEMPLATE-FMEA-Novo-Subsistema.md), contendo:
   - Frontmatter YAML com `doc_id: FMEA-05`, `subsystem_key: CONVERTER_COOLING`, `rds_pp_code: MKY10` e `primary_tags: [sensor_10_avg, sensor_8_avg, sensor_9_avg, ...]`.
   - Cláusula de trava de segurança `- **3.1 [FMEA-05 §3.1]** ...` e checklist `- **3.2..3.4**`.
2. **Ative o subsistema no YAML** (`configs/wind_farms_registry.yaml`):
   ```yaml
   CONVERTER_COOLING:
     enabled: true
     fmea_file: "FMEA-05-Conversor-VCS.md"
   ```
3. **Efeito automático em todas as camadas:**
   - `ArcanaExplainer.infer_subsystem()` passa a pontuar os sensores primários de `CONVERTER_COOLING` automaticamente.
   - `HybridFmeaIndex()` indexa `FMEA-05-*.md` automaticamente via `glob("FMEA-*.md")`.
   - `WindOpsCopilot.diagnose()` gera `CopilotDiagnosticReport` + `WorkOrderDraft` com `rds_pp_code: MKY10`, horas e custo evitado (`€ 13.000`, Carroll et al., 2016) e citações verificadas.

---

## 2. Como Expandir para os Parques Offshore `Wind Farm B` e `Wind Farm C`

Os parques offshore do CARE to Compare v6 possuem `257` colunas (`WF-B`, 15 eventos) e `957` colunas (`WF-C`, 58 eventos) com **alta taxa de corrupção em estatísticas `Min/Max/Std`** (`> 50%` dos sensores no `WF-B`). O registry já carrega as regras oficiais de governança:

1. **Extraia os datasets do parque desejado** para `data/raw/CARE_To_Compare/Wind Farm B/` (ou `Wind Farm C/`) mantendo `event_info.csv`, `feature_description.csv` e `datasets/*.csv`.
2. **Ative o parque no YAML** (`configs/wind_farms_registry.yaml`):
   ```yaml
   wind_farms:
     B:
       enabled: true
       prefer_avg_statistics_only: true   # Seleciona apenas colunas *_avg automaticamente
       ignore_normal_index_in_eval: false # No WF-B/C, status_type_id é respeitado na avaliação CARE
   ```
3. **Rode o loader e o benchmark** passando `wind_farm="B"` (ou `"C"`):
   - `load_event_chronological_split(..., wind_farm="B")` aplica automaticamente `statistics=("avg",)` e constrói `prediction_normal_mask` a partir de `status_type_id in {0, 2}`.
   - `ScadaPreprocessor` descarta automaticamente canais com `> 20% NaN` ou variância zero no bloco `fit` sem vazamento da janela de predição.

---

## 3. Verificação Automatizada

A expansibilidade *plug-and-play* é garantida em CI por [`tests/test_plug_and_play_expansion.py`](../tests/test_plug_and_play_expansion.py), que habilita `CONVERTER_COOLING` + um novo `FMEA-05` e `Wind Farm B` em diretório temporário e valida o fluxo completo `Registry → ARCANA → Hybrid RAG → WindOpsCopilot` sem tocar em uma única linha de código da biblioteca.
