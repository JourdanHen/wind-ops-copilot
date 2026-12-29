---
doc_id: FMEA-XX
subsystem_key: NEW_SUBSYSTEM_KEY
rds_pp_code: XXX00
domain: Subsystem Domain
primary_tags: [sensor_x_avg, sensor_y_avg]
version: "1.0"
---

# FMEA-XX — Título do Subsistema (`RDS-PP` — Nome em Inglês)

## 1. Mecanismo Físico de Falha e Assinatura SCADA + ARCANA
- **1.1 Assinatura Primária ARCANA:** Descrever os sensores que lideram a atribuição esparsa `x_bias` do ARCANA e o horizonte típico de antecedência.
- **1.2 Diagnóstico Diferencial:** Como separar degradação real do componente de variações normais de regime (`wind_speed`, `power`, `ambient_temp`) ou falhas de instrumentação (`FMEA-00`).

## 2. Criticidade e Benchmark Econômico de O&M
- **Severidade Padrão:** `MEDIUM` | `HIGH` | `CRITICAL`
- **Custo e Esforço Empírico (Carroll et al., 2016):** Custo de *Major Replacement* (€) evitado vs. custo e horas de *Minor/Major Repair* planejado.

## 3. Travas de Segurança e Plano de Ação de O&M
- **3.1 [FMEA-XX §3.1]** **TRAVA DE SEGURANÇA OBRIGATÓRIA:** Condições de bloqueio LOTO / energia armazenada / proibição operacional antes da intervenção.
- **3.2 [FMEA-XX §3.2]** Primeira verificação diagnóstica de campo.
- **3.3 [FMEA-XX §3.3]** Ensaio instrumental / inspeção física especializada.
- **3.4 [FMEA-XX §3.4]** Critério de retorno seguro à operação e registro RDS-PP no CMMS.
