---
title: "CARE to Compare: A Real-World Benchmark Dataset for Early Fault Detection in Wind Turbine Data"
authors:
  - "Christian Gück"
  - "Cyriana M. A. Roelofs"
  - "Stefan Faulstich"
year: 2024
venue: "Data (MDPI), 9(12), 138"
doi: "10.3390/data9120138"
dataset_doi: "10.5281/zenodo.14006163"
source_pdf: "docs/references/academic_pdfs/papers/01_gueck_2024_care_to_compare_benchmark.pdf"
wind_farms_covered: ["A", "B", "C"]
subsystems_covered:
  - "whole_turbine_nbm"
  - "multi_component_scada_faults"
  - "power_and_wind_curve_signals"
  - "onshore_edp_subsystems"
  - "offshore_german_subsystems"
metrics_defined:
  - "CARE Score"
  - "Coverage (F0.5)"
  - "Accuracy"
  - "Reliability (Event F0.5)"
  - "Earliness (Weighted Score)"
  - "Criticality"
relevant_project_layers: ["replay", "detection", "agent_rag", "ui"]
---

# CARE to Compare: A Real-World Benchmark Dataset for Early Fault Detection in Wind Turbine Data

## Ficha Técnica Resumida

| Campo | Detalhe |
| :--- | :--- |
| **Título Original** | *CARE to Compare: A Real-World Benchmark Dataset for Early Fault Detection in Wind Turbine Data* |
| **Autores & Afiliação** | Christian Gück, Cyriana M. A. Roelofs e Stefan Faulstich — *Fraunhofer IEE (Institute for Energy Economics and Energy System Technology)*, Kassel, Alemanha |
| **Periódico / Publicação** | *Data* (MDPI), Vol. 9, Ed. 12, Artigo 138, 16 páginas (Recebido: 12 ago. 2024; Aceito: 20 nov. 2024; Publicado: 23 nov. 2024) |
| **DOI do Artigo / Dataset** | Artigo: `10.3390/data9120138` (CC BY 4.0) \| Dataset (Zenodo): `10.5281/zenodo.14006163` (CC BY-SA 4.0) |
| **Financiamento** | Ministério Federal de Assuntos Econômicos e Ação Climática da Alemanha (*BMWK*) |
| **Escala do Benchmark** | **95 sub-datasets** (**44 com anomalia** + **51 normais**), somando **89 anos** de séries SCADA (resolução de **10 min**) em **36 turbinas** de **3 parques eólicos** (A: onshore Portugal/EDP; B e C: offshore Alemanha) |
| **Contribuição Dupla** | (1) Maior dataset público de SCADA eólico com janelas rotuladas de anomalia pré-falha e status operacional por timestamp; (2) Métrica composta **CARE** (*Coverage, Accuracy, Reliability, Earliness*) acoplada ao algoritmo acumulador de **Criticality** (limiar $t_c = 72$, equivalente a 12 h contínuas) |

---

## 1. Problema, Escopo e Contribuição Central

### 1.1 Lacuna na Literatura e Crítica aos Benchmarks Existentes
A detecção precoce de falhas (*Early Fault Detection* — EFD) baseada em dados SCADA é a espinha dorsal da manutenção preditiva em turbinas eólicas (*Wind Turbines* — WT), mas a literatura sofria de um gargalo severo de reprodutibilidade:
1. **Benchmarks genéricos fora de domínio:** Coleções populares de detecção de anomalias (*Anomaly Detection* — AD), como o *Numenta Anomaly Benchmark* (NAB), *ADBench* ou avaliações massivas de séries temporais (Schmidl et al., 2022), misturam telemetria espacial, dados médicos, TI e séries univariadas ou sintéticas, não refletindo a dinâmica multivariada não-estacionária de turbinas eólicas.
2. **Estudos eólicos em dados privados inacessíveis:** A maioria dos artigos recentes de AD eólica utiliza dados proprietários fechados (parques onshore na China ou offshore europeus anonimizados sem liberação pública), impedindo comparação justa entre arquiteturas.
3. **Limitações dos poucos dados eólicos abertos:** Datasets históricos como *La Haute Borne* (ENGIE) saíram do ar ou não traziam logs estruturados de falhas. Até então, o dataset aberto da **EDP** (*Hack the Wind* / *WeDoWind*) era praticamente o único com registro de falhas, porém fornecia apenas o timestamp pontual de início da falha (sem janela de início da anomalia precursora e sem código de status operacional contínuo da turbina).
4. **As 4 falhas clássicas de benchmarks de AD (Wu & Keogh, 2023):** Os autores desenham o *CARE to Compare* explicitamente para mitigar *Triviality* (incluindo anomalias complexas reais validadas por operadores), *Unrealistic Anomaly Density* (balanceando 44 séries com anomalia e 51 séries puramente normais), *Mislabeled Ground Truth* (triangulando logs de falha, relatórios de serviço, feedback de operadores e inspeção especialista) e *Run-to-Failure Bias*.

### 1.2 Os 7 Requisitos Formais de Qualidade do Dataset
Para garantir que cada sub-dataset permita treinar modelos de comportamento normal (*Normal Behavior Models* — NBM) capazes de capturar sazonalidade e generalizar entre parques, os autores impuseram 7 requisitos de seleção (Seção 3.1.1):
1. Conter o maior número possível de eventos de anomalia reais;
2. Abranger múltiplos parques eólicos distintos;
3. Incluir diferentes tipos/modos de falha de componentes;
4. Ser **balanceado** no nível de avaliação, contendo volume comparável de dados de predição puramente normais;
5. Garantir pureza mínima de treino: em cada sub-dataset, **pelo menos $2/3$ dos dados do período de treino** devem representar operação normal;
6. Garantir cobertura sazonal: cada sub-dataset deve conter **pelo menos 1 ano completo** de dados de treino;
7. Todo evento anômalo deve possuir um timestamp explícito de início (`event_start`), sendo o fim da anomalia (`event_end`) definido pelo início da falha/parada da turbina.

### 1.3 Anatomia Completa dos 95 Sub-datasets e Comparação entre Wind Farms A, B e C
O benchmark reúne **95 sub-datasets** independentes (distribuídos em arquivos CSV individuais), totalizando **89 anos** de operação real em **36 turbinas** de três parques:
- **Wind Farm A:** Parque **onshore em Portugal**, derivado do dataset aberto da **EDP** (5 turbinas, 22 sub-datasets selecionados).
- **Wind Farm B:** Parque **offshore na Alemanha** (9 turbinas, 15 sub-datasets).
- **Wind Farm C:** Parque **offshore na Alemanha** de alta dimensionalidade SCADA (22 turbinas, 58 sub-datasets).

