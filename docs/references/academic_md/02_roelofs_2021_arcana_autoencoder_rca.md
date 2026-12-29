---
title: "Autoencoder-based anomaly root cause analysis for wind turbines"
authors:
  - "Cyriana M.A. Roelofs"
  - "Marc-Alexander Lutz"
  - "Stefan Faulstich"
  - "Stephan Vogt"
year: 2021
venue: "Energy and AI (Elsevier), 4, 100065"
doi: "10.1016/j.egyai.2021.100065"
source_pdf: "docs/references/academic_pdfs/papers/02_roelofs_2021_arcana_autoencoder_rca.pdf"
datasets_evaluated:
  - "EDP Open Data (Wind Farm A)"
  - "German North Sea Offshore Wind Farm"
methods_defined:
  - "Undercomplete Autoencoder (400-15-400 / 1350-50-1350)"
  - "Mahalanobis Distance (MCD)"
  - "FDR Thresholding"
  - "ARCANA (L2 + L1 Sparse Bias Optimization)"
relevant_project_layers:
  - "detection"
  - "agent_rag"
  - "ui"
---

# Autoencoder-based anomaly root cause analysis for wind turbines (Roelofs et al., 2021)

## Ficha Técnica Resumida

| Campo | Detalhe |
| :--- | :--- |
| **Autores e Afiliações** | Cyriana M.A. Roelofs, Marc-Alexander Lutz, Stefan Faulstich (Fraunhofer IEE, Kassel) e Stephan Vogt (Fraunhofer IEE / Intelligent Embedded Systems, Universität Kassel) |
| **Publicação** | *Energy and AI* (Elsevier), Vol. 4, artigo 100065 (Aceito em 1 mar. 2021; publicado online em 5 mar. 2021) |
| **DOI / Licença** | [10.1016/j.egyai.2021.100065](https://doi.org/10.1016/j.egyai.2021.100065) — Open Access CC BY 4.0 |
| **Financiamento** | Projeto *ModernWindABS* (BMWi, grant `0324128`) e projeto *K-ES* (HMWK, ref. `511/17.001`) |
| **Datasets** | 1) **EDP Open Wind Farm Data** (5 turbinas de 2 MW, 55 sinais SCADA em médias de 10 min, 2016–2017; foco na turbina **T07** com erro artificial de anemômetro); 2) **Parque Eólico Offshore no Mar do Norte Alemão** (~250 sinais SCADA em médias de 10 min, 15 modos operacionais; casos reais de fev/2020 e mai/2020) |
| **Stack de Implementação** | Python 3.6.8, Keras 2.2.4, TensorFlow 1.14.0, scikit-learn 0.21.2, SciPy 1.3.0, NumPy 1.16.4, Pandas 0.24.2, Microsoft NNI (otimização bayesiana de hiperparâmetros) |
| **Contribuição Principal** | **ARCANA** (*Anomaly Root Cause Analysis*): método não supervisionado pós-detecção que formula a busca de causa raiz em Autoencoders como otimização esparsa ($L_2 + L_1$) via backpropagation padrão e Adam |

---

## 1. Problema, Escopo e Contribuição Central

Em parques eólicos offshore, os custos de Operação e Manutenção (O&M) podem representar até **30% do custo total de energia**. Como turbinas eólicas (WTs) operam em locais remotos e condições climáticas severas, detectar falhas precocemente **e** identificar sua causa raiz são requisitos essenciais para planejar intervenções de manutenção e evitar recorrências.

### Por que o erro de reconstrução bruto (RE) do Autoencoder falha na Análise de Causa Raiz
Autoencoders (AEs) treinados como *Normal Behavior Models* (NBMs) não supervisionados sobre dados SCADA saudáveis detectam desvios com eficácia quando o erro de reconstrução ($\tilde{x} - x$) ou o escore de anomalia sobe. Contudo, **o vetor de erro de reconstrução individual por sensor não identifica a causa raiz** devido ao fenômeno de propagação ou espalhamento (*smearing*):
- Mesmo quando apenas **uma ou duas variáveis de entrada** sofrem uma falha ou desvio físico real, a arquitetura totalmente conectada comprime todas as entradas no espaço latente $a = h(x)$ e reconstrói $\tilde{x} = g(a)$.
- Como os sensores SCADA são fortemente correlacionados e os pesos do codificador/decodificador acoplam essas dependências, **um erro pontual na entrada se propaga pela rede e distorce praticamente todas as saídas** (ilustrado na Fig. 5 do artigo).
- Consequentemente, sensores tecnicamente não relacionados à falha exibem altos erros de reconstrução escalados (*scaled RE*), mascarando a variável originadora e tornando a interpretação inviável em sistemas com dezenas ou centenas de sinais.

