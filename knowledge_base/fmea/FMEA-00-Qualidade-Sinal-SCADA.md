---
doc_id: FMEA-00
subsystem_key: NORMAL
rds_pp_code: WT-00
domain: SCADA Data Quality & Change-Point Governance
primary_tags: [wind_speed_3_avg, power_30_avg, sensor_5_avg, sensor_31_std, sensor_0_avg, status_type_id]
version: "1.0"
---

# FMEA-00 — Governança de Qualidade de Sinal SCADA, Regimes Operacionais e Change-Points

## 1. Assinatura de Operação Saudável e Regimes SCADA (10 min)
Em turbinas eólicas multi-MW monitoradas a cada `10 minutos`, desvios numéricos brutos nem sempre indicam degradação física de componente:
- **1.1 Regimes de Operação (`status_type_id`):** Apenas `status_type_id == 0` (*Normal Operation*) e `status_type_id == 2` (*Idling*) representam comportamento nominal para ajuste do Modelo de Comportamento Normal (**NBM**). Estados `1` (*Derated/Curtailment*), `3` (*Service*), `4` (*Downtime*) e `5` (*Other*) refletem restrições externas ou intervenções.
- **1.2 Descontinuidade Angular (`0° ≡ 360°`):** Variáveis circulares (`sensor_1` direção absoluta do vento, `sensor_2` direção relativa, `sensor_5` ângulo de *pitch* e `sensor_42` direção da nacele) sofrem *angle wrapping*. Saltos numéricos entre `359°` e `1°` são fisicamente nulos e devem ser projetados em $(\sin \theta, \cos \theta)$ antes da inferência.
- **1.3 Inconsistências Conhecidas em Estatísticas `Min / Max / Std` (CARE v6):** No Wind Farm A, `sensor_31` (*Grid reactive power*) e `sensor_5` (*Pitch angle*) apresentam valores implausíveis documentados em `Min`, `Max` e `Std` (ex.: `Min > Avg`, `Max < Avg` ou `Std` acima do limite matemático). As médias de 10 minutos (`_avg`) são a referência primária confiável.

## 2. Triagem de Falsos Alarmes e Change-Points Pós-Manutenção
- **2.1 [FMEA-00 §2.1]** Antes de emitir Ordem de Serviço corretiva, verificar `ScadaQualityStatus`: se a anomalia for dominada exclusivamente por canais `_min`, `_max`, `_std` com `Avg` estável, ou por sensores com `> 20%` de `NaN` / variância zero (*frozen sensor*), classificar como **Anomalia de Instrumentação/Aquisição SCADA** (inspeção remota de PLC/gateway, sem mobilização mecânica).
- **2.2 [FMEA-00 §2.2]** Conforme demonstrado por Letzgus (2020) e Roelofs et al. (2021), cerca de `33%` dos canais SCADA (e `> 50%` em caixas de engrenagens) apresentam *change-points* permanentes após manutenções programadas (troca de fluido de arrefecimento, recarga de óleo, *retrofit* de sensor ou atualização de controle). Se o degrau no erro NBM coincidir imediatamente com retorno de `status_type_id == 3` (*Service*) e estabilizar em novo patamar sem tendência ascendente ($\Delta T / \Delta t \approx 0$), recomendar **recalibração/retreino do NBM** em vez de intervenção de campo.
- **2.3 [FMEA-00 §2.3]** Verificar coerência ambiental cruzando `sensor_0_avg` (*Ambient temperature*) e `wind_speed_3_avg` com turbinas vizinhas do mesmo parque para descartar ondas de calor sazonais ou erro de anemômetro congelado/descalibrado.