A **Tabela 1** do artigo resume exatamente a distribuição quantitativa do benchmark:

| Métrica / Dimensão | Wind Farm A (Onshore PT — EDP) | Wind Farm B (Offshore DE) | Wind Farm C (Offshore DE) | Total Global (*Overall*) |
| :--- | :---: | :---: | :---: | :---: |
| **Turbinas (`Turbines`)** | 5 | 9 | 22 | **36** |
| **Sub-datasets (`Datasets`)** | 22 | 15 | 58 | **95** |
| **Eventos de Anomalia (`Anomaly events`)** | 11 | 6 | 27 | **44** (46,3%) |
| **Comportamento Normal (`Normal behavior`)** | 11 | 9 | 31 | **51** (53,7%) |
| **Features Totais no CSV (`Features`)** | 86 | 257 | 957 | — |
| **Sensores Físicos Base (`Sensors`)** | 54 | 63 | 238 | — |

### 1.4 Protocolo de Anonimização e Preservação Física
Por confidencialidade industrial (especialmente dos parques offshore B e C), o dataset passou por cinco transformações de anonimização projetadas para minimizar perda de utilidade física (Seção 3.1.4):
1. **Identificadores de parque e ativo:** Nomes reais de parques, modelos de turbina e coordenadas foram removidos e substituídos por `Wind Farm A`, `Wind Farm B`, `Wind Farm C` e identificadores `asset_id` randomizados — mantendo, contudo, a **consistência do `asset_id`** entre diferentes sub-datasets que pertencem à mesma turbina física.
2. **Deslocamento temporal rígido (*Year Shifting* para 2022):** Os timestamps de cada sub-dataset foram deslocados por um número inteiro de anos para que todos se iniciem dentro do ano **2022**. Isso preserva integralmente a **consistência sazonal** (dia/noite, verão/inverno), mas **destrói a ordem cronológica real entre sub-datasets** (dois CSVs com datas em 2022 não ocorreram necessariamente no mesmo ano civil).
3. **Ocultação e tipagem de sensores:** Os nomes originais das colunas SCADA foram substituídos por numeração genérica, **exceto** grandezas de **potência ativa (*power*), potência reativa (*reactive power*) e velocidade do vento (*wind speed*)**, mantidas reconhecíveis pelo nome. Para compensar a anonimização, cada sensor acompanha metadados contendo: descrição textual curta, unidade de medida e **3 indicadores booleanos** informando se o canal é um sinal regular, um contador acumulado (*counter*) ou um ângulo (*angle*, ex.: yaw/pitch).
4. **Reescalonamento pela potência nominal:** Todas as variáveis de potência ativa e potência reativa foram normalizadas (divididas) pela potência nominal (*rated power*) da respectiva turbina, permitindo limpeza e modelagem direta da curva de potência em p.u. ($[0, 1]$) sem revelar o porte nominal da máquina.
5. **Padronização de status:** Modos operacionais proprietários foram consolidados em 6 códigos inteiros padronizados (`0` a `5`).

### 1.5 Códigos de Status Operacional (`status_type_id`)
A **Tabela 2** do artigo estabelece a semântica exata dos códigos de status atribuídos a cada linha SCADA e define quais estados são considerados **comportamento normal** para fins de treinamento de NBM e filtragem da métrica CARE:

| Status ID (`status_type_id`) | Descrição Oficial no Artigo | Considerado Normal (`Considered Normal`) | Papel no Treino NBM e no CARE Score |
| :---: | :--- | :---: | :--- |
| **`0`** | *Normal operation without limitations* (Operação normal sem restrições) | **`True`** | Incluído no treino normal e avaliado nas métricas pontuais |
| **`1`** | *Derated power generation with a power restriction* (Geração com restrição/curtailment) | **`False`** | Ignorado em Coverage/Accuracy; congela `Criticality` |
| **`2`** | *Asset is idling and waits to operate again* (Turbina em espera/idling aguardando vento) | **`True`** | Incluído no treino normal e avaliado nas métricas pontuais |
| **`3`** | *Asset is in service mode / service team is at the site* (Modo de manutenção/equipe em campo) | **`False`** | Ignorado em Coverage/Accuracy; congela `Criticality` |
| **`4`** | *Asset is down due a fault or other reasons* (Parada por falha ou outros motivos) | **`False`** | Ignorado em Coverage/Accuracy; congela `Criticality` |
| **`5`** | *Other operational states (system test, setup, ice build-up, or emergency power)* | **`False`** | Ignorado em Coverage/Accuracy; congela `Criticality` |

---

## 2. Anatomia dos Dados SCADA e Protocolo de Treino/Predição

### 2.1 Estrutura Tabular e Resolução das Features
Cada um dos 95 sub-datasets é fornecido como um arquivo CSV com amostragem uniforme de **10 minutos**. As colunas dividem-se em:
- **5 colunas descritivas fixas:**
  1. `id` (Row ID sequencial);
  2. `time_stamp` (carimbo de tempo de 10 min, deslocado para iniciar em 2022);
  3. `asset_id` (identificador anonimizado da turbina);
  4. `train_test` (partição temporal explícita indicando se a linha pertence ao bloco de `train` ou de `prediction`);
  5. `status_type_id` (inteiro de `0` a `5` conforme Tabela 2).
- **Colunas de medições de sensores (`81`? Não: `86`, `257` e `957` features de sensores ou totais conforme Tabela 1):** Para todo sensor físico base (54 no WF A, 63 no WF B, 238 no WF C), está presente a **média de 10 minutos**; para um subconjunto de sensores (especialmente amplo nos parques B e C, onde $63 \times 4 + 5 = 257$ e $238 \times 4 + 5 = 957$), incluem-se também o **mínimo, máximo e desvio-padrão** dentro da janela de 10 minutos. *(Nota aritmética importante: nos parques B e C, $63 \times 4 + 5 = 257$ e $238 \times 4 + 5 = 957$ demonstram exatamente que todos os sensores possuem as 4 estatísticas `avg/min/max/std` somadas às 5 colunas descritivas; no parque A, 54 sensores base + estatísticas parciais + 5 colunas descritivas totalizam 86 colunas).*