### Lacunas na literatura e diferencial do ARCANA
O artigo revisa métodos de explicabilidade (XAI) como LIME, DeepLIFT, Kernel SHAP aplicado a AEs (Antwarg et al., 2020), *Structured Denoising AE* (Tagawa et al., 2015) e otimização esparsa via gradiente proximal para tráfego de rede (Ikeda et al., 2018), apontando três limitações para SCADA eólico:
1. **Kernel SHAP** explica o RE de features individuais (não o escore global da anomalia) e assume **independência entre variáveis**, hipótese falsa em turbinas eólicas.
2. **Structured Denoising AE** exige conhecimento prévio da matriz de dependências entre sensores, impraticável com 250+ variáveis e múltiplos modos de falha.
3. Métodos anteriores não haviam sido validados em SCADA eólico nem implementados de forma agnóstica em frameworks padrão de *deep learning*.

O **ARCANA** resolve esse gargalo assumindo o princípio da **Navalha de Ockham** (falhas em WTs tendem a ser locais, afetando inicialmente um subconjunto pequeno de medições): em vez de ler diretamente $\tilde{x} - x$, ele otimiza um vetor de viés esparso $x_{\text{bias}}$ via **backpropagation padrão (Keras/TensorFlow) e Adam** para encontrar a menor correção de entrada que devolve a amostra ao comportamento normal reconstruído pelo AE.

---

## 2. Modelagem NBM com Autoencoder, Pré-processamento e Distância de Mahalanobis

### Arquitetura Undercomplete Autoencoder
O modelo NBM consiste em um codificador diferenciável $h: \mathbb{R}^d \to \mathbb{R}^e$ que projeta a entrada $x \in \mathbb{R}^d$ em uma representação latente comprimida $a \in \mathbb{R}^e$, seguido de um decodificador $g: \mathbb{R}^e \to \mathbb{R}^d$ que produz $\tilde{x} = g(h(x)) \approx x$. Com base em experimentos prévios de Vogt et al. (2019), o **Undercomplete AE** superou variantes regularizadas (*Denoising AE* e *Contractive AE*, que se mostraram menos sensíveis a desvios sutis).

- **Topologia:** Rede neural totalmente conectada (*MLP*) com **3 camadas ocultas** (melhor resultado entre arquiteturas de até 3 camadas).
- **Ativação e Otimização:** Função de ativação **PReLU** (*Parametric Rectified Linear Unit*) e otimizador **Adam** (learning rate, decay rate e épocas ajustados).
- **Tuning Bayesiano (Microsoft NNI):**
  - Espaço de busca: 100–600 neurônios na 1ª e 3ª camadas ocultas; 5–30 neurônios no gargalo (2ª camada) para o dataset EDP.
  - **Configuração EDP (55 features):** `400 - 15 - 400` neurônios (MAE de treino = `0,097`; MAE de validação = `0,010`).
  - **Configuração Offshore (~250 features):** `1350 - 50 - 1350` neurônios.
- **Função de Perda no Treino (Eq. 1):** Minimização do Erro Quadrático Médio (MSE):

$$\text{MSE} = \frac{1}{N} (\tilde{x} - x)^T \cdot (\tilde{x} - x)$$

onde $N$ é o número de features de entrada.

### Pipeline de Pré-processamento e Filtragem de Regime Normal
1. **Descarte de Features Esparsas (`> 20%` NaN):** Qualquer variável com valores ausentes em mais de **20%** dos timestamps é removida. No dataset offshore, contadores cumulativos (ex.: número de torções de cabo, energia produzida desde o comissionamento) também são descartados, mantendo apenas medições instantâneas/médias de 10 min.
2. **Imputação pela Média:** Lacunas restantes são preenchidas pela **média da feature no conjunto de treino**. Os autores justificam a preferência pela média em relação à interpolação linear porque falhas de comunicação SCADA frequentemente duram horas ou dias, cenário em que a média da lacuna se aproxima mais da média global do sensor do que de uma reta entre extremos.
3. **Padronização Z-score:** Cada feature é padronizada usando a **média empírica e o desvio padrão do conjunto de treino** ($\mu = 0, \sigma = 1$), essencial devido às escalas físicas heterogêneas dos sensores.
4. **Filtragem de Modos Normais e Sazonalidade:**
   - **Sazonalidade:** Exige-se **1 ano completo** de dados normais para treino (ex.: `2016-10-31` a `2017-10-31` na T07), permitindo que o AE aprenda variações sazonais sem gerar falsos positivos.
   - **EDP:** Treino restrito a instantes com **`power > 0`** (operação em produção), evitando que eventos raros como *technical standbys* sejam confundidos com falhas ou poluam o modelo. Anomalias detectadas em períodos `power <= 0` durante a inferência são ignoradas.
   - **Offshore:** Dentre 15 modos operacionais (*OP-modes*), apenas 5 são considerados normais para treino: `ready`, `start-up`, `production`, `shadowing` e `high wind shutdown`. Timestamps que misturam modos normais e anormais dentro da janela de 10 min são descartados.

