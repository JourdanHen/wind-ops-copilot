---
doc_id: FMEA-05
subsystem_key: CONVERTER_COOLING
rds_pp_code: MKY10
domain: Power Electronics & VCS Cooling
primary_tags: [sensor_8_avg, sensor_9_avg, sensor_10_avg, sensor_20_avg, sensor_21_avg, sensor_35_avg, sensor_36_avg, sensor_37_avg]
version: "1.0"
---

# FMEA-05 — Conversor de Potência (IGBTs) e Circuito de Arrefecimento VCS (`MKY10`)

## 1. Mecanismo Físico de Falha e Assinatura SCADA + ARCANA
O conversor de potência (retificador lado rotor + inversor lado rede com módulos IGBT) e seu circuito de arrefecimento líquido VCS controlam a conversão AC–DC–AC sob alta corrente e comutação térmica contínua:
- **1.1 Assinatura Primária ARCANA (`sensor_10_avg`, `sensor_21_avg`, `sensor_35_avg..37_avg`):** Elevação persistente da temperatura da água/glicol de arrefecimento VCS (`sensor_10_avg`), dos *drivers* IGBT lado rotor (`sensor_35_avg..37_avg`) ou lado rede (`sensor_21_avg`) e/ou das bobinas de choque (`sensor_8_avg`), descolada da potência ativa gerada (`power_30_avg`) e da temperatura ambiente (`sensor_0_avg`).
- **1.2 Diagnóstico Diferencial:** Aquecimento uniforme nos três módulos IGBT + água VCS (`sensor_10_avg`) aponta perda de capacidade térmica no circuito de arrefecimento (bomba, trocador obstruído, nível baixo de glicol ou vazamento). Aquecimento isolado em uma única fase IGBT (`sensor_35`, `36` ou `37`) sugere degradação local de pasta térmica, conexão de barramento ou falha de *driver*/sensor PT100.

## 2. Criticidade e Benchmark Econômico de O&M (Carroll et al., 2016)
- **Severidade Padrão:** **`HIGH`** (escalando para **`CRITICAL`** em desequilíbrio térmico abrupto de fase IGBT ou perda total de circulação VCS).
- **Custo e Esforço Empírico:** A substituição completa do conversor/módulos (*Major Replacement*) custa em média **`€ 13.000`** (`57 horas`), enquanto uma intervenção preventiva planejada (*Minor/Major Repair* — limpeza de radiador, reposição de fluido VCS, troca de bomba/válvula ou substituição de módulo único) custa entre **`€ 240` e `€ 5.300`** (`7 a 14 horas`, `2 técnicos`).

## 3. Travas de Segurança e Plano de Ação de O&M
- **3.1 [FMEA-05 §3.1]** **TRAVA DE SEGURANÇA CRÍTICA (ENERGIA ELÉTRICA E BARRAMENTO DC):** **PROIBIDO** abrir gabinetes do conversor IGBT ou desconectar barramentos/sensores sem desenergização total (LOTO BT/MT), teste de ausência de tensão e **tempo obrigatório de descarga dos capacitores do barramento DC** (verificar `0 V DC` com multímetro homologado e EPI contra arco elétrico).
- **3.2 [FMEA-05 §3.2]** Inspecionar nível e pressão do circuito VCS, verificar vazamentos em mangueiras/juntas, testar operação da bomba de circulação e checar obstrução externa das aletas do radiador de arrefecimento.
- **3.3 [FMEA-05 §3.3]** Avaliar condutividade, pH e presença de partículas/degradação no fluido água-glicol VCS (após *retrofit* ou troca de fluido, registrar evento no logbook para recalibração do NBM conforme `FMEA-00 §2.2`).
- **3.4 [FMEA-05 §3.4]** Executar inspeção termográfica nos terminais de potência, bobinas de choque (`sensor_8_avg`), placa VCP (`sensor_9_avg`) e barramento (`sensor_20_avg`), aferindo os PT100 antes do retorno à geração nominal.