### 2.2 Divisão `train` vs. `prediction` e *Padding* Anti-Leakage
- **Bloco de Treino (`train`):** Contém sempre **1 ano completo** de histórico SCADA (cerca de $52.560$ timestamps de 10 min), com garantia de que ao menos $2/3$ das amostras estão em condição normal, permitindo aprender ciclos sazonais completos antes da inferência.
- **Bloco de Predição (`prediction`):** Contém de **4 a 98 dias** de dados subsequentes ao treino.
- **Janela do Evento (`event_start` a `event_end`) e *Padding*:** Dentro do bloco de predição existe um intervalo de evento demarcado por `event_start` e `event_end`, cercado por **quantidades variáveis de dados de preenchimento (*padding*) antes e depois do evento**. O artigo destaca que esse *padding* assimétrico foi inserido propositalmente para **impedir que algoritmos adivinhem o rótulo do dataset (`anomaly` vs `normal`) apenas pela duração total da série de predição**. Em sub-datasets anômalos, `event_end` coincide exatamente com o início da falha/parada reportada da turbina.

### 2.3 Diferença entre os Dois Níveis de Rotulagem (`event_label` vs. `status_type_id`)
O benchmark opera com uma hierarquia dupla de ground truth (Seção 3.1.3):
1. **Nível Macro — Rótulo de Evento (`event_label` do sub-dataset):** Indica se o período de predição daquele CSV contém um evento precursor de falha (`"anomaly"`, 44 casos) ou apenas operação regular (`"normal"`, 51 casos), delimitado por `[event_start, event_end]`. Nos eventos anômalos, esse intervalo marca os timestamps onde o modelo de detecção precoce **deve** sinalizar anomalia antes que a falha ocorra.
2. **Nível Micro — Rótulo de Estado Operacional (`status_type_id` por timestamp):** Indica o modo instantâneo reportado pelo controlador/operador (`0..5`) tanto no treino quanto na predição. Um sub-dataset com `event_label = "anomaly"` terá `status_type_id = 0` (operação aparentemente normal para o SCADA convencional!) durante a maior parte da janela precursora `[event_start, event_end]` — é justamente ali que reside o valor preditivo do detector.

### 2.4 Peculiaridades do Wind Farm A (EDP Portugal) vs. Wind Farms B e C (Offshore Alemanha)
A origem distinta dos dados impõe diferenças estruturais críticas no tratamento de cada parque:

| Aspecto | Wind Farm A (Baseado na EDP — Onshore Portugal) | Wind Farms B e C (Offshore Alemanha) |
| :--- | :--- | :--- |
| **Origem do `event_start`** | O logbook público da EDP registra **apenas o timestamp de início da falha**. Os autores estimaram `event_start` retroativamente via inspeção/análise dos dados pré-falha (o início real da degradação pode diferir do rotulado). | Definido em conjunto por análise de dados, **relatórios de serviço (*service reports*), logbooks e feedback direto do operador**. É altamente improvável que o rótulo comece cedo demais; se houver divergência, a anomalia real iniciou ainda antes. |
| **Origem do `status_type_id`** | **Não existia log contínuo de status na EDP.** Os autores sintetizaram o status conservadoramente a partir do logbook de falhas: **14 dias antes** de cada falha foram marcados como `Status ID = 4` (*fault*) e **3 dias após** a falha como `Status ID = 3` (*service mode*), evitando contaminar o treino com degradação pré-falha ou retorno pós-reparo. | Derivado diretamente dos modos operacionais reais fornecidos pelos operadores combinados com relatórios de manutenção em campo. |
| **Armadilha de *Missing Values*** | Valores ausentes padrão. | **Todos os valores faltantes foram substituídos por `0` pelo operador** antes da entrega. Longas sequências consecutivas de zeros não representam leitura física real e exigem tratamento explícito. |
| **Consistência do Status** | Sintético por janela fixa ($-14\text{d} / +3\text{d}$ em torno de falhas registradas). | O status frequentemente é registrado apenas por mudança de estado (*event/change-logged*); breves falhas de comunicação podem deixar o `status_type_id` defasado. Por isso, **é obrigatório validar normalidade cruzando status com vento e potência**. |

---

## 3. Formulação Matemática Exata do CARE Score e do Algoritmo de Criticality

O **CARE Score** avalia modelos de detecção precoce com limiar já calibrado (*threshold-specific*, ao contrário do AUC-ROC), combinando quatro dimensões complementares:
1. **C**overage ($F_{0.5}$ pontual nos 44 datasets com anomalia);
2. **A**ccuracy ($\text{Acc}$ pontual nos 51 datasets normais);
3. **R**eliability ($EF_{0.5}$ por evento sobre todos os 95 datasets via algoritmo de *Criticality*);
4. **E**arliness ($WS$, score ponderado temporalmente nos 44 datasets com anomalia).

### 3.1 Filtragem Prévia por Status Normal
Para o cálculo das métricas pontuais **Coverage** e **Accuracy**, todos os timestamps da janela de predição cujo `status_type_id` seja anormal segundo a Tabela 2 ($\text{status\_type\_id} \in \{1, 3, 4, 5\}$) são **removidos antes da avaliação**. A justificativa operacional é dupla: (i) estados de parada, curtailment ou manutenção são triviais de separar da operação nominal; e (ii) o operador do parque já está ciente deles via SCADA, logo incluí-los diluiria artificialmente a avaliação preditiva.

Sejam $\mathbf{g} \in \{0, 1\}^K$ o vetor de ground truth restrito aos $K$ timestamps com **status normal** ($\text{status\_type\_id} \in \{0, 2\}$) na janela de predição, e $\mathbf{p} \in \{0, 1\}^K$ as predições binárias correspondentes do modelo ($1 = \text{anomalia}$, $0 = \text{normal}$).

### 3.2 Coverage: $F_\beta$ Pontual ($\beta = 0.5$)
Aplicado exclusivamente aos **44 sub-datasets que contêm eventos anômalos**. Utiliza-se o $F_\beta$-score (Flach & Kull, 2015) com $\beta = \frac{1}{2}$ ($\beta^2 = 0.25$), atribuindo **peso maior à precisão do que ao recall** para penalizar excesso de falsos positivos:

$$F_\beta(\mathbf{g}, \mathbf{p}) = \frac{(1 + \beta^2) \cdot tp(\mathbf{g}, \mathbf{p})}{(1 + \beta^2) \cdot tp(\mathbf{g}, \mathbf{p}) + \beta^2 \cdot fn(\mathbf{g}, \mathbf{p}) + fp(\mathbf{g}, \mathbf{p})}$$

