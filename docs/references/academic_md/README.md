# Acervo Acadêmico Essencial em Markdown (`docs/references/academic_md/`)

Esta pasta contém as **8 sínteses técnicas estruturadas em Markdown (`.md`)** geradas a partir da bibliografia **100% Open Access e estritamente necessária** para fundamentar a matemática, a física de aerogeradores e a engenharia de Agentes LLM + Hybrid RAG do **Wind Ops Copilot**.

## Por que apenas estes 8 trabalhos? (Curadoria *Signal-Over-Noise*)

Em vez de acumular dezenas de artigos redundantes, selecionamos **exatamente os trabalhos canônicos e de fronteira (2016–2026)** que governam cada decisão técnica das 4 camadas do projeto. Os PDFs originais (`~32 MB`) ficam em `docs/references/academic_pdfs/papers/` (ignorados pelo `.gitignore`), enquanto estas sínteses `.md` são leves, versionadas no GitHub e estruturadas com **frontmatter YAML padronizado** para leitura imediata por humanos e agentes de IA.

---

## Índice dos 8 Trabalhos Essenciais por Prioridade e Camada

| Arquivo `.md` | Autores (Ano — Periódico/Inst.) | Papel Direto no Wind Ops Copilot | Camadas |
| :--- | :--- | :--- | :--- |
| [`01_gueck_2024_care_to_compare_benchmark.md`](01_gueck_2024_care_to_compare_benchmark.md) | **Gück, Roelofs & Faulstich (2024 — Fraunhofer IEE, MDPI *Data*)** | **Artigo fundador do dataset e do CARE Score** ($C, A, R, E$, peso dobrado em `Accuracy` e Algoritmo 1 de `Criticality` com limiar `72`). | `replay`, `detection`, `ui` |
| [`02_roelofs_2021_arcana_autoencoder_rca.md`](02_roelofs_2021_arcana_autoencoder_rca.md) | **Roelofs, Lutz, Faulstich & Vogt (2021 — Fraunhofer IEE, *Energy and AI*)** | **Artigo fundador do ARCANA**: NBM Autoencoder + distância de Mahalanobis + otimização esparsa $L_2 + L_1$ ($\alpha=0,8$) eliminando o espalhamento de erro (*smearing*). | `detection`, `agent_rag`, `ui` |
| [`03_letzgus_2020_nbm_changepoint_wind_scada.md`](03_letzgus_2020_nbm_changepoint_wind_scada.md) | **Letzgus (2020 — TU Berlin / `OpenWindSCADA`, *Wind Energy Science*)** | **Limpeza de treino para NBM**: prova que `33%` dos sinais SCADA (`>50%` na Gearbox) sofrem *change-points* por manutenção/deriva e define normalização física por potência, RPM e $T_{\text{amb}}$. | `replay`, `detection`, `agent_rag` |
| [`04_liu_2026_leakage_controlled_care_v6_benchmark.md`](04_liu_2026_leakage_controlled_care_v6_benchmark.md) | **Liu, Chen & Wang (2026 — *Wind Energy Science Discussions*)** | **Governança *anti-leakage* no CARE v6 (`zenodo.15846963`)**: calibração cronológica disjunta `80/20` em `status_type_id in {0, 2}` e alerta sobre subdetecção no Wind Farm A sob limiar global rígido. | `replay`, `detection` |
| [`05_nogueira_2026_persistence_alarm_confirmation_wind.md`](05_nogueira_2026_persistence_alarm_confirmation_wind.md) | **Nogueira et al. (2026 — Poli-USP, MDPI *Sensors*)** | **Política de confirmação de alarme por persistência** validada na turbina T07 da EDP (base do Wind Farm A), demonstrando o *trade-off* falso-alarme vs. atraso/perda em degradações intermitentes. | `detection`, `agent_rag`, `ui` |
| [`06_jia_2026_drivetrain_scada_om_review.md`](06_jia_2026_drivetrain_scada_om_review.md) | **Jia et al. (2026 — MDPI *Energies*)** | **Física de falha do Drivetrain**: assinaturas térmicas/elétricas em SCADA 10-min para Gearbox, rolamentos do gerador, enrolamentos e lubrificação integradas a O&M. | `detection`, `agent_rag`, `ui` |
| [`07_carroll_2016_wind_turbine_om_failure_costs.md`](07_carroll_2016_wind_turbine_om_failure_costs.md) | **Carroll, McDonald & McMillan (2016 — Strathclyde, *Wind Energy*)** | **Base empírica de O&M (`1.768` turbinas-ano)**: taxas de falha $\lambda$, tempos de reparo, equipes e custos reais (`€ 230k` Gearbox, `€ 70k` Trafo, `€ 60k` Gerador, `€ 14k` Hidráulico) que ancoram nossos FMEAs e cálculo de ROI. | `agent_rag`, `ui` |
| [`08_malyi_2026_llm_wind_maintenance_fmea.md`](08_malyi_2026_llm_wind_maintenance_fmea.md) | **Malyi, Shek, McDonald & Biscaya (2026 — Edinburgh, *arXiv:2605.31281*)** | **LLMs em Confiabilidade Eólica**: estruturação semântica `Sintoma → Mecanismo → Causa → Ação`, códigos RDS-PP, validação estrita de schema JSON e *guardrails* anti-alucinação. | `agent_rag`, `ui` |

---

## Como Agentes de IA Devem Consultar esta Pasta

1. Filtre pelo **frontmatter YAML** (`relevant_project_layers`, `subsystems_covered`, `methods_defined`) antes de implementar ou revisar qualquer módulo em `src/wind_ops_copilot/`.
2. Consulte sempre a seção de **Lições Diretas para o Projeto Eólico** ao final de cada nota para respeitar as regras *anti-leakage*, o tratamento de `status_type_id` específico do Wind Farm A (`ignore_normal_index=True` na avaliação) e os contratos FMEA/RDS-PP.