### Baseline de Interpretação (`scaled RE`), Distância de Mahalanobis (MCD) e Calibração por FDR
Para comparar erros entre sensores na fase de inferência (baseline sem ARCANA), o erro elementar é normalizado pelo desvio padrão da variável **na janela de previsão** (Eq. 3):

$$\text{scaled RE}_i = \frac{x_i - \tilde{x}_i}{\text{std}(\mathbf{x}_i) + \epsilon}$$

onde $\epsilon$ evita divisão por zero.

Para a **detecção global da anomalia**, usar o RE simples assume incorretamente independência entre os erros residuais $(\tilde{x}_i - x_i)$. Embora o gargalo latente capture a maior parte das correlações, permanecem dependências residuais. Por isso, calcula-se o escore de anomalia $S_x$ via **Distância de Mahalanobis** (Eq. 2):

$$S_x = \sqrt{(\tilde{x} - x)^T \Sigma^{-1} (\tilde{x} - x)}$$

Como a matriz de covariância real $\Sigma$ das entradas é desconhecida e pode conter contaminações residuais no treino, utiliza-se um **estimador robusto de covariância** — especificamente o algoritmo rápido de *Minimum Covariance Determinant* (**Fast-MCD**, Rousseeuw & van Driessen, 1999).

Uma amostra $x$ é classificada como anômala se $S_x > th$. O limiar $th$ é calibrado fixando a **False Detection Rate (FDR)** sobre dados rotulados/históricos normais vs. anômalos (seguindo Lutz et al., 2020):
- **EDP (T07):** `FDR = 0.2` (admite até 1 falso alarme a cada 5 detecções).
- **Offshore (Mar do Norte):** `FDR = 0.8` (calibração deliberadamente mais sensível).

---

## 3. Formulação Matemática do Algoritmo ARCANA

Quando uma amostra ou janela de timestamps ultrapassa o limiar $th$, o ARCANA é acionado para explicar **quais entradas $x_i$ causaram a anomalia**.

### Função de Perda e Interpretação do Vetor de Viés
Define-se uma entrada corrigida hipotética $x_{\text{corr}} = x + x_{\text{bias}}$, onde $x_{\text{bias}} \in \mathbb{R}^d$ representa a perturbação necessária em cada sensor para remover o comportamento anômalo. A busca por $x_{\text{bias}}$ resolve o problema de minimização (Eq. 4):

$$\text{Loss} = (1 - \alpha)\frac{1}{2} \left\| x_{\text{corr}} - g(h(x_{\text{corr}})) \right\|_2 + \alpha \left\| x_{\text{corr}} - x \right\|_1$$

*(Nota: o segundo termo simplifica-se para $\alpha \|x_{\text{bias}}\|_1$; o primeiro termo atua sobre a norma $L_2$ do erro de reconstrução da entrada corrigida $x_{\text{corr}}$ com os pesos de $h$ e $g$ congelados).*

- **Termo de Fidelidade ao Modelo Normal ($(1 - \alpha)\frac{1}{2}\|x_{\text{corr}} - g(h(x_{\text{corr}}))\|_2$):** Força $x_{\text{corr}}$ a cair na variedade (*manifold*) de operação normal aprendida pelo AE, onde a reconstrução $g(h(x_{\text{corr}}))$ coincide com $x_{\text{corr}}$ e não dispara anomalia.
- **Termo de Esparsidade ($\alpha \|x_{\text{corr}} - x\|_1$):** Penaliza a norma $L_1$ de $x_{\text{bias}}$ para zerar desvios em variáveis não essenciais, garantindo que apenas o menor número possível de sensores explique a anomalia (Navalha de Ockham).