Para $\beta = 0.5$:

$$F_{0.5}(\mathbf{g}, \mathbf{p}) = \frac{1.25 \cdot tp(\mathbf{g}, \mathbf{p})}{1.25 \cdot tp(\mathbf{g}, \mathbf{p}) + 0.25 \cdot fn(\mathbf{g}, \mathbf{p}) + fp(\mathbf{g}, \mathbf{p})}$$

onde $tp(\mathbf{g}, \mathbf{p})$, $fn(\mathbf{g}, \mathbf{p})$ e $fp(\mathbf{g}, \mathbf{p})$ são as contagens de verdadeiros positivos, falsos negativos e falsos positivos nos pontos de status normal da janela de predição.

> **Nota de Errata Tipográfica na Eq. (1) do PDF Original (pág. 7):** No artigo impresso pela MDPI, o denominador da Equação (1) foi grafado com o parêntese fechado no final da expressão, `(1 + \beta^2 \cdot tp(\mathbf{g}, \mathbf{p}) + \beta^2 \cdot fn(\mathbf{g}, \mathbf{p}) + fp(\mathbf{g}, \mathbf{p}))`, omitindo o `)` logo após `\beta^2`. A forma algébrica correta e homogênea de Flach & Kull [34] — confirmada empiricamente pelos valores `All Anomaly = 0.70` e `Random = 0.60` reportados na Figura 2 do próprio artigo — é $(1 + \beta^2) \cdot tp(\mathbf{g}, \mathbf{p})$ no denominador, como escrito acima.

### 3.3 Accuracy: Reconhecimento de Operação Normal ($\text{Acc}$)
Aplicado exclusivamente aos **51 sub-datasets de comportamento puramente normal** (nos quais $tp = fn = 0$, o que tornaria $F_\beta \equiv 0$). Restringindo novamente $\mathbf{g}$ e $\mathbf{p}$ aos timestamps com status operacional normal ($\text{status\_type\_id} \in \{0, 2\}$), a Equação (2) define:

$$\text{Acc}(\mathbf{g}, \mathbf{p}) = \frac{tn(\mathbf{g}, \mathbf{p})}{fp(\mathbf{g}, \mathbf{p}) + tn(\mathbf{g}, \mathbf{p})}$$

Trata-se exatamente da **Especificidade** (*True Negative Rate* — TNR) pontual em séries livres de falhas: cada falso positivo reduz diretamente $\text{Acc}$.

### 3.4 Reliability: Algoritmo 1 (`Criticality`) e Event-Based $F_\beta$ ($EF_{0.5}$)
Para medir falsos alarmes no **nível de evento/dataset** sobre todos os **95 sub-datasets**, cada série de predição precisa primeiro ser convertida em uma decisão binária global: *"alarme de evento anômalo disparado"* ($1$) ou *"comportamento normal / sem alarme"* ($0$). Isso é feito pelo contador acumulativo de **Criticality** (Algoritmo 1, pág. 8).

Dados os timestamps de predição $t_1, \dots, t_N$ e as predições pontuais $p_{t_i} \in \{0, 1\}$, o vetor $\text{crit} \in \mathbb{N}^{N+1}$ é inicializado com zeros ($\text{crit}[0] = 0$) e atualizado passo a passo:

$$\text{crit}[i] = \begin{cases} \text{crit}[i - 1] + 1, & \text{se } t_i \text{ tem status normal e } p_{t_i} = 1 \\ \max\{\text{crit}[i - 1] - 1,\, 0\}, & \text{se } t_i \text{ tem status normal e } p_{t_i} = 0 \\ \text{crit}[i - 1], & \text{se } t_i \text{ tem status anormal} \end{cases} \quad \forall i \in \{1, \dots, N\}$$

Transcrição fiel da estrutura do **Algorithm 1 (*Criticality Algorithm*)** impresso na página 8 do artigo:

```text
Algorithm 1: Criticality Algorithm
crit <- [0, 0, ..., 0] in N^(N+1)
for i in {1, ..., N} do
    if s_{t_i} = 0 then                     // ramo de operação em status normal
        if p_{t_i} = 1 then
            crit[i] <- crit[i - 1] + 1
        else
            crit[i] <- max{crit[i - 1] - 1, 0}
        end if
    else                                    // ramo de status anormal: congela contador
        crit[i] <- crit[i - 1]
    end if
end for
crit <- crit[1 : N]
```

> **Nota Crítica de Implementação (Inversão Notacional no Texto da Pág. 8):** No parágrafo imediatamente anterior ao Algoritmo 1, o texto define "$s_{t_i} \in \{0, 1\}$ *where $1$ corresponds to a normal status and $0$ to an abnormal status*", mas na linha 3 do pseudocódigo escreve `if s_{t_i} = 0 then` (inspirado diretamente em `Status ID = 0` / flag booleana `is_abnormal == 0`). A semântica operacional inequívoca do algoritmo (confirmada pela explicação das 12 horas consecutivas logo abaixo do bloco) é: **o contador `crit` só incrementa (`+1`) ou decai (`-1` até `0`) durante timestamps de status operacional normal (`Status ID` $\in \{0, 2\}$); durante timestamps de status anormal (`Status ID` $\in \{1, 3, 4, 5\}$), o contador permanece congelado (`crit[i] = crit[i-1]`)**, evitando tanto disparar alarme durante paradas já conhecidas quanto zerar indevidamente um acúmulo prévio durante um curtailment ou manutenção breve.

**Regra de Decisão de Alarme por Limiar $t_c = 72$:**
Calculada a trajetória $\text{crit}[1:N]$ sobre toda a janela de predição do sub-dataset $d$, compara-se $\max_{1 \le i \le N} \text{crit}[i]$ ao limiar fixo **$t_c = 72$**:
- Para atingir criticidade $72$ em dados de 10 minutos, o modelo precisa detectar **no mínimo 72 anomalias consecutivas ($72 \times 10\text{ min} = 12\text{ horas}$ contínuas)** — ou um número total ainda maior caso haja intercalação com pontos normais (pois cada ponto normal subtrai $1$).
- Se o limiar é atingido/ultrapassado (texto da pág. 8: *"reach a criticality of 72"* / *"If the maximum criticality is below 72, the prediction is counted as a normal event prediction"* $\implies \hat{e}_d = \mathbb{I}[\max_i \text{crit}_d[i] \ge 72]$, embora uma frase vizinha use *"exceeded"*), o sub-dataset recebe predição de evento anômalo ($\hat{e}_d = 1$, alarme disparado); caso fique abaixo de $72$, recebe $\hat{e}_d = 0$ (sem alarme).
- Comparando o vetor de decisões de evento $\hat{\mathbf{e}} \in \{0, 1\}^{95}$ com os rótulos reais dos 95 sub-datasets $\mathbf{e} \in \{0, 1\}^{95}$ (44 positivos, 51 negativos), calcula-se o **Event-based $F_\beta$-score** com $\beta = 0.5$:

