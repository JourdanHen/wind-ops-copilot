# Wind Ops Copilot — Wind Turbine Early Fault Detection (NBM + ARCANA) & Agentic RAG (`v1.0.0`)

Sistema de engenharia ponta a ponta para **detecção precoce matemática de falhas em aerogeradores a partir de dados SCADA (10 min)** combinada com **análise esparsa de causa raiz (`ARCANA`)** e um **Agente de IA + Hybrid RAG** para geração auditável de planos de inspeção e Ordens de Serviço (O&M / RDS-PP), construído sobre o benchmark [**CARE to Compare v6**](https://doi.org/10.5281/zenodo.15846963) (*Fraunhofer IEE*).

---

## Por que este Projeto Existe?

Na operação de parques eólicos onshore e offshore, a manutenção corretiva não planejada responde por até **25%–30% do custo nivelado de energia (LCOE)**. Quando uma degradação interna avança até a falha catastrófica, uma simples inspeção preventiva de poucos milhares de euros transforma-se em uma grande substituição (*Major Replacement*) com mobilização de guindaste pesado e semanas de geração perdida — custando em média **€ 230.000** apenas em material para uma caixa de engrenagens, **€ 70.000** para um transformador AT ou **€ 60.000** para um gerador (*Carroll et al., 2016*).

Em vez de treinar classificadores supervisionados dependentes de grandes volumes de falhas rotuladas (raras na indústria) ou pedir que um LLM interprete tabelas numéricas SCADA brutas, este projeto implementa uma arquitetura industrial híbrida em **4 camadas**:

1. **Rigor Matemático Não-Supervisionado no Caminho Crítico (`10 min`):** Pré-processamento físico ($\sin/\cos$ angular e filtragem de regime), **Normal Behavior Modeling (Autoencoder NBM)** treinado apenas em operação saudável, acumulador oficial de **Criticality** + Gate **ISA-18.2** contra fadiga de alarmes, avaliação oficial pelo **CARE Score** e isolamento de sensores via **ARCANA** (*Roelofs et al., 2021*).
2. **Raciocínio Agêntico Fundamentado em FMEA / RDS-PP sob Demanda:** Acionado *somente* quando um alarme sustentado é confirmado (`Criticality >= 72`), o **Copiloto de O&M** audita a qualidade do sinal SCADA, lê os *drivers* esparsos do ARCANA e consulta procedimentos de **FMEA e O&M** via **Hybrid RAG (`BM25 + Semântico RRF`)**, entregando um rascunho de Ordem de Serviço com travas obrigatórias de segurança (LOTO AT, energia hidráulica acumulada e *derating* preventivo).

---

## Os 4 Grandes Domínios Físicos de Falha no Aerogerador (Wind Farm A — CARE v6)

Um aerogerador multi-MW moderno é uma usina eletromecânica suspensa a ~100 metros de altura: o rotor lento (`~12–16 rpm`) captura a energia do vento, uma **caixa multiplicadora** eleva a rotação em ~100 vezes (`~1.500 rpm`) para acionar o **gerador elétrico**, um **transformador elevador** injeta a potência em média/alta tensão na rede, enquanto um **grupo hidráulico de alta pressão (`160–250 bar`)** gira as pás continuamente (*pitch*) para controlar a carga e frear a máquina em emergências.

O sistema cobre **100% dos 95 eventos reais e 36 aerogeradores** dos 3 parques eólicos (**Wind Farms A, B e C**) do benchmark CARE to Compare v6, mapeados em **5 grandes domínios físicos de falha (RDS-PP)** além da governança de instrumentação SCADA (`FMEA-00`):

### 1. Trem de Força Mecânico — `Caixa de Engrenagens / Gearbox` (`RDS-PP: MDK10`)
* **O fenômeno (`Eventos 10, 51 e 72`):** Micro-*pitting*, fadiga de contato no rolamento do eixo de alta velocidade (*HSS bearing*) ou perda de eficiência de lubrificação geram calor localizado por atrito dias antes da quebra. As temperaturas `sensor_11_avg` (mancal HSS) e `sensor_12_avg` (óleo da multiplicadora) descolam gradualmente da curva esperada para aquela potência e temperatura ambiente.
* **Por que o Copiloto protege o ativo (`FMEA-01 §3.1`):** Manter potência nominal com $\Delta T$ ascendente no eixo rápido leva ao gripamento e contaminação metálica total do cárter (`€ 230.000` + `231 h` de reparo). O Copiloto recomenda *derating* imediato, análise de óleo ISO 4406 e boroscopia *up-tower*.

### 2. Máquina Rotativa de Alta Velocidade — `Rolamentos do Gerador` (`RDS-PP: MKA10`)
* **O fenômeno (`Eventos 0 e 40`):** Falhas nas tubulações automáticas de graxa, desalinhamento a laser ou correntes elétricas parasitas no eixo (*EDM fluting*) degradam os mancais *Drive-End* (`sensor_13_avg`) e *Non-Drive-End* (`sensor_14_avg`), criando assimetria térmica $|T_{\text{DE}} - T_{\text{NDE}}|$ proporcional à rotação `sensor_18_avg` enquanto os enrolamentos do estator ainda operam frios.
* **Por que a trava do Copiloto evita dano secundário (`FMEA-02 §3.1`):** Injetar graxa manual em excesso (*over-greasing*) com o gerador girando aumenta o atrito viscoso (*churning*) e expulsa graxa pelos labirintos para dentro do estator/anéis coletores, causando risco real de incêndio na nacele.

### 3. Controle Aerodinâmico e Segurança — `Grupo Hidráulico & Pitch` (`RDS-PP: MDA20 / YAA10`)
* **O fenômeno (`Eventos 22, 26, 42, 45, 73 e 84`):** É o subsistema que **mais falha em frequência** na indústria eólica (`~13%` de todas as falhas). Vazamentos internos em válvulas proporcionais de *pitch* ou perda de pré-carga de nitrogênio ($\text{N}_2$) nos acumuladores forçam a bomba hidráulica a ciclar sem parar, convertendo perda de carga em aquecimento anormal do óleo hidráulico (`sensor_41_avg`).
* **Por que a trava do Copiloto salva vidas (`FMEA-03 §3.1`):** Desligar o disjuntor elétrico da bomba **não** despressuriza o sistema — acumuladores de $\text{N}_2$ retêm óleo a `160–250 bar`. O procedimento exige embandeiramento a `90°`, *rotor lock* mecânico e purga verificada em `0 bar`.

### 4. Conversão e Rede Elétrica — `Transformador de Potência AT` (`RDS-PP: BAA10`)
* **O fenômeno (`Evento 68` no WF-A e `Eventos 7, 19, 34, 67` nos parques offshore B/C):** Conexões oxidadas/frouxas em barramentos ($I^2R$), degradação dielétrica ou obstrução da ventilação forçada da célula elevam as temperaturas das fases L1, L2 e L3 (`sensor_38_avg..40_avg`) e da célula do transformador acima da resposta térmica normal à corrente trifásica.
* **Por que a trava do Copiloto é inegociável (`FMEA-04 §3.1`):** Exige sequência estrita de Alta Tensão (LOTO BT + MT `20–36 kV`, teste de ausência de tensão, **aterramento temporário trifásico** e EPI contra arco elétrico) antes da abertura da célula.

### 5. Eletrônica de Potência — `Conversor (IGBTs) & Arrefecimento VCS` (`RDS-PP: MKY10`)
* **O fenômeno (`Eventos 5, 11, 35, 44, 79, 81, 90` no WF-C):** Perda de vazão/posição incorreta de válvula no circuito de água de arrefecimento (*VCS*), saturação térmica em módulos IGBT ou falha em acopladores de barramento do armário de controle (`NC300`) descolam temperaturas de gabinete/água e tensão do barramento DC.
* **Por que a trava do Copiloto protege a equipe (`FMEA-05 §3.1`):** Exige seccionamento BT/MT, tempo obrigatório de **descarga residual do banco de capacitores do DC-Link (`< 50 V DC` medido com multímetro CAT IV)** e depressurização do circuito glicol/água antes de abrir módulos de potência (`€ 13.000` protegidos).

---

## Arquitetura em 4 Camadas

| Camada | Módulo | Responsabilidade | Diferencial de Engenharia |
| :--- | :--- | :--- | :--- |
| **1. Simulador & Governança SCADA** | `src/wind_ops_copilot/replay/` | Carrega séries de `10 min` do CARE v6, filtra treino saudável (`status_type_id in {0, 2}`), transforma ângulos ($\sin/\cos$) e audita `Min/Max/Std`. | Calibração cronológica `80/20` estritamente *anti-leakage* e detecção de *change-points* pós-manutenção. |
| **2. Motor NBM, CARE Score & ARCANA** | `src/wind_ops_copilot/detection/` | Autoencoder NBM, distância de Mahalanobis, contador `Criticality`, Gate **ISA-18.2**, otimização esparsa **ARCANA** e avaliação **CARE Score**. | Elimina o *smearing* do erro de reconstrução bruto via penalidade $L_1$ ($\alpha=0,8$) e respeita peso `2x` em `Accuracy`. |
| **3. Copiloto O&M + Hybrid RAG** | `src/wind_ops_copilot/agent/` | *Single Agent + Tool Calling* (`Pydantic v2`) consultando `knowledge_base/fmea/` via busca híbrida (`BM25 + Dense RRF`). | Gera rascunho de Ordem de Serviço (`RDS-PP`, equipe, horas, custo evitado) com `100%` de citações verificadas e modo offline. |
| **4. Painel de Saúde da Frota** | `src/wind_ops_copilot/api/` + `frontend/` | Backend `FastAPI` (REST/SSE) + UI `React 19 + TypeScript + Vite + Tailwind v4` (tema claro editorial *Clean Wind Energy*). | Curva de `Criticality`, comparativo `ARCANA vs. Erro Bruto` e card de OS com drawer clicável dos FMEAs. |

---

## O Benchmark Oficial: CARE Score (*Gück et al., 2024*)

O projeto avalia o motor de detecção exatamente pela métrica oficial do Fraunhofer IEE sobre os 22 eventos do Wind Farm A (`ignore_normal_index=True` na predição):

1. **Coverage ($\bar{C}$):** $F_{0.5}$ ponto a ponto nos eventos anômalos (penaliza falsos positivos mais fortemente que falsos negativos).
2. **Accuracy ($\bar{A}$):** Especificidade ($TN / (TN + FP)$) nos eventos de **operação normal** — recebe **peso dobrado (`2.0`)** na fórmula final para combater fadiga de alarmes.
3. **Reliability ($R$):** $F_{0.5}$ em **nível de evento** após agregação pelo contador acumulativo `Criticality` (alarme confirmado quando $\max_t c_t \ge 72$, equivalente a `12 h`).
4. **Earliness ($\bar{E}$):** Pontuação ponderada (*Weighted Score — WS*) que recompensa detecções no início da janela de degradação com peso `1.0`, decaindo linearmente até `0` no instante da quebra.

$$\text{CARE} = \frac{\bar{C} + \bar{E} + R + 2 \cdot \bar{A}}{5}$$

*(Regras de penalidade oficiais: $\text{CARE} = 0$ se zero anomalias forem detectadas; $\text{CARE} = \bar{A}$ se $\bar{A} \le 0,50$).*

### Resultados Auditados nos 95 Eventos Reais dos 3 Parques do CARE to Compare v6 (`models/care_benchmark_wf{a,b,c}.json`)

| Parque Eólico (CARE v6) | Eventos | Melhor Modelo NBM | **`CARE Score`** | Accuracy ($\bar{A}$, 2x) | Detecções | Antecedência Mediana |
| :--- | :---: | :--- | :---: | :---: | :---: | :---: |
| **Wind Farm A (Onshore · 86 cols)** | `22` (`12` falhas / `10` normais) | **`AutoencoderNBM (RMSE)`** | **`0,6014`** | `0,9335` | `6/12` | **`5,85 dias`** |
| **Wind Farm B (Offshore · 257 cols, Avg-only)** | `15` (`6` falhas / `9` normais) | **`ConformalPCANBM` / `AE (RMSE)`** | **`0,6831` / `0,6741`** | `0,888` / `0,862` | `4/6` / **`5/6`** | **`21,69 dias`** |
| **Wind Farm C (Offshore · 957 cols, Avg-only)** | `58` (`27` falhas / `31` normais) | **`IsolationForest` / `AE (Mahal.)`** | **`0,5932` / `0,5852`** | `0,726` / `0,646` | `18/27` / **`19/27`** | **`14,50 dias`** |

*(Detalhamento completo do Wind Farm A — `80% fit / 20% cal` cronológico):*

| Modelo NBM (WF-A · 22 eventos) | **`CARE Score`** | Coverage ($\bar{C}$) | Accuracy ($\bar{A}$, 2x) | Reliability ($R$) | Earliness ($\bar{E}$) | Detecções | FP Normais | Antecedência Mediana |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`AutoencoderNBM (RMSE)`** | **`0,6014`** | `0,2909` | `0,9335` | `0,7500` | `0,0992` | `6/12` | `1/10` | **`5,85 dias`** |
| `AutoencoderNBM (Mahalanobis)` | `0,5981` | `0,2791` | `0,9326` | `0,7500` | `0,0962` | `6/12` | `1/10` | `5,88 dias` |
| `ConformalPCANBM` | `0,5623` | `0,2732` | `0,9451` | `0,5556` | `0,0927` | `4/12` | `2/10` | `6,24 dias` |
| `IsolationForestNBM` | `0,5318` | `0,2490` | `0,9630` | `0,4170` | `0,0680` | `2/12` | `1/10` | `4,80 dias` |

---

## Uso no Dia a Dia da Sala de Controle (Guia Operacional O&M)

O painel foi projetado em torno da rotina real de dois perfis complementares: o **Operador de Sala de Controle SCADA** (que decide em segundos entre manter geração nominal, aplicar *derating* remoto ou programar parada segura) e o **Engenheiro de Confiabilidade / Planejamento O&M** (que valida a causa raiz física, prioriza recursos caros como guindaste ou embarcação offshore *CTV/SOV* e despacha a Ordem de Serviço com travas LOTO).

### 1. Triagem Diária da Frota em `< 1 Minuto` (`Parque A | Parque B | Parque C`)
Ao iniciar o turno, o usuário seleciona o complexo eólico no topo (**`Parque A`** onshore com `5` turbinas, **`Parque B`** offshore com `9` turbinas ou **`Parque C`** offshore com `22` turbinas) e enxerga **1 card por aerogerador físico** (`A-WTG-xx`, `B-WTG-xx`, `C-WTG-xx`), já ordenado automaticamente por criticidade operacional:
* **Borda Vermelha (`ALARME CONFIRMADO` · `Criticality >= 72`):** Degradação sustentada por `>= 12 h` equivalentes em regime de geração ativa. Exige ação imediata no turno (decisão SCADA + abertura de OS preventiva).
* **Borda Âmbar (`SUB-72 / PICO SUB-LIMIAR` · `0 < Criticality < 72`):** Excursões reais acima do limiar conformal do Autoencoder NBM, porém rápidas ou intermitentes (`< 12 h`). Não disparam parada automática para evitar fadiga de alarmes, mas ficam retidas na fila **`Sub-Limiar`** para análise de engenharia e inspeção oportuna.
* **Borda Verde (`OK / SAUDÁVEL`):** Resíduos aderentes ao subespaço normal do Autoencoder (`100%` disponível, zero mobilização).
* Em parques maiores (`Parque B` e `Parque C`), os filtros rápidos **`Todas | Alarmes | Sub-Limiar | Saudáveis`** isolam em um clique apenas os ativos que demandam atenção no turno, exibindo a **antecedência estimada (`⏱ +dias`)** e o **custo de grande substituição protegido (`€`)**.

---

### 2. Exemplo 1 — Alarme Confirmado (`Criticality >= 72`): O Que Analisar e Como Decidir

![Sala de Controle — Alarme Confirmado em Caixa de Engrenagens (A-WTG-10)](docs/assets/fleet_panel_confirmed_alarm.png)

No cenário acima (**`A-WTG-10` — Caixa de Engrenagens `RDS-PP MDK10`, `Evento #10`**), o acumulador cruzou o limiar oficial `Criticality = 72` (**`6,0 dias` antes da quebra real**), protegendo **`€ 230.000`** de uma eventual substituição completa com guindaste. Antes de despachar a equipe, o engenheiro executa uma verificação estruturada em **4 passos** na tela:

1. **Checar a Governança de Sinal SCADA (rodapé do card direito):** Confirmar o selo verde de integridade da telemetria. Se o aumento de erro decorresse de canal `NaN`/congelado ou falha de gateway PLC, o Copiloto bloquearia a OS mecânica citando **`[FMEA-00 §2.1]`**.
2. **Comparar `Observado` vs. `Esperado NBM (°C)` (1º gráfico à esquerda):** Clicar em **`Disparo (Crit ≥72)`** ou acionar **`Replay`** para observar o descolamento físico entre a temperatura real do óleo da multiplicadora (`sensor_12_avg`, linha azul sólida) e a temperatura que o Autoencoder NBM esperava para aquele exato regime de vento, rotação e temperatura ambiente (`Esperado NBM`, linha tracejada verde-água). Se ambas subissem juntas numa tarde quente, não haveria falha; quando o **Observado descola consistentemente acima do Esperado NBM**, confirma-se geração interna anormal de calor por atrito.
3. **Auditar a Persistência `Criticality` & Gate ISA-18.2 (2º gráfico à esquerda):** Verificar a rampa monotônica cruzando o **Pré-Alerta (`36` = 6 h)** e o **Disparo de OS (`72` = 12 h)**. A histerese (`< 24`) garante que oscilações rápidas de vento não fiquem abrindo e fechando chamados repetidos.
4. **Validar o Isolamento Físico de Causa Raiz `ARCANA` vs. `Erro Bruto` (3º gráfico à esquerda):** Com variáveis meteorológicas e de rede travadas (`x_bias = 0`), o erro bruto de reconstrução do Autoencoder espalha-se por múltiplos canais correlacionados (*smearing*: apenas `7,3%` em `sensor_12_avg`). A otimização esparsa **ARCANA ($\alpha = 0,80$)** concentra **`53,6%`** da responsabilidade em `sensor_12_avg` (*Temperature oil in gearbox*, $\Delta T_{\text{amb}} = +34,6\text{ °C}$) e **`14,1%`** em `sensor_11_avg` (*HSS bearing*, $\Delta T_{\text{amb}} = +39,5\text{ °C}$), confirmando que a origem física está dentro da multiplicadora.

> **Decisão Operacional Tomada pelo Usuário (`A-WTG-10`):**
> * **Ação Imediata no SCADA (Operador):** Aplicar **Derating Preventivo (`50%–70%` da potência nominal)** conforme a trava obrigatória **`[FMEA-01 §3.1]`**, reduzindo torque de contato e dissipação térmica sem zerar a geração até a chegada da equipe.
> * **Ação de Campo (Engenharia O&M):** Clicar nas pílulas **`FMEA-01 §3.1`..`§3.4`** para auditar as cláusulas literais no *drawer* lateral e aprovar a **OS Preventiva (`SLA 24 h`, `3 técnicos · 22 h`)** para coleta de óleo **ISO 4406** e **boroscopia no mancal HSS**.

---

### 3. Exemplo 2 — Pico Sub-Limiar (`0 < Criticality < 72`): Análise Crítica de Engenharia

![Sala de Controle — Análise de Pico Sub-Limiar em Transformador AT (A-WTG-11)](docs/assets/fleet_panel_subthreshold_analysis.png)

Ao filtrar a aba **`Sub-Limiar`**, o engenheiro inspeciona o ativo **`A-WTG-11` — Transformador de Potência AT/MT (`RDS-PP BAA10`, `Evento #68`, `Criticality máxima = 8 < 72`)**:

* **Por que o sistema NÃO disparou alarme vermelho automático?** Falhas elétricas/dielétricas rápidas ou pontos quentes ($I^2R$) sob rajadas curtas de potência nominal produzem anomalias pontuais claras acima do limiar conformal do Autoencoder (`score = 1,78 > 0,33`), mas não permanecem `12 h` ininterruptas acima do limiar na amostragem SCADA de `10 min` (*Nogueira et al., 2026*). Baixar a régua global de `72` para `8` faria turbinas saudáveis dispararem dezenas de falsos alarmes por mês (derrubando a métrica `Accuracy`, que possui peso `2x` no CARE Score).
* **Qual análise o engenheiro deve fazer?**
  1. Clicar no botão **`Pico Evento`** para posicionar o cursor exatamente na excursão máxima e verificar o pico térmico trifásico (`sensor_39_avg` atingindo **`108,7 °C`**, $\Delta T_{\text{amb}} = +82,0\text{ °C}$, com tendência local aguda durante rampa de carga).
  2. Avaliar no gráfico `Criticality` se o acumulador zerou rapidamente após queda de vento (evento isolado) ou se repete picos `Sub-72` toda vez que a turbina atinge potência nominal.
  3. **Decisão Operacional:** **Não parar a máquina em emergência** (preservando disponibilidade e receita), mas converter o alerta amarelo em **Inspeção Termográfica Infravermelha (IR) em janela oportuna de vento baixo (`SLA 72 h`)** através de visor seguro (`[FMEA-04 §3.2]`). Caso a termografia confirme conexão oxidada ou ventilação obstruída, a abertura da célula exige a trava inegociável **`[FMEA-04 §3.1]`** (LOTO BT + MT `20–36 kV`, teste de ausência de tensão e **aterramento temporário trifásico**).

---

### 4. Escala Multi-Parque Offshore (`Parques B e C`) & Descarte de Falsos Alarmes (`FMEA-00`)

![Sala de Controle Multi-Parque Offshore — Parque C (22 Aerogeradores + Benchmark CARE Score)](docs/assets/fleet_panel_offshore_multifarm.png)

Nos parques offshore do Mar do Norte (**`Parque B`** com `9` turbinas / `257` colunas e **`Parque C`** com `22` turbinas / `957` colunas), onde mobilizar uma embarcação *CTV/SOV* depende de janela meteorológica marítima, o mesmo fluxo entrega **antecedência mediana de `14,5 a 21,7 dias`** (como em **`C-WTG-02`**, onde o vazamento no circuito de óleo da multiplicadora `MDK10` é confirmado com **`+21,6 dias`** de antecedência, e em **`B-WTG-06`**, com **`+21,7 dias`** no mancal principal).

Além disso, antes de qualquer mobilização física, o engenheiro utiliza duas regras de ouro documentadas no **`FMEA-00`**:
* **Falha de Instrumentação / Canal Congelado (`[FMEA-00 §2.1]`):** Se o desvio vier acompanhado de `> 20% NaN`, leitura travada (`std = 0`) ou corrupção de agregadores, abre-se **chamado remoto de automação/PLC** (`1 técnico · 2 h`) em vez de enviar equipe mecânica à torre.
* **Change-Point Pós-Manutenção (`[FMEA-00 §2.2]`, *Letzgus, 2020*):** Se uma turbina recém-retornada de troca de óleo, radiador ou sensor apresentar um novo patamar térmico **estacionário** ($\Delta T/\Delta t \approx 0$, sem tendência ascendente), o engenheiro valida o *logbook* de O&M e agenda o **retreino/recalibração do Autoencoder NBM**, evitando falsos positivos crônicos pós-reparo.

---

## Escopo Evolutivo (`configs/wind_farms_registry.yaml`)

Toda a topologia de parques e subsistemas é declarativa. O MVP entrega cobertura completa do **Wind Farm A**, já preparado para expansão *plug-and-play* aos parques offshore **B** e **C**:

| Parque / Subsistema | Código RDS-PP | Eventos CARE v6 | Features SCADA | Escopo |
| :--- | :---: | :---: | :---: | :--- |
| **Wind Farm A — Operação Normal** | `WT-00` | `10` eventos normais (`sample: 13 / 25`) | `86` colunas (`81` sensores) | **MVP (Fase 1)** |
| **Wind Farm A — Caixa de Engrenagens** | `MDK10` | `3` eventos (`10, 51, 72` · `WTG-10: #10`) | `sensor_11_avg`, `sensor_12_avg` | **MVP (Fase 1)** |
| **Wind Farm A — Rolamentos do Gerador** | `MKA10` | `2` eventos (`0, 40` · `WTG-00: #0`) | `sensor_13_avg`, `sensor_14_avg` | **MVP (Fase 1)** |
| **Wind Farm A — Grupo Hidráulico & Pitch** | `MDA20 / YAA10` | `6` eventos (`22..84` · `WTG-13: #45`) | `sensor_41_avg`, `sensor_5_avg` | **MVP (Fase 1)** |
| **Wind Farm A — Transformador AT** | `BAA10` | `1` evento (`68` · `WTG-11: #68` sub-72) | `sensor_38_avg..40_avg` | **MVP (Fase 1)** |
| **Wind Farm A — Conversor & Arrefecimento VCS** | `MKY10` | Ativo (`FMEA-05`) | `sensor_10_avg`, `sensor_21_avg`, `sensor_35..37_avg` | **Ativo (Fase 2)** |
| **Wind Farm B (Offshore Alemanha)** | Multi-subsistema | `15` eventos (`6` falhas / `9` normais) | `257` colunas (`Avg-only`, `4` counters filtrados) | **Ativo (Fase 2)** |
| **Wind Farm C (Offshore Alemanha)** | Multi-subsistema | `58` eventos (`27` falhas / `31` normais) | `957` colunas (`Avg-only`, `12` ângulos $\sin/\cos$) | **Ativo (Fase 3)** |

---

## Estrutura de Pastas do Projeto

```text
wind-ops-copilot/
├── configs/
│   └── wind_farms_registry.yaml      # Catálogo declarativo (Parques A/B/C, 22 eventos WF-A, RDS-PP e CARE Score)
├── data/
│   ├── raw/CARE_To_Compare/          # Wind Farm A v6 completo (22 CSVs, ~800 MB — gitignored)
│   ├── processed/                    # Tensores escalados e janelas calibradas (gitignored)
│   └── samples/wind_farm_a/          # 5 cenários reais enxutos (Eventos 25, 72, 0, 22, 68) para CI/demo rápida
├── docs/
│   ├── PROJECT_ROADMAP.md            # Roteiro vivo (M0..M6), Exit Gates e Definition of Done
│   ├── PROJECT_DEFINITION.md         # Arquitetura detalhada e 8 correções sobre a proposta inicial
│   ├── LITERATURE_GUIDE.md           # Guia enxuto de estudo (somente os 8 artigos essenciais)
│   └── references/
│       ├── care_official/            # Guias/FAQ oficiais do EnergyFaultDetector + catálogo OpenWindSCADA
│       ├── academic_md/              # 8 sínteses técnicas estruturadas em .md (versionadas p/ estudo e IA)
│       └── academic_pdfs/papers/     # 8 PDFs Open Access completos locais (gitignored)
├── external/
│   ├── EnergyFaultDetector/          # Toolkit oficial Fraunhofer IEE (gitignored)
│   └── OpenWindSCADA/                # Catálogo oficial de datasets e literatura SCADA eólica (gitignored)
├── knowledge_base/
│   └── fmea/                         # FMEAs e procedimentos O&M estruturados por cláusula §X.Y para Hybrid RAG
├── models/                           # Pesos NBM treinados e relatórios JSON do CARE Score
├── notebooks/                        # EDA do Wind Farm A, benchmark CARE Score e avaliação RAG
├── scripts/
│   ├── setup_care_resources.ps1      # Setup automatizado (toolkits, PDFs e streaming do Wind Farm A v6)
│   └── download_care_v6.py           # Extrator HTTP streaming seletivo do Zenodo 15846963
├── src/wind_ops_copilot/
│   ├── registry.py                   # Loader tipado do catálogo de parques, sensores e subsistemas
│   ├── schemas.py                    # Contratos Pydantic v2 entre NBM/ARCANA, Agente RAG e UI
│   ├── replay/                       # Camada 1: Loader, pré-processador físico e simulador 10 min
│   ├── detection/                    # Camada 2: Autoencoder NBM, Criticality, CARE Score, Gate ISA-18.2 e ARCANA
│   ├── agent/                        # Camada 3: Copiloto de O&M + Hybrid RAG sobre FMEAs
│   └── api/                          # Camada 4 (Backend): FastAPI REST + SSE
├── frontend/                         # Camada 4 (UI): Painel de Saúde da Frota (React 19 + TS + Vite + Tailwind v4)
└── tests/                            # Suíte automatizada pytest de contratos, métricas e compliance
```

---

## Quickstart (Configuração do Ambiente)

### 1. Baixar o Wind Farm A (CARE v6), Toolkit Oficial e Artigos Essenciais
No PowerShell, na raiz do repositório (transfere apenas `~150 MB` via streaming seletivo para extrair todo o Wind Farm A, sem precisar baixar os `5,5 GB` brutos dos parques B e C):

```powershell
.\scripts\setup_care_resources.ps1
```

### 2. Criar Ambiente Python 3.12 via `uv`, Rodar Testes e Subir o Painel Web

```powershell
uv venv --python 3.12 .venv
.\.venv\Scripts\Activate.ps1
uv pip install -e ".[viz,dev]"

ruff check src tests scripts
pytest tests -v

# Build do frontend React 19 + servidor FastAPI (http://127.0.0.1:8000)
cd frontend; npm ci; npm run build; cd ..
uvicorn wind_ops_copilot.api.app:app --host 127.0.0.1 --port 8000
```

Para carregar todos os **95 eventos reais dos 3 parques (`Wind Farms A, B e C`)** via streaming seletivo do Zenodo v6 ou expandir o catálogo declarativo sem alterar código, execute `python scripts/download_care_v6.py --all-farms` e consulte [`docs/EXPANSION_GUIDE.md`](docs/EXPANSION_GUIDE.md).

---

## Principais Referências Científicas

* **Gück, C., Roelofs, C. M. A., & Faulstich, S. (2024).** *CARE to Compare: A Real-World Benchmark Dataset for Early Fault Detection in Wind Turbine Data.* **Data (MDPI)**, 9(12), 138. [doi:10.3390/data9120138](https://doi.org/10.3390/data9120138)
* **Roelofs, C. M. A., Lutz, M.-A., Faulstich, S., & Vogt, S. (2021).** *Autoencoder-based anomaly root cause analysis for wind turbines (ARCANA).* **Energy and AI**, 4, 100065. [doi:10.1016/j.egyai.2021.100065](https://doi.org/10.1016/j.egyai.2021.100065)
* **Liu, J.-H., Chen, J.-C., & Wang, C.-C. (2026).** *Chronologically calibrated PCA for wind-turbine SCADA health monitoring: a leakage-controlled CARE v6 benchmark.* **Wind Energy Science Discussions**. [doi:10.5194/wes-2026-145](https://doi.org/10.5194/wes-2026-145)
* **Carroll, J., McDonald, A., & McMillan, D. (2016).** *Failure rate, repair time and unscheduled O&M cost analysis of offshore wind turbines.* **Wind Energy**, 19(6), 1107–1119. [doi:10.1002/we.1887](https://doi.org/10.1002/we.1887)
* **Malyi, M., Shek, J., McDonald, A., & Biscaya, A. (2026).** *Wind Turbine Maintenance Log Labelling Framework: LLM-Driven Data Correction and Enrichment via Semantic Extraction of Reliability Intelligence.* [arXiv:2605.31281](https://arxiv.org/abs/2605.31281)
* Consulte o roteiro vivo em [`docs/PROJECT_ROADMAP.md`](docs/PROJECT_ROADMAP.md), o guia enxuto de estudo em [`docs/LITERATURE_GUIDE.md`](docs/LITERATURE_GUIDE.md) e as **8 sínteses em Markdown** em [`docs/references/academic_md/`](docs/references/academic_md/README.md).

---

## Licenças e Créditos

* Código deste projeto: **MIT License**.
* **CARE to Compare Dataset v6** (Fraunhofer IEE / EDP): **CC BY-SA 4.0** | **EnergyFaultDetector** (Fraunhofer IEE): **MIT License**.