### Papel do Hiperparâmetro $\alpha$
O parâmetro $\alpha \in (0, 1]$ controla o compromisso entre normalização completa e esparsidade:
- **$\alpha \to 1$:** Apenas as variáveis mais determinantes recebem correções não nulas em $x_{\text{bias}}$ (máxima seletividade para causa raiz).
- **$\alpha \to 0$:** O otimizador fica livre para ajustar muitas features simultaneamente apenas para reduzir o erro de reconstrução, reproduzindo o problema de espalhamento e perdendo interpretabilidade.
- **Valor adotado no artigo:** **$\alpha = 0.8$**.

### Otimização via Backpropagation e Normalização por Janela
Diferentemente de Ikeda et al. (2018) (gradiente proximal), o ARCANA calcula os gradientes $\nabla_{x_{\text{bias}}} \text{Loss}$ via **backpropagation padrão** através da rede AE congelada e atualiza $x_{\text{bias}}$ usando o otimizador **Adam**.
- **Inicialização de $x_{\text{bias}}$:** Pode ser inicializado em zero, no vetor RE ($\tilde{x} - x$) ou em uma combinação ponderada; o artigo inicializa **`x_bias` com o próprio RE**.
- **Cálculo de Importâncias na Janela de Anomalia:** Como $x_{\text{bias}}(t)$ é obtido para cada timestamp $t$ dentro de uma janela anômala $W$, agrega-se o valor absoluto médio por feature e normaliza-se para que a soma das importâncias seja igual a $1$ ($100\%$):

$$\text{Importance}_i = \frac{\frac{1}{|W|} \sum_{t \in W} |x_{\text{bias}, i}(t)|}{\sum_{j=1}^{N} \left( \frac{1}{|W|} \sum_{t \in W} |x_{\text{bias}, j}(t)| \right)}$$

---

## 4. Experimentos e Estudos de Caso (EDP Turbina T07 + Offshore Mar do Norte)

### A. Experimento Controlado — EDP Wind Farm A (Turbina T07, 2 MW)
- **Setup:** 55 medições SCADA (10 min). Treino: `2016-10-31` a `2017-10-31` (`power > 0`). Teste: primeiros 7 dias de novembro de 2017 (período sem falhas registradas no *failure logbook*).
- **Falha sintética controlada:** A partir de 2 de novembro, adicionou-se um **erro linear crescente no tempo** à velocidade do vento ambiente medida pelo anemômetro, respeitando o limite de projeto da norma IEC 61400-1 ($\text{vento real} + \text{erro} \le 50\text{ m/s}$).
- **Comparação Quantitativa (`scaled RE` vs. `ARCANA`):**
  - **AE + `scaled RE` (Figs. 3 e 4):** O detector de Mahalanobis sinaliza corretamente a janela anômala (com crescimento acentuado a partir de 3 de novembro em operação normal). Porém, no ranking de `scaled RE`, a velocidade do vento é apenas **ligeiramente superior** à segunda colocada (*average generator bearing temperature*) e diversos outros sensores aparecem com erros altos no top-10/top-20, dificultando isolar a causa sem inspecionar manualmente cada série temporal.
  - **ARCANA (Figs. 6 e 7):** Atribui **importância superior a 80%** ao sensor de velocidade do vento, enquanto todas as demais variáveis ficam **abaixo de 10%**. Tanto no mapa de calor temporal de $x_{\text{bias}}$ quanto no gráfico de barras normalizado, a causa raiz fica inequívoca.

### B. Estudo de Caso Offshore 1 — Sensor de Velocidade do Vento Quebrado (Fev/2020)
- **Setup:** Parque offshore no Mar do Norte Alemão (~250 sensores, AE `1350-50-1350`, `FDR = 0.8`).
- **Janela da Anomalia:** `25/02/2020 04:30` até `29/02/2020 00:00` (todos os timestamps em OP-mode normal classificados como anômalos). Causa física confirmada com o operador: **sensor de velocidade do vento quebrado**.
- **Falha do `scaled RE` (Fig. 8, direita):** Como várias medições permaneceram constantes durante a falha, seu desvio padrão na janela ficou próximo de zero ($\text{std}(\mathbf{x}_i) \to 0$), inflando explosivamente o denominador da Eq. (3) e distorcendo as escalas. Além disso, sensores tecnicamente não relacionados — como **`voltage converter link`** — exibiram `scaled RE` elevado.
- **Resultado do ARCANA (Fig. 8, esquerda):** Aponta `wind speed measurement one` como causa dominante com **45%** de importância, seguido pela variável fisicamente acoplada `relative wind direction` com **15%** (somando **60%** da explicação nas duas medições diretamente ligadas ao escoamento/anemometria).