$$EF_{0.5} = F_{0.5}(\mathbf{e}, \hat{\mathbf{e}}) = \frac{1.25 \cdot TP_{\text{event}}}{1.25 \cdot TP_{\text{event}} + 0.25 \cdot FN_{\text{event}} + FP_{\text{event}}}$$

### 3.5 Earliness: Weighted Score ($WS$) com Decaimento Linear por Partes
Aplicado exclusivamente à janela exata de cada um dos **44 eventos anômalos** ($a$), formada pelos $M$ timestamps consecutivos $t_1 < t_2 < \dots < t_M$ entre `event_start` ($t_1$) e `event_end` ($t_M$, início da falha). Diferentemente do score do Numenta (que descartava detecções adicionais após o primeiro acerto), o $WS$ recompensa **todas** as detecções positivas dentro do evento, ponderando-as pela posição temporal relativa $r_i \in [0, 1]$ de $t_i$ dentro do intervalo do evento ($r_1 = 0$ no início da anomalia e $r_M = 1$ no início da falha, i.e., $r_i = \frac{t_i - t_1}{t_M - t_1}$):

$$w_{t_i} = w(r_i) = \begin{cases} 1, & \text{se } 0 \le r_i \le 0.5 \\ 2(1 - r_i), & \text{se } 0.5 < r_i \le 1.0 \end{cases}$$

Isto é:
- Na **primeira metade do evento anômalo** ($r_i \in [0, 0.5]$), toda anomalia detectada recebe **peso máximo $1.0$**;
- Na **segunda metade do evento** ($r_i \in (0.5, 1.0]$), o peso **decai linearmente de $1.0$ até $0.0$** conforme a turbina se aproxima da falha iminente (ex.: em $r = 0.6 \implies w = 0.8$; em $r = 0.8 \implies w = 0.4$; em $r = 1.0 \implies w = 0.0$, conforme Figura 1 da pág. 9).

Para o vetor de predições do evento $\mathbf{p}_a = (p_{t_1}, \dots, p_{t_M}) \in \{0, 1\}^M$ *(nota: o texto da pág. 9 escreve $p_{t_N} \in \{0,1\}^N$ por lapso tipográfico, mas o somatório da Equação 3 vai explicitamente de $i=1$ até $M$)*, a Equação (3) define:

$$WS(\mathbf{p}_a) = \frac{\sum_{i=1}^{M} w_{t_i} \cdot p_{t_i}}{\sum_{i=1}^{M} w_{t_i}}$$

### 3.6 Fórmula Final Ponderada do CARE Score e Regras de Corte/Penalidade
Sejam:
- $\overline{F_{0.5}} = \frac{1}{44} \sum_{a=1}^{44} F_{0.5}(\mathbf{g}_a, \mathbf{p}_a)$ a média aritmética de **Coverage** nos 44 datasets com anomalia;
- $\overline{WS} = \frac{1}{44} \sum_{a=1}^{44} WS(\mathbf{p}_a)$ a média aritmética de **Earliness** nos 44 datasets com anomalia;
- $EF_{0.5}$ o score global de **Reliability** por evento nos 95 datasets;
- $\overline{\text{Acc}} = \frac{1}{51} \sum_{n=1}^{51} \text{Acc}(\mathbf{g}_n, \mathbf{p}_n)$ a média aritmética de **Accuracy** nos 51 datasets normais.

A média ponderada base $WA$ (Equação 4) utiliza os pesos **$\omega_1 = 1$, $\omega_2 = 1$, $\omega_3 = 1$ e $\omega_4 = 2$** ($\sum_{i=1}^4 \omega_i = 5$), onde **$\overline{\text{Acc}}$ é o único componente com peso $2$** para equilibrar a importância dos datasets normais (avaliados por 1 sub-score pontual) frente aos datasets com anomalia (avaliados por 2 sub-scores pontuais, $\overline{F_{0.5}}$ e $\overline{WS}$):

$$WA := \frac{1}{\sum_{i=1}^{4} \omega_i}\left(\omega_1 \overline{F_\beta} + \omega_2 \overline{WS} + \omega_3 EF_\beta + \omega_4 \overline{\text{Acc}}\right) = \frac{1 \cdot \overline{F_{0.5}} + 1 \cdot \overline{WS} + 1 \cdot EF_{0.5} + 2 \cdot \overline{\text{Acc}}}{5}$$

Por fim, a Equação (5) impõe **duas travas severas de corte/penalidade** contra modelos degenerados ou ruidosos:

$$\text{CARE} := \begin{cases} 0, & \text{se nenhuma anomalia foi detectada (nenhum evento/ponto anômalo detectado)} \\ \overline{\text{Acc}}, & \text{se } \overline{\text{Acc}} < 0.5 \\ WA, & \text{caso contrário} \end{cases}$$

*(Nota sobre o 1º caso: no texto da pág. 9, os autores especificam "If no anomaly events were detected at all, the CARE score will be 0", e na Eq. 5 resumem "if no anomalies were detected" — zerando imediatamente estratégias conservadoras extremas como `All Normal` que teriam $WA = \frac{2 \times 1.0}{5} = 0.40$. Já o 2º caso derruba qualquer detector hiper-sensível cuja precisão em operação normal seja pior que cara-ou-coroa uniforme, $\overline{\text{Acc}} < 0.5$, ignorando seus ganhos em Coverage/Earliness).*

### 3.7 Extensão Ponderada por Custos de Manutenção (Equações 6 e 7)
Na Seção 3.3.5, os autores formulam uma variante opcional para cenários onde os custos de O&M de cada falha $a_1, \dots, a_N$ são conhecidos (como nos desafios *Hack the Wind* / *WeDoWind* da EDP, embora indisponíveis para os parques B e C). Dado um vetor de pesos financeiros $\boldsymbol{\omega} = (\omega_1, \dots, \omega_N)$, substituem-se as médias simples de Coverage e Earliness por médias ponderadas pelo custo da falha:

