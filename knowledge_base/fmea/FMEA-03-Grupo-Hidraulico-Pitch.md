---
doc_id: FMEA-03
subsystem_key: HYDRAULIC_GROUP
rds_pp_code: MDA20 / YAA10
domain: Hydraulic Power Unit & Blade Pitch Control
primary_tags: [sensor_41_avg, sensor_5_avg, sensor_5_std, sensor_6_avg, sensor_43_avg, wind_speed_3_avg]
version: "1.0"
---

# FMEA-03 — Anomalias no Grupo Hidráulico e Atuação de Pitch (`MDA20 / YAA10`)

## 1. Mecanismo Físico de Falha e Assinatura SCADA + ARCANA
O sistema de *pitch* e o grupo hidráulico (*Hydraulic Power Unit — HPU*) constituem o **subsistema com maior frequência absoluta de falhas em turbinas eólicas** (`~13%` de todas as ocorrências da frota segundo Carroll et al., 2016) e são a barreira primária de proteção aerodinâmica contra sobrevelocidade do rotor:
- **1.1 Assinatura Primária ARCANA (`sensor_41_avg`, `sensor_5_avg`):** Elevação anormal da **temperatura do óleo no grupo hidráulico (`sensor_41_avg`)** desproporcional à temperatura da nacele (`sensor_43_avg`) e à turbulência do vento (`wind_speed_3_std`), frequentemente combinada com desvios na resposta ou dispersão do ângulo de *pitch* (`sensor_5_avg`, `sensor_5_std`). *(Nota: usar transformação circular $\sin/\cos$ em `sensor_5` para não confundir *angle wrapping* com falha real).*
- **1.2 Causas Físicas Dominantes:** (a) **Fuga hidráulica interna** em válvulas proporcionais/direcionais ou vedações de cilindros de *pitch* (o fluido pressurizado estrangulado converte energia de pressão em calor por efeito Joule-Thomson hidráulico, forçando a bomba a ciclar continuamente); (b) **Perda de pré-carga de nitrogênio ($\text{N}_2$)** nos acumuladores hidráulicos; (c) **Baixo nível de óleo / vazamento externo** ou formação de borra (*sludge*) obstruindo trocador/filtros.

## 2. Criticidade e Benchmark Econômico de O&M (Carroll et al., 2016)
- **Severidade Padrão:** **`HIGH`** (impacto direto na capacidade de embandeiramento de emergência — *emergency feathering* — das pás).
- **Modos Dominantes e Custo Empírico:** Óleo/vazamentos (`17,0%`), válvulas (`13,9%`), acumuladores (`10,7%`), borra/sensores (`6,4%`) e bombas (`5,9%`) somam mais da metade das falhas. Um reparo planejado (*Minor/Major Repair* — recarga/troca de acumulador, substituição de válvula proporcional ou vedação) custa **`€ 210` a `€ 1.900`** (`9 a 19 horas`, `2,3 a 2,9 técnicos`), evitando substituição completa da unidade hidráulica (**`€ 14.000`**, `25 horas`) ou falha de freio aerodinâmico sob rajada extrema.

## 3. Travas de Segurança e Plano de Ação de O&M
- **3.1 [FMEA-03 §3.1]** **TRAVA DE SEGURANÇA CRÍTICA (ENERGIA HIDRÁULICA ARMAZENADA):** **PROIBIDO** desconectar mangueiras, blocos manifolds, sensores de pressão ou válvulas proporcionais da HPU/cubo apenas desligando a bomba elétrica! Os acumuladores hidropneumáticos de nitrogênio mantêm linhas pressurizadas a **`160–250 bar`** mesmo com a turbina desenergizada (risco letal de injeção de fluido em alta pressão sob a pele e chicoteamento). Executar **embandeiramento total das pás (`90°`)**, travamento mecânico do rotor (*rotor lock*), LOTO elétrico da bomba e **despressurização completa dos acumuladores** verificando manômetro em `0 bar` antes de qualquer intervenção.
- **3.2 [FMEA-03 §3.2]** Inspecionar nível visual do reservatório da HPU, buscar vazamentos externos em mangueiras/junta rotativa (*rotary union*) e medir o ciclo de partida/parada (*duty cycle*) da bomba hidráulica em regime estacionário para localizar fuga interna em válvulas direcionais/proporcionais ou cilindros atuadores.
- **3.3 [FMEA-03 §3.3]** Verificar a pressão de pré-carga de nitrogênio ($\text{N}_2$) de todos os acumuladores de emergência de *pitch* e freio, substituindo bexigas/acumuladores fora da tolerância de projeto.
- **3.4 [FMEA-03 §3.4]** Checar saturação do filtro de retorno/alta pressão, presença de degradação térmica/verniz (*sludge*) no óleo hidráulico (avaliar troca preventiva de fluido caso a temperatura de óleo `sensor_41_avg` tenha operado sustentadamente acima de `65–70 °C`) e funcionamento do radiador/ventilador da HPU.