### C. Estudo de Caso Offshore 2 — Condutividade da Água do Conversor Pós-Retrofit (Mai–Jun/2020)
- **Janela da Anomalia:** `30/05/2020 08:40` até `02/06/2020 00:00`. Causa física: um subcomponente do conversor passou por **retrofit**, alterando a condutância da água de resfriamento do conversor (*converter water conductance*).
- **Falha do `scaled RE` (Fig. 9, direita):** Sugere erroneamente que a tensão do *power pack* (`voltage of the power pack`) ou outro sensor elétrico do conversor estaria se comportando de forma anômala, ocultando a causa verdadeira.
- **Resultado do ARCANA (Fig. 9, esquerda):** Identifica a medição de **condutividade da água (`water conductivity`)** como a maior contribuição (**~12%** de importância), variável que governa diretamente a condutância no conversor, seguida pela temperatura de avanço (*forerun temperature*, sem causa explicada pelos autores).
- **Lição operacional sobre Retreino Pós-Manutenção:** Anomalias disparam frequentemente logo após intervenções de serviço (retrofits, troca/reposição de óleo), sem representar falha crítica iminente. O ARCANA permite diagnosticar rapidamente que o desvio decorre da manutenção executada, indicando a necessidade de **retreinar o Autoencoder** para absorver o novo regime operacional normal.

---

## 5. Limitações, Armadilhas e Lições Diretas para o Projeto Eólico

### Camada `detection`
1. **Nunca usar `scaled RE` para atribuição de causa raiz:** Além do *smearing* inerente a AEs densos, a divisão por $\text{std}(\mathbf{x}_i) + \epsilon$ dentro da janela de anomalia explode quando sensores travam em valor constante (como no Caso Offshore 1). O diagnóstico de causa raiz deve rodar otimização ARCANA ($L_2 + L_1$) sobre o AE já treinado.
2. **Qualidade do NBM e Higiene de Dados:**
   - Exigir **1 ano de histórico normal** para cobrir sazonalidade térmica/eólica; janelas menores não foram validadas e tendem a gerar falsos alarmes sazonais.
   - Filtrar estritamente modos operacionais normais (`power > 0` ou lista explícita de OP-modes normais, descartando transições mistas em janelas de 10 min) e remover contadores cumulativos antes de treinar.
   - Adotar **Fast-MCD** para a matriz de covariância da Distância de Mahalanobis, pois a covariância empírica simples é vulnerável a outliers não filtrados no treino.
3. **Armadilhas do próprio ARCANA e Limitações Reconhecidas:**
   - **Sensibilidade ao $\alpha$:** `alpha = 0.8` funcionou bem nos dois domínios, mas valores baixos perdem esparsidade e valores próximos de `1.0` podem suprimir causas secundárias legítimas em falhas multifatoriais (como visto no Caso 2, onde a principal variável ficou em ~12%).
   - **Múltiplas explicações equivalentes:** Devido à alta colinearidade entre sensores SCADA, o problema de otimização pode ter múltiplos mínimos locais; os autores sugerem estender o ARCANA para uma formulação **Bayesiana** (multimodal) e uso de **ensembles de AEs**.
   - **Falsos positivos por cobertura incompleta e pós-manutenção:** Eventos normais raros ausentes do treino (ex.: rajadas extremas de vento) ou mudanças físicas legítimas após retrofits/troca de óleo geram anomalias persistentes até o **retreino do modelo**.

### Camada `agent_rag`
1. **ARCANA não substitui conhecimento de domínio:** Os autores enfatizam que o ARCANA apenas aponta *quais sensores contribuem*; cabe ao engenheiro (ou agente RAG) interpretar se o desvio é falha incipiente, condição ambiental atípica ou efeito esperado de O&M.
2. **Cruzamento obrigatório com Logbook de O&M e Ordens de Serviço:** Antes de escalar um alerta cujo top-ARCANA envolve fluidos, condutividade, lubrificação ou componentes recém-substituídos (como no Caso Offshore 2), o agente deve consultar o histórico recente de manutenção/retrofits no RAG e recomendar retreino do NBM em vez de abertura de ordem de reparo desnecessária.
3. **Raciocínio físico sobre pares acoplados:** O agente deve ser instruído com grafos/manuais de acoplamento físico (ex.: `wind speed` + `relative wind direction` apontando anemometria; `water conductivity` + `converter water conductance` apontando sistema de arrefecimento do conversor) e estar ciente de que variáveis secundárias (ex.: `forerun temperature` no Caso 2) podem aparecer no ranking sem relação causal direta evidente.