$$\overline{F_\beta^{\boldsymbol{\omega}}} := \frac{1}{\sum_{i=1}^{N} \omega_i} \sum_{i=1}^{N} \omega_i \cdot F_\beta(\mathbf{g}_{a_i}, \mathbf{p}_{a_i}), \qquad \overline{WS^{\boldsymbol{\omega}}} := \frac{1}{\sum_{i=1}^{N} \omega_i} \sum_{i=1}^{N} \omega_i \cdot WS(\mathbf{p}_{a_i})$$

---

## 4. Baselines Avaliados no Artigo e Resultados Quantitativos

### 4.1 Descrição Técnica e Hiperparâmetros dos 5 Baselines
Na Seção 4, os autores avaliam cinco abordagens sobre todos os 95 sub-datasets para validar o poder discriminativo do CARE Score:
1. **`All Anomaly` (Trivial):** Classifica todos os timestamps como anomalia ($p_{t_i} \equiv 1$).
2. **`All Normal` (Trivial):** Classifica todos os timestamps como operação normal ($p_{t_i} \equiv 0$).
3. **`Random` (Trivial — *Lower Bound* de Referência):** Sorteia independentemente $p_{t_i} \sim \text{Bernoulli}(0.5)$ (50/50) em cada timestamp. Define o piso competitivo ($\text{CARE} = 0.50$) que qualquer algoritmo útil precisa superar.
4. **`PCA + Isolation Forest` (`sklearn`):** Redução de dimensionalidade via **PCA preservando 99% da variância** seguida de `IsolationForest(n_estimators=100, contamination=0.09)`, com hiperparâmetros escolhidos por testes manuais.
5. **`Autoencoder NBM` (AE — Baseline Avançado do Fraunhofer IEE):** Evolução do método de Roelofs et al. (2021) [37]:
   - **Filtro Físico Adicional de Treino:** Além de exigir `status_type_id` normal (`0` ou `2`, Tabela 2), descarta do treino qualquer timestamp em que a **velocidade do vento esteja na faixa normal de operação da turbina mas a potência ativa seja próxima ou igual a zero** ($P \approx 0$).
   - **Treinamento do AE:** Split aleatório de **75% treino / 25% validação** sobre os dados normais do ano de treino; otimizador **Adam**, batch size `64`, até **200 épocas** com *early stopping* (paciência de **3 épocas consecutivas** sem queda na norma $L_2$ do erro de reconstrução na validação). Hiperparâmetros ajustados via **Optuna**.
   - **Calibração Distinta de Limiar por Parque:**
     - **Wind Farms A e B — Limiar Adaptativo ($\epsilon(\mathbf{x}) + \gamma$):** Uma rede neural regressora auxiliar (3 camadas, ativação ReLU, Adam, até 300 épocas com early stopping de 3 épocas, treinada nos 25% de validação normal do AE) mapeia o vetor de entrada SCADA $\mathbf{x}$ para a norma $L_2$ esperada do erro de reconstrução $\epsilon(\mathbf{x})$. Na predição, um timestamp é rotulado como anomalia se $RE(\mathbf{x}) > \epsilon(\mathbf{x}) + \gamma$, com sensibilidade $\gamma \in [0.2, 0.4]$ otimizada via Optuna por parque.
     - **Wind Farm C — Limiar Fixo por Máximo $F_{0.5}$:** Calcula-se a norma $L_2$ do erro de reconstrução em todos os dados de validação do AE (incluindo pontos anormais segundo `status_type_id`) e varrem-se os candidatos de limiar constante escolhendo aquele que maximiza o $F_{0.5}$ contra os rótulos derivados da Tabela 2.

A **Tabela 3** do artigo detalha a arquitetura exata e a calibração do Autoencoder para cada parque:

| Hiperparâmetro do Autoencoder NBM | Wind Farm A | Wind Farm B | Wind Farm C |
| :--- | :---: | :---: | :---: |
| **Unidades nas camadas ocultas do AE** | `44, 25, 4, 25, 44` (5 camadas, bottleneck 4) | `40, 15, 40` (3 camadas, bottleneck 15) | `133, 83, 20, 83, 133` (5 camadas, bottleneck 20) |
| **Taxa de aprendizado (*Learning rate*)** | `0.0018` | `0.003` | `0.0056` |
| **Ruído de regularização (*Noise*)** | `0.06` | `0` | `0` |
| **Tamanho do lote (*Batch size*)** | `64` | `64` | `64` |
| **Estratégia de Limiar (*Threshold*)** | Adaptativo (`NN + γ`) | Adaptativo (`NN + γ`) | Fixo (`max. F0.5-score` na validação) |
| **Unidades ocultas da NN de Limiar** | `23` | `36` | — |
| **Parâmetro de sensibilidade $\gamma$** | `0.344` | `0.234` | — |

### 4.2 Resultados Quantitativos Completos (Figuras 2 e 3 — Global sobre os 95 Sub-datasets)
> **Nota sobre granularidade reportada no artigo:** O paper publica os hiperparâmetros do AE separados por parque (Tabela 3), mas reporta os sub-scores e o CARE Score consolidados globalmente sobre os **95 sub-datasets** nas Figuras 2 e 3 (pág. 13), sem tabela desagregada de CARE por parque.

A tabela abaixo consolida todos os valores quantitativos extraídos diretamente das **Figuras 2 e 3** (pág. 13), incluindo a coluna analítica de verificação de $WA$ (Eq. 4) vs. regra de corte (Eq. 5):

