---
doc_id: FMEA-04
subsystem_key: TRANSFORMER
rds_pp_code: BAA10
domain: High-Voltage Electrical System & Grid Connection
primary_tags: [sensor_38_avg, sensor_39_avg, sensor_40_avg, sensor_23_avg, sensor_24_avg, sensor_25_avg, power_30_avg]
version: "1.0"
---

# FMEA-04 — Anomalia Térmica e Elétrica no Transformador de Potência (`BAA10` — HV Transformer)

## 1. Mecanismo Físico de Falha e Assinatura SCADA + ARCANA
O transformador elevador da turbina (tipicamente a seco encapsulado em resina epóxi na nacele ou base da torre, convertendo `690 V` para média/alta tensão `20–36 kV`) apresenta baixa frequência anual de falhas, porém **consequência severa de indisponibilidade, custo de reposição e risco de arco elétrico/incêndio**:
- **1.1 Assinatura Primária ARCANA (`sensor_38_avg`, `sensor_39_avg`, `sensor_40_avg`):** Elevação anômala de temperatura nas fases **L1 (`sensor_38_avg`)**, **L2 (`sensor_39_avg`)** e/ou **L3 (`sensor_40_avg`)** da célula do transformador de alta tensão (*HV Transformer*), descolando da relação quadrática normal com as correntes de carga trifásicas (`sensor_23_avg`, `sensor_24_avg`, `sensor_25_avg`) e potência ativa (`power_30_avg`).
- **1.2 Diagnóstico Diferencial (Assimetria de Fase vs. Arrefecimento da Célula):**
  - **Desequilíbrio térmico localizado em uma única fase** (ex.: $|T_{L2} - \text{média}(T_{L1}, T_{L3})| > 8\,^\circ\text{C}$ com correntes equilibradas): forte indício de **conexão frouxa/oxidação em barramento ou terminal AT/BT** (*hot spot* por resistência de contato $I^2 R$), degradação inter-espiras do isolamento em resina ou deriva de sensor PT100 da fase.
  - **Aquecimento simétrico nas 3 fases (`L1, L2, L3` subindo juntas):** falha de ventilação forçada / exaustão da célula do transformador (filtros de ar obstruídos por salinidade/poeira, falha de ventilador ou *damper* travado — exatamente como documentado nas notas de revisão do CARE v6 para eventos de *high temperature in transformer cell*).

## 2. Criticidade e Benchmark Econômico de O&M (Carroll et al., 2016)
- **Severidade Padrão:** **`CRITICAL`** (risco de falha dielétrica irreversível, arco interno e incêndio).
- **Custo Empírico de O&M:** Uma substituição completa de transformador (*Major Replacement*) tem custo médio de material de **`€ 70.000`** (4º componente mais caro de todo o aerogerador, logo atrás de Gearbox, Cubo e Pás!), enquanto uma manutenção corretiva planejada (*Minor/Major Repair* — reaperto termográfico de conexões, reparo de ventilação da célula ou troca de sensor/ventilador) custa entre **`€ 95` e `€ 2.300`** (`7 a 26 horas`, `2,5 a 3,4 técnicos`).

## 3. Travas de Segurança e Plano de Ação de O&M
- **3.1 [FMEA-04 §3.1]** **TRAVA CRÍTICA DE ALTA TENSÃO (NR-10 / IEC 61400 / LOTO AT):** **ESTRITAMENTE PROIBIDO** abrir portas ou grades de proteção da célula do transformador AT/MT com o circuito energizado ou imediatamente após a abertura sem sequência completa de segurança em Média/Alta Tensão: **(1)** abertura e bloqueio (LOTO) dos disjuntores de BT e seccionadora/disjuntor de MT (`20–36 kV`), **(2)** teste de ausência de tensão com detector homologado, **(3)** **aterramento temporário trifásico** de ambos os lados (AT e BT) para descarga capacitiva residual, e **(4)** uso obrigatório de EPI contra arco elétrico (*Arc-Flash*) por equipe habilitada em AT.
- **3.2 [FMEA-04 §3.2]** Antes da desenergização (através de janela de inspeção infravermelha segura / visor IR da célula, se disponível) ou em ensaio controlado, realizar **inspeção termográfica** nos terminais de BT (`sensor_20_avg` busbar) e conexões de AT das fases L1, L2 e L3 para localizar pontos quentes de contato.
- **3.3 [FMEA-04 §3.3]** Com a célula desenergizada, bloqueada e aterrada, inspecionar e limpar filtros de admissão/exaustão de ar da sala do transformador, testar acionamento dos ventiladores de arrefecimento forçado da célula, verificar torque dos barramentos e checar trincas, fuligem ou *tracking* superficial de descargas parciais no encapsulamento epóxi das bobinas.
- **3.4 [FMEA-04 §3.4]** Executar medição de resistência ôhmica dos enrolamentos, resistência de isolamento (Megôhmetro) e aferição dos sensores PT100 (`sensor_38`, `sensor_39`, `sensor_40`) no relé de proteção térmica antes da reenergização.