### Camada `ui`
1. **Visualização Primária em Barras Normalizadas + Heatmap Temporal:** Replicar a dupla apresentação validada no artigo:
   - Gráfico de barras horizontal/vertical com **ARCANA Importance (%)** normalizada (soma = 100%) para a janela de anomalia selecionada, destacando claramente o salto entre a causa dominante e a cauda.
   - **Mapa de calor temporal de $|x_{\text{bias}}|$** alinhado à linha do tempo do escore de Mahalanobis $S_x$ e ao limiar FDR, exibindo apenas os top-10/top-20 sensores para não poluir a tela.
2. **Sinalização de OP-modes e Supressão de `power <= 0`:** Diferenciar visualmente na timeline os timestamps descartados por modo operacional anormal/standby, evitando que o operador investigue desvios esperados fora de produção.
3. **Ação de Governança de Modelo na UI:** Incluir um fluxo explícito na janela de anomalia (*"Desvio decorrente de retrofit/manutenção — aprovar como novo normal e agendar retreino do AE"*), fechando o ciclo operacional identificado no Caso Offshore 2.

---

## 6. Mapa Estrutural do PDF Original

| Seção / Elemento | Conteúdo Principal | Páginas |
| :--- | :--- | :---: |
| **Metadados, Highlights & Abstract** | Resumo executivo, afiliações Fraunhofer IEE / Universität Kassel, problema da explicabilidade em AEs e introdução ao ARCANA | p. 1 |
| **1. Introduction** | Custos de O&M offshore (até 30%), motivação para detecção precoce + RCA e visão geral do artigo | pp. 1–2 |
| **2. Related work** | 2.1 AE em SCADA eólico; 2.2 Explicação de modelos ML (LIME, DeepLIFT, SHAP, XGBoost/RF); 2.3 Explicação de anomalias em AE (Kernel SHAP, Structured DAE, VAE gradients, Ikeda et al. e diferenciais do ARCANA) | pp. 2–3 |
| **3. Autoencoder based anomaly detection and interpretation** | **Fig. 1** (AE simples); **3.1 Method** (MSE Eq. 1, Mahalanobis Eq. 2, Fast-MCD, FDR=0.2, AE `400-15-400` PReLU/Adam); **3.1.1 Data preparation** (`>20%` NaN, imputação média, z-score); **3.1.2 RE** (`scaled RE` Eq. 3); **3.2 Data set** (EDP T07, `power > 0`, erro linear no vento IEC 61400-1, **Fig. 2**); **3.3 Results** (**Fig. 3** heatmap/anomalias e **Fig. 4** top-10 `scaled RE`) | pp. 3–5 |
| **4. ARCANA (Anomaly root cause analysis)** | **Fig. 5** (propagação/smearing de erro na rede AE); **4.1 Method** (função de perda $L_2 + L_1$ Eq. 4, $x_{\text{corr}} = x + x_{\text{bias}}$, $\alpha = 0.8$, backpropagation + Adam, normalização na janela); **4.2 Data set**; **4.3 Results** (**Fig. 6** heatmap ARCANA e **Fig. 7** top-10 com `>80%` no sensor de vento) | pp. 5–6 |
| **5. Application of ARCANA on offshore WT SCADA data** | **5.1 Method** (AE `1350-50-1350`, `FDR = 0.8`); **5.2 Data set** (Mar do Norte, ~250 sensores, remoção de contadores, 5 OP-modes normais de 15); **5.3.1 Case study one** (sensor de vento quebrado 45% + direção relativa 15%, **Fig. 8**); **5.3.2 Case study two** (retrofit e condutividade da água do conversor 12% + necessidade de retreino, **Fig. 9**) | pp. 6–7 |
| **6. Discussion and outlook** | Limitações (eventos normais raros, necessidade de conhecimento de domínio, comparação futura com outros XAI, ensembles e extensão Bayesiana de ARCANA) e ambiente Python/Keras/TF/NNI | pp. 7–8 |
| **7. Summary, Acknowledgements & References** | Síntese final, declaração de interesses, financiamentos (*ModernWindABS*, *K-ES*) e 33 referências bibliográficas (`[1]`–`[33]`) | pp. 8–9 |