| Modelo / Estratégia Baseline | Coverage $\overline{F_{0.5}}$ ($\omega_1 = 1$) | Earliness $\overline{WS}$ ($\omega_2 = 1$) | Reliability $EF_{0.5}$ ($\omega_3 = 1$) | Accuracy $\overline{\text{Acc}}$ ($\omega_4 = 2$) | Média Ponderada $WA$ (Eq. 4) | **CARE Score Final (Eq. 5 / Fig. 3)** | Diagnóstico / Regra Ativada |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **Autoencoder NBM (AE)** | `0.46` | `0.38` | **`0.69`** | **`0.88`** | `0.658` | **`0.66`** | **Melhor modelo** ($\overline{\text{Acc}} \ge 0.5 \implies WA$; alta confiabilidade e baixos falsos alarmes) |
| **Random (50/50)** | `0.60` | `0.50` | `0.43` | `0.50` | `0.506` | **`0.50`** | ***Lower bound* oficial** a ser superado por qualquer detector válido |
| **PCA + Isolation Forest** | `0.67` | `0.70` | `0.49` | `0.14` | *(0.428)* | **`0.14`** | **Penalizado pela trava $\overline{\text{Acc}} < 0.5$** ($\text{CARE} \leftarrow \overline{\text{Acc}} = 0.14$; excesso severo de falsos positivos) |
| **All Normal** | `0.00` | `0.00` | `0.00` | **`1.00`** | *(0.400)* | **`0.00`** | **Zerado pela trava de zero anomalias detectadas** |
| **All Anomaly** | **`0.70`** | **`1.00`** | `0.54` | `0.00` | *(0.448)* | **`0.00`** | **Zerado pela trava $\overline{\text{Acc}} < 0.5$** ($\text{CARE} \leftarrow \overline{\text{Acc}} = 0.00$) |

**Insights numéricos importantes dos resultados:**
- **Por que `All Anomaly` obtém $EF_{0.5} = 0.54$ (e não $\frac{1.25 \times 44}{1.25 \times 44 + 51} = 0.519$)?** Porque alguns sub-datasets possuem janelas de predição curtas (mínimo de 4 dias) ou períodos com status anormal filtrado onde o número de timestamps elegíveis com status normal fica abaixo de $t_c = 72$, impedindo que `crit` alcance 72 em alguns datasets normais curtos!
- **A armadilha do `contamination` fixo no Isolation Forest:** Com `contamination = 0.09` e PCA (99%), o Isolation Forest dispara anomalias profusamente, alcançando Coverage (`0.67`) e Earliness (`0.70`) superiores aos do Autoencoder (`0.46` e `0.38`), mas colapsa nos 51 datasets normais ($\overline{\text{Acc}} = 0.14$), acionando a cláusula punitiva da Equação (5) e ficando muito abaixo do `Random` (`0.14` vs. `0.50`).
- **O equilíbrio operacional do Autoencoder NBM (`0.66`):** Embora conservador na fração de pontos marcados dentro das janelas anômalas ($\overline{F_{0.5}} = 0.46$, $\overline{WS} = 0.38$), sua altíssima especificidade em operação normal ($\overline{\text{Acc}} = 0.88$, peso 2) combinada à consistência temporal de eventos ($EF_{0.5} = 0.69$) garante um score global robusto de `0.66`.

---

## 5. Limitações, Armadilhas e Lições Diretas para o Projeto Eólico

### 5.1 Limitações Intrínsecas Reportadas pelos Autores (Seção 5)
1. **Inadequação para classificação supervisionada direta por tipo de falha:** Como os 44 eventos distribuem-se entre diversos modos de falha distintos em 3 parques com dimensionalidades heterogêneas (86, 257 e 957 colunas), há poucos exemplos por classe de defeito. O dataset favorece arquiteturas semi-supervisionadas de **Modelagem de Comportamento Normal (NBM)** por turbina/parque, e não classificadores multiclasse fechados.
2. **Incerteza inevitável no timestamp exato de `event_start`:** Falhas eletromecânicas eólicas têm tempo de incubação variável e sofrem forte modulação ambiental (vento, temperatura). Especialmente no Wind Farm A (onde `event_start` foi inferido retroativamente sem relatórios de campo), um detector sensível pode flagrar degradação legítima *antes* do `event_start` anotado (sendo penalizado como $fp$ pontual no *padding* pré-evento) ou depois de um início estimado cedo demais.

### 5.2 Lições Diretas por Camada Arquitetural do `wind-ops-copilot`

#### Camada `replay` (Simulação de Streaming SCADA)
- **Fronteira estrita `train_test` e cadência de 10 min:** O motor de replay deve usar exclusivamente as linhas `train` (1 ano) para *fit*/calibração inicial do ativo e emitir apenas a partição `prediction` em streaming a cada 10 minutos simulados.
- **Proibição de cruzamento cronológico multi-dataset (`2022` shift):** Como cada CSV sofreu *year-shift* independente para começar em 2022, o replay **jamais deve correlacionar meteorologia ou vento simultâneo entre dois sub-datasets pelo `time_stamp`**, mesmo quando ambos pertencerem ao mesmo parque ou ao mesmo `asset_id`. Cada sub-dataset é um episódio autocontido.
- **Consciência de *padding* pré e pós-evento:** O replay não termina necessariamente em `event_end`; há *padding* após a falha/evento, exigindo que o pipeline lide com estados pós-parada (`Status ID` 3 e 4) sem quebrar o estado interno do stream.

#### Camada `detection` (Modelagem NBM, Filtragem e Alarme)
- **Dupla higiene obrigatória de dados de treino (Status + Curva de Potência):** Filtrar apenas `status_type_id in {0, 2}` **não basta** — devido a status *change-logged* travados (parques B e C) e janelas sintéticas (parque A), todo pipeline NBM deve replicar o filtro físico da Seção 4.2: remover do treino pontos com vento na faixa operacional e potência ativa $\approx 0$.
- **Sanitização de sequências de zeros nos Parques B e C:** Tratar blocos contínuos de `0.0` em múltiplos sensores nos parques B e C como *missing data* (dropout de aquisição) e nunca como leitura física válida, sob pena de distorcer scalers, PCA e erro de reconstrução.
- **Tratamento específico de canais `angle` e `counter`:** Usar os flags booleanos dos metadados dos sensores para aplicar codificação circular ($\sin\theta, \cos\theta$) em ângulos (yaw/pitch/direção do vento) e diferenciação ($\Delta x_t$) ou exclusão em contadores monotônicos antes de alimentar NBMs.
- **Design orientado à trava $\overline{\text{Acc}} \ge 0.5$ e $\omega_4 = 2$:** No CARE Score, falsos positivos em operação normal são fatais (se $\overline{\text{Acc}}$ cair de `0.50` para `0.49`, o CARE despenca imediatamente para `0.49` independentemente de quão cedo o modelo detecte falhas). Modelos baseados em quantil fixo de contaminação (como Isolation Forest com `contamination=0.09`) falham catastroficamente; limiares adaptativos condicionados ao ponto de operação ($\epsilon(\mathbf{x}) + \gamma$) são fortemente preferíveis.
- **Acumulador `Criticality` ($t_c = 72$, 12 h) como *debouncer* nativo de alarme:** Incorporar o Algoritmo 1 diretamente na camada de decisão de eventos do `wind-ops-copilot`, garantindo que apenas anomalias persistentes em operação normal (`status_type_id in {0, 2}`) acumulem rumo ao disparo de ordem de serviço, congelando o acumulador durante estados `1, 3, 4, 5`.

