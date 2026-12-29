---
doc_id: FMEA-02
subsystem_key: GENERATOR_BEARING
rds_pp_code: MKA10
domain: Electrical Machine & Bearings
primary_tags: [sensor_13_avg, sensor_14_avg, sensor_15_avg, sensor_16_avg, sensor_17_avg, sensor_18_avg, sensor_19_avg]
version: "1.0"
---

# FMEA-02 — Degradação nos Rolamentos do Gerador (`MKA10` — Drive-End & Non-Drive-End Bearings)

## 1. Mecanismo Físico de Falha e Assinatura SCADA + ARCANA
Os rolamentos do gerador operam em alta rotação (`sensor_18_avg`, tipicamente `1.000–1.800 rpm` em turbinas DFIG/indução com caixa multiplicadora) e estão sujeitos a falha de lubrificação a graxa, desalinhamento eixo rápido–gerador e correntes parasitas de eixo (*Electrical Discharge Machining — EDM*):
- **1.1 Assinatura Primária ARCANA (`sensor_13_avg`, `sensor_14_avg`):** Desvio persistente na temperatura do mancal **Drive-End (`sensor_13_avg` — lado acoplamento)** ou **Non-Drive-End (`sensor_14_avg` — lado oposto/anéis coletores)**, frequentemente acompanhado por divergência crescente na diferença $|T_{\text{DE}} - T_{\text{NDE}}|$ sob mesma rotação `sensor_18_avg`.
- **1.2 Diagnóstico Diferencial (Mancal vs. Estator/Arrefecimento):** Se `sensor_13_avg` ou `sensor_14_avg` lideram as importâncias ARCANA enquanto as três fases do estator (`sensor_15_avg`, `sensor_16_avg`, `sensor_17_avg`) permanecem equilibradas e próximas da curva nominal, a falha é localizada no rolamento/lubrificação. Se estator, câmara de anéis coletores (`sensor_19_avg`) e ambos os mancais sobem simultaneamente, investigar ventiladores/trocador de arrefecimento do gerador.

## 2. Criticidade e Benchmark Econômico de O&M (Carroll et al., 2016)
- **Severidade Padrão:** **`HIGH`** (escalando para **`CRITICAL`** se $T_{\text{bearing}}$ exceder a tendência normal em `> 10 °C` ou apresentar saltos térmicos repetidos).
- **Frequência e Custo Empírico:** O gerador responde por `12,1%` de todas as falhas da turbina, sendo **problemas em anéis coletores (`31,1%`)**, **rolamentos (`11,6%`)** e **tubulações de graxa (`7,9%`)** os três modos dominantes. A troca completa do gerador (*Major Replacement*) custa em média **`€ 60.000`** (`81 horas`, `7,9 técnicos`), enquanto a substituição preventiva de rolamentos / reparo do sistema de relubrificação (*Major/Minor Repair*) custa **`€ 160` a `€ 3.500`** (`7 a 24 horas`, `2,2 a 2,7 técnicos`).

## 3. Travas de Segurança e Plano de Ação de O&M
- **3.1 [FMEA-02 §3.1]** **TRAVA DE INTEGRIDADE E SEGURANÇA:** **PROIBIDO** injetar excesso descontrolado de graxa manual (*over-greasing*) com o gerador em rotação sem antes verificar o coletor de graxa usada e a integridade das vedações labirinto: o excesso de graxa eleva o atrito viscoso (*churning*), agrava o pico térmico do mancal e pode contaminar os enrolamentos do estator/anéis coletores com risco de curto-circuito e incêndio na nacele. Executar desenergização elétrica (LOTO do disjuntor do gerador/conversor) e travamento do rotor antes da intervenção.
- **3.2 [FMEA-02 §3.2]** Inspecionar a unidade automática de lubrificação e as **tubulações de distribuição de graxa** (`7,9%` das falhas de gerador): verificar reservatório vazio, linha rompida/entupida por graxa ressecada ou distribuidor progressivo travado nos pontos DE (`sensor_13`) e NDE (`sensor_14`).
- **3.3 [FMEA-02 §3.3]** Coletar medição pontual de vibração/envelope acústico nos mancais DE e NDE (detecção de *fluting*/estrias por corrente elétrica de eixo e defeitos BPFO/BPFI) e inspecionar a escova/anel de aterramento do eixo do rotor e a câmara de anéis coletores (`sensor_19_avg`).
- **3.4 [FMEA-02 §3.4]** Checar o alinhamento a laser do acoplamento flexível entre o eixo de alta velocidade da multiplicadora e o eixo do gerador, além da limpeza dos dutos/ventiladores de arrefecimento do gerador.
