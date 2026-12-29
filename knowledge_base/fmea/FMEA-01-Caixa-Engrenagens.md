---
doc_id: FMEA-01
subsystem_key: GEARBOX
rds_pp_code: MDK10
domain: Drivetrain & Lubrication
primary_tags: [sensor_11_avg, sensor_12_avg, sensor_52_avg, sensor_18_avg, power_30_avg, sensor_0_avg]
version: "1.0"
---

# FMEA-01 — Degradação Térmica e Mecânica na Caixa de Engrenagens (`MDK10` — Gearbox & HSS Bearing)

## 1. Mecanismo Físico de Falha e Assinatura SCADA + ARCANA
A caixa multiplicadora (*Gearbox*, tipicamente estágio planetário + estágios helicoidais de velocidade intermediária e alta) concentra o maior impacto financeiro e logístico de O&M em aerogeradores:
- **1.1 Assinatura Primária ARCANA (`sensor_11_avg`, `sensor_12_avg`):** Elevação gradual e sustentada da temperatura do mancal do eixo de alta velocidade (*High-Speed Shaft Bearing* — `sensor_11_avg`) e/ou da temperatura do óleo lubrificante no cárter (`sensor_12_avg`), tipicamente `5 a 21 dias` antes do desarme por sobretemperatura.
- **1.2 Desacoplamento de Carga e Ambiente:** Ao contrário do aquecimento normal em potência nominal (`power_30_avg` alto e `sensor_0_avg` elevado), a degradação real exibe aumento do diferencial térmico $\Delta T_{\text{HSS}} = T_{\text{sensor\_11}} - T_{\text{sensor\_0}}$ para a mesma faixa de potência e rotação (`sensor_52_avg`, `sensor_18_avg`), causada por micro-*pitting*, fadiga subsuperficial de pistas/rolos, obstrução de filtro de óleo ou degradação da válvula termostática do trocador de calor.

## 2. Criticidade e Benchmark Econômico de O&M (Carroll et al., 2016)
- **Severidade Padrão:** **`CRITICAL`** quando `Criticality >= 72` (`12 h` acumuladas de desvio em operação normal) com tendência térmica positiva ($\Delta T / \Delta t > +0,5\,^\circ\text{C/dia}$).
- **Impacto de Falha Catastrófica (*Major Replacement*):** Custo médio de material de **`€ 230.000`** (sem contar mobilização de guindaste pesado / *Heavy Lift Vessel* e perda de geração), exigindo **`231 horas`** de reparo ativo e equipe média de **`17,2 técnicos`**. Em contraste, uma intervenção planejada precoce (*Minor/Major Repair* — troca de filtro/bomba de lubrificação, realinhamento ou substituição in-situ de rolamento HSS no topo da torre) custa entre **`€ 125` e `€ 2.500`** (`8 a 22 horas`, `2 a 3 técnicos`).

## 3. Travas de Segurança e Plano de Ação de O&M
- **3.1 [FMEA-01 §3.1]** **TRAVA OPERACIONAL CRÍTICA:** **PROIBIDO** manter a turbina em potência nominal irrestrita ou suprimir alarmes térmicos de `sensor_11_avg` / `sensor_12_avg` caso o diferencial $\Delta T$ entre mancal HSS e óleo (`sensor_11_avg - sensor_12_avg`) cresça abruptamente (`> 12 °C` acima da linha de base), sob risco de gripamento do eixo rápido, quebra de dentes com contaminação metálica total do cárter e conversão de um reparo *up-tower* em troca completa da multiplicadora (`€ 230.000`). Aplicar *derating* preventivo (`status_type_id = 1`, limitação de potência a `50–70%`) até a inspeção.
- **3.2 [FMEA-01 §3.2]** Agendar inspeção prioritária para coleta de amostra de óleo lubrificante (contagem de partículas ISO 4406, viscosidade, teor de água e ferrografia analítica) e verificação diferencial de pressão/saturação do elemento filtrante em linha (presença de limalha magnética no bujão *chip detector*).
- **3.3 [FMEA-01 §3.3]** Executar **videoscopia (boroscopia)** no mancal do eixo de alta velocidade (*HSS bearing*) e nos dentes do pinhão de alta/estágio planetário durante janela de vento baixo, aplicando bloqueio mecânico do rotor (*rotor lock*) e LOTO completo antes de abrir tampas de inspeção.
- **3.4 [FMEA-01 §3.4]** Inspecionar o circuito de arrefecimento de óleo da multiplicadora (bomba de circulação, válvula termostática de *bypass*, limpeza das aletas do radiador óleo-ar e integridade dos transdutores PT100 `sensor_11` e `sensor_12`).