#### Camada `agent_rag` (Diagnóstico Contextual e Copiloto de O&M)
- **Tradução de canais anonimizados via dicionário de sensores:** Como os sensores (exceto vento e potências) são numerados genericamente, o agente RAG deve indexar a tabela de descrições, unidades físicas e tipos booleanos (`regular`, `counter`, `angle`) de cada parque para traduzir os *top-k* sensores de maior erro de reconstrução (RCA estilo Roelofs et al., 2021) em explicações físicas compreensíveis pelo engenheiro de manutenção.
- **Consciência de contexto operacional (`status_type_id`) sem vazamento de futuro:** Ao explicar um pico de resíduo, o agente deve consultar imediatamente `status_type_id`, vento e potência normalizada para distinguir anomalia incipiente genuína (`Status 0`) de curtailment (`Status 1`), gelo/teste (`Status 5`) ou retorno de manutenção (`Status 3`), sem jamais acessar `event_label` ou `event_start`/`event_end` fora do modo de auditoria pós-episódio.

#### Camada `ui` (Dashboard Operacional e Explicabilidade)
- **Visualização em dois estágios (Anomalia Pontual vs. Curva de `Criticality` / Limiar `72`):** Separar visualmente spikes pontuais de erro de reconstrução ($RE_t > \epsilon_t + \gamma$) do medidor acumulado de **Criticality** com linha horizontal de alarme em `72` (12 horas equivalentes), reduzindo fadiga de alarmes na sala de controle.
- **Faixas sombreadas de congelamento operacional:** Destacar na timeline os intervalos com `status_type_id` $\in \{1, 3, 4, 5\}$ onde o acumulador de criticidade fica em *hold* (congelado) e os pontos são excluídos de Coverage/Accuracy.
- **Painel executivo CARE de 4 eixos + antecedência em horas/dias:** Em modo de benchmark/backtest, exibir simultaneamente o radar/barras dos 4 sub-scores (**C**overage, **A**ccuracy, **R**eliability, **E**arliness), sinalizando explicitamente caso a trava $\overline{\text{Acc}} < 0.5$ tenha sido violada e destacando o *lead time* entre o instante em que `crit[i]` cruza `72` e o `event_end` (parada real da turbina).

---

## 6. Mapa Estrutural do PDF Original

| Seção no PDF | Título Original | Páginas | Conteúdo-Chave, Tabelas, Figuras e Equações |
| :--- | :--- | :---: | :--- |
| **Frontmatter & Abstract** | *Title, Abstract, Dataset DOI & License* | 1 | Metadados MDPI, resumo dos 89 anos / 36 turbinas / 3 parques (44 anomalias + 51 normais), DOI Zenodo `10.5281/zenodo.14006163` (CC BY-SA 4.0) |
| **1. Introduction** | *Introduction* | 1–2 | Contextualização de AD em SCADA eólico, limitação de datasets privados e visão geral das contribuições (dataset + CARE score) |
| **2. Related Work** | *Related Work* | 2–3 | Revisão de benchmarks (NAB, ADBench, Schmidl et al.), datasets eólicos abertos (EDP, *Hack the Wind*, *WeDoWind*), as 4 falhas de Wu & Keogh (2023) e métricas (Composite F-score, preceding-window-ROC, Numenta) |
| **3.1.1 Data Requirements** | *Materials and Methods — Data Requirements* | 4 | Os 7 requisitos de seleção de dados ( $\ge 1$ ano de treino, $\ge 2/3$ normal no treino, balanceamento, múltiplos parques/falhas) |
| **3.1.2 Dataset** | *Dataset* | 4–5 | Estrutura dos 95 CSVs (10 min, 1 ano treino + 4 a 98 dias predição com *padding*), 5 colunas descritivas, metadados de sensores, armadilhas de zeros/status e **Tabela 1** (*Summary of the dataset*: WF A, B, C e Overall) |
| **3.1.3 Data Labeling** | *Data Labeling* | 5–6 | Rotulagem em 2 níveis (`event_label` vs. `status_type_id`), janela sintética $-14\text{d}/+3\text{d}$ no WF A (EDP) e **Tabela 2** (*Status descriptions*: Status IDs `0` a `5` e flag `Considered Normal`) |
| **3.1.4 Anonymization** | *Anonymization* | 6 | Randomização consistente de `asset_id`, shift temporal para `2022`, numeração de features mantendo vento/potências e normalização pela potência nominal |
| **3.2.1–3.2.2 The CARE Score** | *Anomaly Detection Evaluation — The CARE Score & Score Definition* | 7–10 | Definição formal de Coverage (**Eq. 1**, $F_{0.5}$), Accuracy (**Eq. 2**), Reliability (**Algorithm 1: Criticality Algorithm** com $t_c = 72$ e $EF_{0.5}$), Earliness (**Figura 1** e **Eq. 3**, $WS$) e agregação CARE (**Eq. 4** com $\omega_4 = 2$ e **Eq. 5** com regras de corte) |
| **3.3 Comparison to Other Scoring Methods** | *Comparison to Other Scoring Methods & Score Modification* | 10–11 | Comparação analítica com $F_\beta$, $\text{Acc}$, Composite F-score e Numenta Score; extensão ponderada por custos de manutenção (**Eq. 6** e **Eq. 7**) |
| **4. Results** | *Results (4.1 Simple Approaches, 4.2 Autoencoder Approach, 4.3 Scoring)* | 11–13 | Configuração de `All Anomaly`, `All Normal`, `Random`, `PCA + Isolation Forest` e `Autoencoder NBM` (limiar adaptativo NN+$\gamma$ nos WF A/B e fixo no WF C), **Tabela 3** (hiperparâmetros do AE), **Figura 2** (4 sub-scores) e **Figura 3** (CARE Score final) |
| **5. Discussion & 6. Conclusions** | *Discussion & Conclusions* | 13–14 | Limitações (poucos exemplos por tipo de falha específica $\implies$ foco em NBM; incerteza em `event_start`) e síntese conclusiva |
| **Backmatter & References** | *Author Contributions, Funding, Abbreviations & References* | 14–16 | Financiamento BMWK, lista de abreviações e 39 referências bibliográficas |
