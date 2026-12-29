---
title: "Anomaly Detection in Wind Turbines: Persistence-Based Alarm Confirmation for False-Alarm Mitigation and Detection-Latency Trade-Offs"
authors:
  - "Welker Facchini Nogueira"
  - "Miguel Angelo de Carvalho Michalski"
  - "Arthur Henrique de Andrade Melani"
  - "Luiz David Ricarte de Souza Custodio"
  - "Demetrio Cornilios Zachariadis"
  - "Gilberto Francisco Martha de Souza"
year: 2026
venue: "Sensors (MDPI), 26(12), 3896"
doi: "10.3390/s26123896"
institution: "Escola Politécnica da Universidade de São Paulo (USP)"
source_pdf: "docs/references/academic_pdfs/papers/05_nogueira_2026_persistence_alarm_confirmation_wind.pdf"
datasets_evaluated:
  - "OpenFAST Rotor Unbalance Simulations"
  - "EDP Open Data Turbine T07 (SCADA 10-min)"
methods_evaluated:
  - "Isolation Forest"
  - "OC-SVM"
  - "RMWPCA (pcw & Q-statistic)"
  - "Autoencoder"
  - "Flip-Flop Temporal Persistence Rule"
relevant_project_layers:
  - "detection"
  - "agent_rag"
  - "ui"
---

# Síntese Técnica: Confirmação de Alarmes Baseada em Persistência Temporal para Turbinas Eólicas (Nogueira et al., 2026)

## Ficha Técnica Resumida

- **Título completo:** *Anomaly Detection in Wind Turbines: Persistence-Based Alarm Confirmation for False-Alarm Mitigation and Detection-Latency Trade-Offs*
- **Autores:** Welker Facchini Nogueira, Miguel Angelo de Carvalho Michalski, Arthur Henrique de Andrade Melani, Luiz David Ricarte de Souza Custodio, Demetrio Cornilios Zachariadis, Gilberto Francisco Martha de Souza
- **Instituição:** Departamento de Engenharia Mecatrônica e de Sistemas Mecânicos & Departamento de Engenharia Mecânica, Escola Politécnica da Universidade de São Paulo (USP)
- **Publicação:** *Sensors* (MDPI), 2026, Vol. 26, Issue 12, Artigo 3896 — DOI: `10.3390/s26123896`
- **Histórico editorial:** Submetido em 23 abr. 2026 | Revisado em 03 jun. 2026 | Aceito em 16 jun. 2026 | Publicado em 19 jun. 2026
- **Financiamento:** FDTE, FUSP e CNPq (bolsa 303986/2022-0)
- **Ideia central:** Em monitoramento baseado em modelos de comportamento normal (NBM), o comportamento operacional do sistema de alarme (falsos positivos, omissões e latência de detecção) é governado de forma mais determinante pela **política de confirmação temporal no nível de decisão** do que pela escolha isolada do algoritmo detector de anomalias.

---

## 1. Problema, Escopo e Arquitetura Orientada à Decisão (5 Camadas)

### 1.1 O Problema Industrial e a Lacuna Decisória

Modelos não supervisionados/semi-supervisionados treinados exclusivamente em dados de operação saudável (*Normal Operating Condition*, NOC) — como *Isolation Forest* (IF), *One-Class Support Vector Machine* (OC-SVM), *Principal Component Analysis* (PCA) e *Autoencoders* (AE) — são padrão em turbinas eólicas porque registros de falhas reais são escassos, heterogêneos e frequentemente sem rótulo preciso de início físico (*fault onset*, $t_{\text{fault}}$).

Contudo, esses detectores reagem não apenas à degradação mecânica ou térmica, mas também à variabilidade operacional legítima (mudanças de velocidade do vento, turbulência, ações de controle e transientes de carga). Quando um alarme é disparado por **uma única excedência isolada de limiar** ($n = 1$), ocorrem dois modos de falha opostos:
1. **Exposição excessiva a falsos alarmes:** gera fadiga de alarme (*alarm fatigue*) e perda de confiança do operador, fazendo com que alertas válidos passem a ser ignorados.
2. **Supressão agressiva ou baixa sensibilidade:** atrasa a detecção ou produz omissões (*missed detections* / falsos negativos), elevando o risco operacional em falhas incipientes ou de evolução lenta.

