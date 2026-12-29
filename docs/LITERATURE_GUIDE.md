# Guia Enxuto de Literatura Científica — Wind Ops Copilot (*Somente o Necessário*)

Este guia reúne **apenas os 8 trabalhos científicos essenciais (100% Open Access)** que fundamentam diretamente cada equação, regra de pré-processamento, política de alarme, FMEA e contrato de Agente LLM do projeto — sem bibliografia decorativa.

> **Tudo já está baixado e convertido no projeto:**
> - Os **8 PDFs completos** estão salvos localmente em `docs/references/academic_pdfs/papers/` (ignorados no Git para manter o repositório leve).
> - As **8 sínteses técnicas profundas em Markdown (`.md`)** — com equações, tabelas de benchmark e lições por camada — estão versionadas em [`docs/references/academic_md/`](references/academic_md/README.md).
> - O catálogo complementar da comunidade com +170 publicações em SCADA eólico (`OpenWindSCADA`) está salvo em `docs/references/care_official/OPENWINDSCADA_CATALOG.md`.

---

## 1. Mapa dos 8 Trabalhos Essenciais por Camada da Arquitetura

### Bloco A — Benchmark Oficial, NBM Autoencoder e Causa Raiz ARCANA (Fundação Matemática)

| Prioridade | Síntese `.md` Versionada | Obra Original (DOI) | O que governa diretamente no nosso código |
| :---: | :--- | :--- | :--- |
| **P0** | [`01_gueck_2024_care_to_compare_benchmark.md`](references/academic_md/01_gueck_2024_care_to_compare_benchmark.md) | **Gück, Roelofs & Faulstich (2024)** — *CARE to Compare: A Real-World Benchmark Dataset for Early Fault Detection in Wind Turbine Data.* **Data (MDPI)**, 9(12), 138. [doi:10.3390/data9120138](https://doi.org/10.3390/data9120138) | Define a estrutura dos 95 sub-datasets, o **Algoritmo 1 (`Criticality`, limiar `72`)**, as 4 métricas ($C, A, R, E$), o **peso dobrado (`2x`) em `Accuracy`** e o baseline oficial do Autoencoder (`CARE = 0,66`). |
| **P0** | [`02_roelofs_2021_arcana_autoencoder_rca.md`](references/academic_md/02_roelofs_2021_arcana_autoencoder_rca.md) | **Roelofs, Lutz, Faulstich & Vogt (2021)** — *Autoencoder-based anomaly root cause analysis for wind turbines.* **Energy and AI**, 4, 100065. [doi:10.1016/j.egyai.2021.100065](https://doi.org/10.1016/j.egyai.2021.100065) | Prova o efeito *smearing* do erro de reconstrução bruto e introduz a perda esparsa **ARCANA** ($(1-\alpha)\frac{1}{2}\|x_c - \text{AE}(x_c)\|_2 + \alpha\|x_{\text{bias}}\|_1$, $\alpha = 0,8$) e o score de Mahalanobis, validados na planta EDP (base do Wind Farm A). |

---

### Bloco B — Governança Anti-Leakage no CARE v6, Limpeza SCADA e Persistência de Alarme

| Prioridade | Síntese `.md` Versionada | Obra Original (DOI) | O que governa diretamente no nosso código |
| :---: | :--- | :--- | :--- |
| **P0** | [`04_liu_2026_leakage_controlled_care_v6_benchmark.md`](references/academic_md/04_liu_2026_leakage_controlled_care_v6_benchmark.md) | **Liu, Chen & Wang (2026)** — *Chronologically calibrated PCA for wind-turbine SCADA health monitoring: a leakage-controlled CARE v6 benchmark.* **Wind Energy Science Discussions**. [doi:10.5194/wes-2026-145](https://doi.org/10.5194/wes-2026-145) | Define o protocolo *anti-leakage* sobre o **CARE v6 (`zenodo.15846963`)**: separação cronológica `80% fit / 20% calibração` apenas em `status_type_id in {0, 2}` e alerta contra limiares globais excessivamente conservadores no Wind Farm A. |
| **P0** | [`03_letzgus_2020_nbm_changepoint_wind_scada.md`](references/academic_md/03_letzgus_2020_nbm_changepoint_wind_scada.md) | **Letzgus, S. (2020)** — *Change-point detection in wind turbine SCADA data for robust condition monitoring with normal behaviour models.* **Wind Energy Science**, 5, 1375–1397. [doi:10.5194/wes-5-1375-2020](https://doi.org/10.5194/wes-5-1375-2020) | Quantifica em 600 sinais SCADA que `33%` das séries (`>50%` em Gearbox) sofrem *change-points* por manutenção/sensor. Fundamenta o `FMEA-00 §2.2` e a normalização física por potência, RPM e $T_{\text{amb}}$. |
| **P1** | [`05_nogueira_2026_persistence_alarm_confirmation_wind.md`](references/academic_md/05_nogueira_2026_persistence_alarm_confirmation_wind.md) | **Nogueira et al. (2026 — Poli-USP)** — *Anomaly Detection in Wind Turbines: Persistence-Based Alarm Confirmation for False-Alarm Mitigation and Detection-Latency Trade-Offs.* **Sensors (MDPI)**, 26(12), 3896. [doi:10.3390/s26123896](https://doi.org/10.3390/s26123896) | Analisa na turbina T07 da EDP (Wind Farm A) o *trade-off* entre mitigação de falsos alarmes e perda de falhas graduais intermitentes, justificando o uso do contador acumulativo `Criticality` + histerese `ISA-18.2` em vez de *flip-flop* consecutivo rígido. |

---

### Bloco C — Física de Falha, Custos Empíricos de O&M e Agentes LLM em Confiabilidade Eólica

| Prioridade | Síntese `.md` Versionada | Obra Original (DOI) | O que governa diretamente no nosso código |
| :---: | :--- | :--- | :--- |
| **P0** | [`07_carroll_2016_wind_turbine_om_failure_costs.md`](references/academic_md/07_carroll_2016_wind_turbine_om_failure_costs.md) | **Carroll, McDonald & McMillan (2016)** — *Failure rate, repair time and unscheduled O&M cost analysis of offshore wind turbines.* **Wind Energy**, 19(6), 1107–1119. [doi:10.1002/we.1887](https://doi.org/10.1002/we.1887) | Fornece os números reais (`1.768` turbinas-ano) usados nos nossos FMEAs e no `WorkOrderDraft`: taxas de falha $\lambda$, horas de reparo, nº de técnicos e custos de material (`€ 230.000` Gearbox, `€ 70.000` Transformador, `€ 60.000` Gerador, `€ 14.000` Pitch/Hidráulico). |
| **P1** | [`06_jia_2026_drivetrain_scada_om_review.md`](references/academic_md/06_jia_2026_drivetrain_scada_om_review.md) | **Jia et al. (2026)** — *AI-Driven Fault Detection and O&M for Wind Turbine Drivetrains: A Review of SCADA, CMS and Digital Twin Integration.* **Energies (MDPI)**, 19(5), 1370. [doi:10.3390/en19051370](https://doi.org/10.3390/en19051370) | Consolida os mecanismos físicos e assinaturas térmicas/elétricas em SCADA 10-min de multiplicadoras, mancais HSS e rolamentos de gerador para nossos documentos `FMEA-01` e `FMEA-02`. |
| **P0** | [`08_malyi_2026_llm_wind_maintenance_fmea.md`](references/academic_md/08_malyi_2026_llm_wind_maintenance_fmea.md) | **Malyi, Shek, McDonald & Biscaya (2026)** — *Wind Turbine Maintenance Log Labelling Framework: LLM-Driven Data Correction and Enrichment via Semantic Extraction of Reliability Intelligence.* **arXiv:2605.31281**. [doi:10.48550/arXiv.2605.31281](https://doi.org/10.48550/arXiv.2605.31281) | Fundamenta diretamente a **Camada 3 (Copiloto O&M)**: codificação hierárquica **RDS-PP**, cadeia causal `Sintoma → Mecanismo → Causa → Ação`, contratos JSON/`Pydantic` estritos e *guardrails* determinísticos anti-alucinação. |

---

## 2. Roteiro Rápido de Leitura (~4 horas antes de implementar `M1`–`M4`)

1. **Benchmark e Pré-processamento (`M1` e `M2` — ~1h30):** Ler [`01_gueck_2024`](references/academic_md/01_gueck_2024_care_to_compare_benchmark.md) + [`04_liu_2026`](references/academic_md/04_liu_2026_leakage_controlled_care_v6_benchmark.md) + [`03_letzgus_2020`](references/academic_md/03_letzgus_2020_nbm_changepoint_wind_scada.md).
2. **ARCANA e Gate de Persistência (`M3` — ~1h):** Ler [`02_roelofs_2021`](references/academic_md/02_roelofs_2021_arcana_autoencoder_rca.md) + [`05_nogueira_2026`](references/academic_md/05_nogueira_2026_persistence_alarm_confirmation_wind.md).
3. **FMEAs, Custos de O&M e Agente RAG (`M4` e `M5` — ~1h30):** Ler [`07_carroll_2016`](references/academic_md/07_carroll_2016_wind_turbine_om_failure_costs.md) + [`06_jia_2026`](references/academic_md/06_jia_2026_drivetrain_scada_om_review.md) + [`08_malyi_2026`](references/academic_md/08_malyi_2026_llm_wind_maintenance_fmea.md).