O artigo argumenta que esse *trade-off* não pode ser resolvido apenas no nível do modelo algorítmico; ele precisa ser tratado explicitamente no **nível de decisão**, desacoplando a geração de evidência de anomalia da lógica de confirmação de alarme.

### 1.2 Arquitetura Orientada à Decisão em 5 Camadas

Para isolar o efeito das políticas de decisão das diferenças internas entre famílias algorítmicas (baseadas em partição, margem, projeção e reconstrução), o trabalho propõe um *pipeline* padronizado em **cinco camadas** (Figura 1, p. 5):

1. **Camada 1 — Dados e *Features* (*Data and Feature Layer*):** ingestão de séries temporais (simuladas e SCADA reais), construção de vetores de atributos e aplicação do particionamento canônico em cinco subconjuntos mutuamente exclusivos, sem vazamento de dados.
2. **Camada 2 — Modelos de Detecção de Anomalias (*Anomaly Detection Models*):** treinamento exclusivo com dados saudáveis (padronizados via *z-score* calculado apenas sobre o conjunto de treino) para gerar escores contínuos de desvio, **sem introduzir limiares nem regras de alarme**.
3. **Camada 3 — Indicador de Saúde (*Health Indicator Layer*, `HI(t)`):** abstração unificada que converte saídas heterogêneas (implícitas ou explícitas) em trajetórias escalares ou vetoriais comparáveis ao longo do tempo.
4. **Camada 4 — Camada de Decisão (*Decision Layer*):** composta por três blocos explícitos:
   - *Thresholding* (fronteiras nativas em IF/OC-SVM ou quantis superiores não-paramétricos de NOC em RMWPCA/AE);
   - *Temporal Persistence Rule* (regra *flip-flop* causal com parâmetro explícito $n$, separando o sinal binário instantâneo $z(t)$ do estado de alarme persistente $a(t)$);
   - *Operational Risk Interpretation* (avaliação pelas consequências operacionais observáveis: falsos alarmes, omissões e atraso de intervenção).
5. **Camada 5 — Desfechos de Alarme e Avaliação (*Alarm Outcomes and Evaluation*):** cálculo de métricas de classificação (Acurácia, Precisão, *Recall*, *F1-score*, TPs, TNs, FPs, FNs) **sobre o estado de alarme persistente $a(t)$** — não sobre $z(t)$ bruto — combinado com indicadores temporais ($\text{index}_{\text{det}}$, $t_{\text{det}}$ e latência $t_{\text{det}} - t_{\text{fault}}$).

---

## 2. Metodologia: Particionamento Canônico, Modelos NBM, FMSA/FMOA e Persistência Temporal

### 2.1 Domínios Avaliados e Engenharia de Variáveis

O estudo avalia duas realidades complementares sob exatamente a mesma lógica metodológica:

#### A. Simulações Controladas no OpenFAST (Desbalanceamento de Rotor)
- **Resolução temporal:** sinais brutos segmentados em janelas não sobrepostas de $\Delta t = 30\text{ s}$ (horizonte de extração de *features*, distinto do horizonte de confirmação de alarme).
- **16 *features* selecionadas (Tabela 1, p. 6):**
  - 9 variáveis de vibração triaxial da nacele (`NcIMUTVxs`, `NcIMUTVys`, `NcIMUTVzs` — axial, radial vertical e radial horizontal), cada uma com **RMS**, **zero-to-peak** e **amplitude do 1º harmônico da frequência de rotação do rotor ($1\times$ FFT)**;
  - 7 variáveis operacionais/aerodinâmicas médias: `WindHubVelX_mean` (m/s), `GenSpeed_mean` (rpm), `RotTorq_mean` (kN·m), `RotPwr_mean` (kW), `RotSpeed_mean_rpm` (rpm), `GenPwr_mean` (kW) e `GenTq_mean` (kN·m).
- **Cenários experimentais (4 condições):** duas severidades discretas após $t_{\text{fault}}$ (**$3\times$** e **$5\times$** o desbalanceamento *baseline*) combinadas com duas condições de medição (**sem ruído** e com **ruído gaussiano branco aditivo igual a 10% do RMS** de cada sinal).
- **Estrutura de blocos operacionais (Figura 2, p. 6):** o intervalo com falha foi subdividido em **9 blocos** em degrau combinando 3 velocidades de vento ($7$, $10{,}5$ e $14\text{ m/s}$) com 3 níveis de turbulência ($12\%$, $14\%$ e $16\%$), gerando assinaturas de desbalanceamento fortemente dependentes do regime de carga.

#### B. Caso Industrial Real: SCADA EDP Open Data — Turbina T07
- **Contexto:** turbina T07 de um parque eólico *offshore* no Golfo da Guiné (África Ocidental), período de janeiro de 2016 a dezembro de 2017, com agregação nativa de $\Delta t = 10\text{ min}$ e falha documentada de **mancal principal** (*main bearing fault*).
- **Filtro operacional obrigatório (p. 8):** descarte de todos os registros com potência ativa abaixo de **`100 kW`** (`GrdProdPwr < 100 kW`) para eliminar partidas, paradas e operação ociosa.
- **Seleção de variáveis via FMSA/FMOA (Tabela 2, p. 7):** aplicação conjunta de *Failure Mode and Symptoms Analysis* (FMSA) e *Failure Mode and Observability Analysis* (FMOA) para preservar a cadeia causal *mecanismo de falha $\to$ sintoma observável $\to$ sinal monitorado*, retendo **4 variáveis térmicas e de carga**:
  - `AmbWindSpeed` — velocidade do vento ambiente (m/s);
  - `GenBearTemp` — temperatura do mancal 1 do gerador (°C);
  - `GenBear2Temp` — temperatura do mancal 2 do gerador, lado acionamento/*drive-end* (°C);
  - `GrdProdPwr` — potência ativa produzida entregue à rede (kW).

### 2.2 Particionamento Canônico em 5 Subconjuntos Mutuamente Exclusivos (Sem Vazamento)

Para garantir separação estrita entre aprendizado, definição de limiar e avaliação (p. 7–8), os dados são divididos em **5 subconjuntos disjuntos**:

| Subconjunto | Conteúdo e Regra de Definição | Uso Exclusivo |
| :--- | :--- | :--- |
| **`fault evaluation`** | **Simulado:** amostras em $3\times$ ou $5\times$ balanceadas com igual número de amostras saudáveis.<br>**SCADA T07:** os **60 dias anteriores à parada documentada** (horizonte operacional conservador, já que o *event log* não informa o instante físico exato de início da degradação). | Avaliação final de *Recall*, FNs e latência. |
| **`healthy evaluation`** | **SCADA T07:** os **60 dias imediatamente anteriores** à janela de 60 dias de falha.<br>**Simulado:** amostras saudáveis pareadas no conjunto balanceado de avaliação. | Avaliação de especificidade e FPs fora do treino/limiar. |
| **`threshold`** | **1/3** dos dados saudáveis remanescentes. | Estimação não-paramétrica dos limiares NOC (RMWPCA e AE). |
| **`training`** | **60%** dos 2/3 saudáveis restantes (40% do saudável remanescente). | Ajuste de *z-score* e treinamento dos modelos NBM (10-fold CV em IF/OC-SVM). |
| **`testing`** | **40%** dos 2/3 saudáveis restantes (26,7% do saudável remanescente). | Validação interna durante seleção de modelos saudáveis. |

- **Preservação temporal e anti-vazamento:** embora a seleção entre treino/teste/limiar seja aleatória sobre a fração saudável restante, **a ordem temporal é preservada dentro de cada subconjunto**, e a normalização *z-score* usa estritamente média e desvio-padrão de `training`.

### 2.3 Modelos NBM Avaliados e Parametrização (Tabelas 3 e 4, p. 9)

- **Isolation Forest (IF — baseado em partição):** busca em grade 10-fold CV.
  - *Simulado:* `contamination = 0.02`, `n_estimators = 256`, `MaxSamples = 1`, `MaxFeatures = 1` (ACC treino: 97,96%; ACC teste: 98,72% sem ruído / 98,86% com 10% ruído).
  - *SCADA T07:* `contamination = 0.07`, `n_estimators = 512`, `MaxSamples = 1`, `MaxFeatures = 1` (ACC treino: 98,00%; ACC teste: 98,16%).
- **One-Class SVM (OC-SVM — baseado em margem):** kernel RBF, busca em grade 10-fold CV ($\nu \in [0{,}01, 0{,}10]$, $\gamma \in \{2^{-5}, \dots, 2^2\}$).
  - *Simulado e SCADA T07:* $\gamma = 0{,}03125$, $\nu = 0{,}01$, 20 vetores de suporte (ACC teste: 98,31%–98,55% no simulado; 99,12% na T07).
- **RMWPCA (`pcw` e `Q-statistic` — baseado em projeção):** subespaço de referência fixo sobre `training` saudável + janela móvel sem centragem (*second central moment* em vez de covariância, capturando tanto desvios de correlação quanto deslocamentos de magnitude absoluta), nível de confiança de **99,973%**.
  - *Simulado:* janela $w = 12$ amostras (6 min).
  - *SCADA T07:* janela $w = 480$ amostras (~80 h contínuas de operação válida).
- **Autoencoder (AE — baseado em reconstrução):** rede *feedforward* simétrica com ativações `tanh`, sem regularização explícita ($L_1 = 0$, $L_2 = 0$), confiança de MSE em **99,973%**.
  - *Simulado:* 9 camadas ocultas, arquitetura `[16, 13, 8, 5, 3, 2, 3, 5, 8, 13, 16]`.
  - *SCADA T07:* 3 camadas ocultas, arquitetura `[4, 2, 1, 2, 4]`.

### 2.4 Definições Explícitas vs. Implícitas de `HI(t)` (Tabela 5, p. 10)

| Técnica | Saída Bruta do Modelo | Definição de `HI(t)` Adotada | Tipo de `HI` | Estratégia de Limiarização |
| :--- | :--- | :--- | :--- | :--- |
| **IF** | Escore de anomalia $s(x)$ | $HI(t) = s(x_t)$ (escalado) | **Implícito** (nativo do modelo), escalar | Fronteira intrínseca aprendida no treino |
| **OC-SVM** | Função de decisão $f(x)$ | $HI(t) = -f(x_t)$ (distância à fronteira) | **Implícito** (nativo do modelo), escalar | Fronteira intrínseca aprendida no treino |
| **RMWPCA (`pcw`; `Q`)** | $Q(t)$; $pcw_i(t)$ | $HI_Q(t) = Q(t)$;<br>$HI_{pcw}(t) = [pcw_1(t), pcw_2(t), pcw_3(t)]$ | **Explícito** (derivado), escalar / vetorial | Quantis superiores não-paramétricos de NOC (`threshold` subset) |
| **AE** | Erro de reconstrução | $HI(t) = \text{MSE}[x(t), \hat{x}(t)]$ | **Explícito** (derivado), escalar | Quantis superiores não-paramétricos de NOC (`threshold` subset) |

> **Interpretação física complementar no RMWPCA:** a estatística **$Q(t)$** mede variância residual fora do subespaço saudável (sensível a desvios de amplitude/energia), enquanto **$pcw(t)$** (*percentage component weight*) rastreia a redistribuição de variância entre os principais componentes (sensível a quebras de correlação mesmo quando a variância residual total ainda parece nominal).

### 2.5 Regra *Flip-Flop* Causal de Persistência Temporal ($T_p = n \Delta t$)

Na Camada 4 (Seção 3.4.2, p. 11–12), a saída binária instantânea $z(t) \in \{0, 1\}$ ($1$ = excedência de limiar) é filtrada por uma **regra *flip-flop* causal simétrica com memória** para produzir o estado de alarme persistente $a(t) \in \{0, 1\}$:
- **Ativação (`0 -> 1`):** exige **$n$ observações anômalas consecutivas** ($z(t) = 1$ por $n$ passos seguidos). Qualquer $z(t) = 0$ interrompe e **zera** o contador de ativação.
- **Desativação (`1 -> 0`):** exige **$n$ observações normais consecutivas** ($z(t) = 0$ por $n$ passos seguidos). Observações normais isoladas não limpam um alarme já ativo.
- **Tempo físico de confirmação:** $T_p = n \Delta t$. Assim, um mesmo $n = 5$ equivale a **$2{,}5\text{ min}$** no simulado ($\Delta t = 30\text{ s}$), mas a **$50\text{ min}$** no SCADA 10-min ($\Delta t = 10\text{ min}$).
- **Índice de detecção ($\text{index}_{\text{det}}$):** primeira amostra em que $a(t)$ passa a $1$ — ou seja, o ponto operacional de confirmação do alarme após os $n$ passos consecutivos, e não a primeira excedência bruta.

---

## 3. Resultados Quantitativos (Simulações OpenFAST + Caso Real SCADA EDP T07)

### 3.1 *Baseline* Imediato ($n = 1$) nas Simulações OpenFAST (Tabela 6, p. 14)

| Cenário | Técnica | Accuracy | Precision | Recall | F1-Score | TPs | TNs | FPs | FNs |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **no noise; 3× baseline** | IF | 0.76 | 0.89 | 0.60 | 0.72 | 300 | 462 | 38 | 200 |
| | OC-SVM | 0.81 | 0.98 | 0.64 | 0.77 | 318 | 492 | 8 | 182 |
| | RMWPCA-pcw | 0.67 | 0.99 | 0.35 | 0.52 | 175 | 499 | 1 | 325 |
| | RMWPCA-Q | 0.56 | 0.98 | 0.12 | 0.21 | 60 | 499 | 1 | 440 |
| | AE | 0.83 | 0.99 | 0.66 | 0.80 | 332 | 498 | 2 | 168 |
| **10% RMS noise; 3× baseline** | IF | 0.77 | 0.89 | 0.62 | 0.73 | 308 | 461 | 39 | 192 |
| | OC-SVM | 0.81 | 0.98 | 0.63 | 0.76 | 314 | 492 | 8 | 186 |
| | RMWPCA-pcw | 0.73 | 0.97 | 0.47 | 0.63 | 236 | 492 | 8 | 264 |
| | RMWPCA-Q | 0.53 | 1.00 | 0.07 | 0.12 | 33 | 500 | 0 | 467 |
| | AE | 0.82 | 0.99 | 0.65 | 0.78 | 323 | 496 | 4 | 177 |
| **no noise; 5× baseline** | IF | 0.76 | 0.89 | 0.60 | 0.72 | 300 | 462 | 38 | 200 |
| | OC-SVM | 0.81 | 0.98 | 0.64 | 0.77 | 318 | 492 | 8 | 182 |
| | RMWPCA-pcw | 0.83 | 1.00 | 0.67 | 0.80 | 335 | 499 | 1 | 165 |
| | RMWPCA-Q | 0.78 | 1.00 | 0.55 | 0.71 | 277 | 499 | 1 | 223 |
| | AE | 0.93 | 1.00 | 0.85 | 0.92 | 427 | 498 | 2 | 73 |
| **10% RMS noise; 5× baseline** | IF | 0.76 | 0.89 | 0.60 | 0.72 | 300 | 462 | 38 | 200 |
| | OC-SVM | 0.81 | 0.98 | 0.64 | 0.77 | 318 | 492 | 8 | 182 |
| | RMWPCA-pcw | 0.83 | 0.98 | 0.67 | 0.80 | 337 | 492 | 8 | 163 |
| | RMWPCA-Q | 0.69 | 1.00 | 0.38 | 0.55 | 191 | 500 | 0 | 309 |
| | AE | 0.90 | 0.99 | 0.80 | 0.89 | 402 | 496 | 4 | 98 |

**Leitura dos dados simulados:**
- Em $n = 1$, a precisão agregada já é alta (0,89–1,00), mas os gráficos temporais (Figura 4, p. 16) revelam que os FPs (ex.: 38–39 no IF; 8 no OC-SVM) ocorrem como **picos isolados antes de $t_{\text{fault}}$ ou nas transições entre os 9 blocos de vento/turbulência**, tornando o comportamento do alarme instável para o operador.
- Sob baixa carga (blocos de menor velocidade de vento), a resposta vibracional ao desbalanceamento $3\times$ é fraca, derrubando o *Recall* (especialmente do `RMWPCA-Q`, que cai para 0,07–0,12).

### 3.2 *Baseline* Imediato ($n = 1$) no Caso Real SCADA EDP T07 (Tabela 7, p. 24)

| Cenário | Técnica | Accuracy | Precision | Recall | F1-Score | TPs | TNs | FPs | FNs |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Turbina T07** | IF | 0.61 | 0.89 | 0.26 | 0.41 | 1214 | 4276 | 143 | 3418 |
| *(main bearing fault)* | OC-SVM | 0.59 | 0.93 | 0.22 | 0.35 | 998 | 4339 | 80 | 3634 |
| | RMWPCA-pcw | 0.63 | 0.99 | 0.27 | 0.42 | 1246 | 4412 | 7 | 3386 |
| | RMWPCA-Q | 0.49 | — | 0.00 | — | 0 | 4419 | 0 | 4632 |
| | AE | 0.55 | 0.93 | 0.12 | 0.21 | 555 | 4379 | 40 | 4077 |

**Leitura do caso real SCADA T07:**
- Todas as técnicas ativas exibem alta precisão (0,89–0,99), porém **baixo *Recall* (0,00–0,27)** e grande volume de FNs (3386–4632).
- `RMWPCA-pcw` alcança a melhor acurácia (0,63), melhor *Recall* (0,27) e apenas 7 FPs em 4419 amostras saudáveis, provando ser mais sensível a mudanças de correlação térmica/potência do que indicadores puramente baseados em magnitude residual: o `RMWPCA-Q` falha completamente em disparar ($TP = 0$ em todo o horizonte e para todo $n$).
- Os desvios da degradação real do mancal manifestam-se como **episódios intermitentes** que permanecem próximos aos níveis nominais durante longos trechos de carga moderada e cruzam o limiar apenas em janelas específicas.

### 3.3 Efeito da Variação de Persistência ($n = 1 \dots 20$, Figuras 5–10 e 12)

1. **Supressão rápida e agnóstica ao modelo de Falsos Positivos em $n = 3 \dots 5$:** tanto nas simulações (Figura 7, p. 20) quanto na T07 (Figura 12a, p. 26), valores modestos de persistência ($n \approx 3$ a $5$) eliminam quase todos os falsos positivos. Isso comprova que FPs em $n=1$ vêm de excedências transitórias isoladas, e não de instabilidade contínua dos modelos.
2. **Migração do erro para Falsos Negativos e degradação do *F1-score* quando $n$ é excessivo:** ao aumentar $n$ em direção a 20 (e 50 nas Figuras 5–6), o modo de erro dominante migra rapidamente para **FNs** em falhas fracas ($3\times$) e, sobretudo, na falha gradual intermitente da T07 (Figura 12b–c). Enquanto cenários $5\times$ mantêm bom desempenho até persistências moderadas, na T07 **nenhuma faixa de $n$ forma um platô estável de *F1-score*** — aumentar $n$ mantém baixo o F1 ou reduz o *Recall*.
3. **Atraso em degrau (saltos abruptos em $\text{index}_{\text{det}}$):** como a regra *flip-flop* exige $n$ passos **consecutivos** sem interrupção, enquanto o mesmo episódio anômalo suporta o comprimento $n$, $\text{index}_{\text{det}}$ cresce apenas passo a passo; porém, assim que $n$ excede a duração contínua daquele episódio, o contador zera e a confirmação **salta abruptamente** para um episódio posterior (na T07, concentrando alertas no fim da janela de 60 dias para RMWPCA-pcw e AE — Figura 12d, p. 26) ou resulta em omissão total.
4. **Vantagem potencial de regras acumulativas / $m$-de-$n$ sobre *flip-flop* rígido:** os próprios autores destacam explicitamente (Seção 3.4.2, p. 11, e Seção 5, p. 30) que janelas deslizantes tolerantes do tipo **$m$-out-of-$n$** (ou regras acumulativas) evitam que quedas pontuais abaixo do limiar zerem todo o histórico de confirmação, reduzindo a penalidade severa sobre falhas intermitentes — tendo ficado fora do experimento principal apenas para não introduzir um segundo hiperparâmetro livre.

---

## 4. Limitações, Armadilhas e Lições Diretas para o Projeto Eólico

### 4.1 Por que `Criticality Counter` (CARE) + Gate `ISA-18.2` supera o *Flip-Flop* Consecutivo Rígido no Wind Farm A

Nos dados reais do projeto (ex.: degradações térmicas lentas de mancal, caixa multiplicadora ou gerador no *Wind Farm A*, análogas ao comportamento da T07), a variabilidade do vento faz com que a temperatura e o escore de anomalia oscilem ao redor do limiar conforme o regime de carga cai e sobe.
- **Armadilha do *flip-flop* consecutivo rígido:** uma única amostra de vento baixo que traga $z(t) = 0$ zera completamente $n - 1$ amostras consecutivas de anomalia, provocando **saltos abruptos na latência de detecção** e **explosão de falsos negativos** para $n$ moderado/alto — exatamente o fenômeno documentado na Figura 12d da T07.
- **Superioridade da arquitetura híbrida `Criticality Counter` + Gate `ISA-18.2`:**
  - Um **contador de criticidade acumulativo** (com incremento em anomalia e decaimento gradual ou limitado na normalidade, em vez de *reset* instantâneo a zero) integra evidência fraca/intermitente ao longo de ciclos de vento baixo e alto, preservando *Recall* precoce sem exigir $n$ amostras ininterruptas.
  - Acoplado a um **Gate `ISA-18.2`** (histerese / *deadband* explícita + *on-delay* / *off-delay* ou critério $m$-de-$n$ + estado operacional válido), obtém-se a mesma supressão de *chattering* e FPs em $n=3\dots5$ observada no artigo, sem sacrificar a detectabilidade de degradações térmicas lentas.

### 4.2 Limitações Reconhecidas no Estudo

- **Amostragem industrial única ($N=1$):** apenas uma falha real documentada (T07, mancal principal), impossibilitando generalização estatística por frota ou por modo de falha sem validação multi-turbina.
- **Rotulagem conservadora de 60 dias na T07:** como não há *timestamp* real de início físico da falha, amostras ainda quase saudáveis no início da janela de 60 dias entram como positivas, comprimindo o *Recall* nominal de todos os métodos.
- **Desacoplamento sensor-falha na T07:** a avaliação usa variáveis de temperatura dos mancais do gerador/acionamento disponíveis no SCADA público para uma falha rotulada no mancal principal, ilustrando na prática como acoplamento indireto reduz observabilidade e amplifica a intermitência do `HI(t)`.
- **Regra puramente binária e simétrica:** o mesmo $n$ governa ativação e desativação, sem considerar criticidade do componente, custo de inspeção ou severidade da excursão ($HI(t) - \tau$).

### 4.3 Lições Diretas por Camada do Projeto

| Camada do Projeto | Lições Acionáveis Extraídas do Artigo |
| :--- | :--- |
| **`detection`** | 1. **Desacoplar explicitamente NBM, `HI(t)` e Gate de Decisão:** nunca embutir lógica de alarme dentro do modelo; tratar parâmetros de persistência como configuração explícita do domínio/componente.<br>2. **Filtro de potência mínima (`< 100 kW`):** manter bloqueio rigoroso de regimes de partida/parada/ocioso antes da inferência.<br>3. **Monitorar correlação além de magnitude:** `RMWPCA-pcw` superou `Q-statistic` ($0{,}27$ vs $0{,}00$ *Recall* na T07), reforçando que desvios multivariados de correlação (ex.: resíduos de modelo térmico normalizado por carga + AE/PCA) detectam degradação incipiente antes de excedências puras de amplitude.<br>4. **Particionamento sem vazamento e *z-score* só no `training`:** preservar ordem temporal dentro dos *splits* e jamais calibrar *thresholds* com dados de falha.<br>5. **Evitar *flip-flop* consecutivo puro:** preferir *Criticality Counter* / janela $m$-de-$n$ + Gate ISA-18.2 para degradações térmicas intermitentes, ajustando $T_p = n \Delta t$ conforme a resolução ($\Delta t = 10\text{ min}$). |
| **`agent_rag`** | 1. **Explicar latência e não-disparo pelo acoplamento FMSA/FMOA:** quando o agente diagnosticar alertas tardios ou intermitentes, contextualizar o acoplamento físico sensor–falha e o efeito do regime de vento/carga (por que um pico sumiu em vento fraco).<br>2. **Distinguir `HI(t)` de alarme confirmado:** na explicação técnica ao engenheiro de O&M, separar claramente excedência pontual $z(t)=1$ (ruído/transiente de troca de regime) de evento persistente confirmado $a(t)=1$ ou criticidade acumulada. |
| **`ui`** | 1. **Exibir trajetória contínua de `HI(t)` + banda NOC + marcadores de confirmação:** replicar o padrão visual das Figuras 5, 6 e 11 — mostrar o *Health Indicator* contínuo sobre a faixa sombreada de normalidade, diferenciando visualmente excedências isoladas (pré-confirmação) do ponto de alarme confirmado ($t_{\text{det}}$).<br>2. **Expor política de persistência em tempo físico ($T_p = n \Delta t$):** mostrar ao operador/engenheiro quantas janelas de 10 min ou horas de persistência estão configuradas e o *trade-off* explícito entre ruído de alarme e latência. |

---

## 5. Mapa Estrutural do PDF Original

| Seção / Bloco | Conteúdo Principal | Páginas |
| :--- | :--- | :---: |
| **Metadados & Abstract** | Identificação MDPI, resumo estruturado e palavras-chave | p. 1 |
| **1. Introduction** | Motivação RCM/PHM, escassez de dados de falha, fadiga de alarme vs risco de omissão, contribuições | p. 2–3 |
| **2. Theoretical Background** | Revisão de IF, OC-SVM, RMWPCA e AE; lacuna da persistência tratada como heurística | p. 3–5 |
| **3. Methodology** | Visão geral em 5 camadas (**Fig. 1**) | p. 5 |
| **3.1 Data and Feature Layer** | OpenFAST 30 s (**Fig. 2**, **Tab. 1**), ruído 10% RMS, EDP T07 10-min FMSA/FMOA (**Tab. 2**), 5 subconjuntos canônicos | p. 5–8 |
| **3.2 Anomaly Detection Models** | Filtro `< 100 kW`, *z-score* no treino, hiperparâmetros e acurácias de referência (**Tab. 3** e **Tab. 4**) | p. 8–9 |
| **3.3 Health Indicator (HI)** | Unificação de `HI(t)` implícitos (IF, OC-SVM) e explícitos (RMWPCA-Q/pcw, AE MSE) (**Tab. 5**) | p. 9–10 |
| **3.4 Decision Layer** | *Thresholds* NOC, regra causal *flip-flop* $T_p = n \Delta t$, interpretação operacional do risco | p. 11–12 |
| **3.5 Alarm Outcomes and Evaluation** | Métricas sobre estado persistente $a(t)$, $\text{index}_{\text{det}}$, $t_{\text{det}}$, latência e omissões | p. 12–13 |
| **4. Results and Discussion** | Estrutura de avaliação ($n=1$ e varredura $n \in [1, 20]$) | p. 13 |
| **4.1 Simulated Dataset Results** | Resultados OpenFAST $n=1$ (**Tab. 6**, **Fig. 3–4**) e impacto de $n$ (**Fig. 5–10**) | p. 13–23 |
| **4.2 SCADA Dataset Results** | Resultados Turbina T07 $n=1$ (**Tab. 7**, **Fig. 11**) e impacto de $n$ (**Fig. 12**) | p. 24–27 |
| **4.3 Results Discussion** | Síntese comparativa simulado vs real, papel do acoplamento físico e ajuste dinâmico de persistência | p. 27–29 |
| **5. Conclusions** | Conclusões, limitações (caso único T07) e 4 frentes futuras (incluindo regras $m$-de-$n$ e custo) | p. 29–30 |
| **Backmatter & References** | Contribuições, financiamento, lista de abreviações e 49 referências bibliográficas | p. 30–33 |
