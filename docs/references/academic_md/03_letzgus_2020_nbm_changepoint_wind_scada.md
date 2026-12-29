---
title: "Change-point detection in wind turbine SCADA data for robust condition monitoring with normal behaviour models"
authors: ["Simon Letzgus"]
year: 2020
venue: "Wind Energy Science, 5, 1375–1397"
doi: "10.5194/wes-5-1375-2020"
source_pdf: "docs/references/academic_pdfs/papers/03_letzgus_2020_nbm_changepoint_wind_scada.pdf"
subsystems_covered: ["Gearbox", "Generator", "Pitch/Hydraulic", "Electrical/Transformer", "Ambient"]
methods_defined: ["Kernel Change-Point Detection (Laplace/RBF/Linear)", "Batch-SD Bandwidth Heuristic", "Quadratic Cost-Based Penalty", "Operational & Ambient Linear Detrending"]
relevant_project_layers: ["replay", "detection"]
---

# Síntese Técnica: Change-Point Detection em Dados SCADA para Normal Behaviour Models Robustos (Letzgus, 2020)

## Ficha Técnica Resumida

- **Autor e Afiliação:** Simon Letzgus (Machine Learning Group, Technische Universität Berlin, Alemanha).
- **Publicação:** *Wind Energy Science*, vol. 5, pp. 1375–1397, publicado em 27 de outubro de 2020 (`doi:10.5194/wes-5-1375-2020`).
- **Base Empírica Analisada:** 600 séries temporais SCADA (resolução original de 10 min) selecionadas dentre ~2.000 séries de 33 turbinas multi-MW (com caixa multiplicadora e gerador DFIG, comissionadas após 2013, em 3 parques de complexidade moderada), cobrindo >2 anos (~2,5 anos) dentro dos primeiros 5 anos de operação; adicionalmente subdivididas ao meio em 1.200 subséries de ~1 ano.
- **Implementação de Referência:** Algoritmo *offline* em Python usando programação dinâmica via biblioteca `ruptures` (Truong et al., 2020), código aberto sob licença GPL (`doi:10.5281/zenodo.3728023`).
- **Configuração Vencedora:** Pré-processamento físico (filtro `<10%` potência nominal + regressão linear em potência, RPM e temperatura ambiente + agregação diária com `>= 3 h`) + **Kernel Laplaciano** + **heurística `batch-SD`** ($k=20$) + **penalidade quadrática baseada em custo** ($\alpha_{\text{cost}} \cdot C(\tau=0)^2$).
- **Desempenho Global (2 anos):** Validação automática de séries com acurácia de **91,0%**, precisão de **92,5%**, recall de **80,8%** e **F1 = 0,862** ($\alpha_{\text{cost}}=145$); seleção automática de sequências (margem $\pm 60$ dias) com acurácia de **80,0%**, precisão de **84,1%**, recall de **63,9%** e **F1 = 0,726** ($\alpha_{\text{cost}}=150$). No modo conservador ($\alpha_{\text{cost}}=200$), remove os ~62% sinais afetados mais severos com **precisão de 96,6%** na validação (4 FPs em 598 sinais).

---

## 1. Problema, Escopo e Contribuição Central

Modelos de Comportamento Normal (*Normal Behaviour Models*, NBMs) são a técnica dominante de detecção semi-supervisionada de anomalias em dados SCADA de turbinas eólicas, especialmente para monitoramento térmico do trem de força (*drivetrain*), responsável pela maior parte do *downtime*. O pressuposto fundamental de um NBM é dispor de um conjunto de treino limpo que represente exclusivamente o estado saudável do componente.

Na prática industrial de grandes frotas, porém, a presença de **pontos de mudança estrutural (*change points*, CPs)** — alterações abruptas ou graduais no processo gerador dos dados ao longo do tempo — corrompe o treinamento dos NBMs: o modelo acaba ajustado a múltiplos regimes operacionais, inclusive regimes defeituosos ou pós-manutenção, inviabilizando a detecção confiável de desvios térmicos. Embora amplamente citado na literatura (e.g., Schlechtingen & Santos, 2011; Tautz-Weinert & Watson, 2017; Leahy et al., 2019), Letzgus (2020) é o **primeiro estudo sistemático a quantificar a prevalência real de CPs em dados SCADA de campo e propor uma solução automatizada, não paramétrica e escalável**.

### Principais Achados Empíricos do Estudo (600 Sinais / 33 Turbinas / >2 Anos)

1. **Prevalência Crítica:** Exatamente **1/3 de todos os 600 sinais analisados** apresentou pelo menos um CP durante o horizonte de ~2,5 anos. Menos de 5% dos sinais afetados exibiram 3 ou mais CPs.
2. **Distribuição por Subsistema (Figura 2c e Apêndice B1):**
   - **Gearbox** (111 sinais: *gear bearing*, *gearbox*, *gear oil temp*, *gear oil pressure*): subsistema mais afetado, com **mais de 50%** dos sinais contendo CPs.
   - **Pitch system** (150 sinais: *pitch converter*, *pitch motor*, *hydraulic oil temp*): ~30% afetados (muitos ligados a distúrbios sistemáticos nos sensores de temperatura de motor de *pitch* em um dos parques).
   - **Ambient conditions** (48 sinais: *ambient temp*, *tower temp*): ~30% afetados (derivas severas de sensores de temperatura).
   - **Generator** (195 sinais: *bearing*, *winding*, *cooling temp*), **Electrical system** (30 sinais: *transformer*, *box temp*) e **Others** (69 sinais: *shaft bearing*, *nacelle*, *rotor break temp*): menor proporção relativa, mas ainda com presença relevante de anomalias temporárias e permanentes.
3. **Taxonomia Qualitativa e Física das Mudanças (Seção 2.2):**
   - **Temporárias vs. Permanentes:** Mudanças temporárias consistem em um par de CPs (início de falha/anomalia seguido de retorno ao padrão original após manutenção corretiva). Mudanças permanentes não revertem e costumam decorrer de manutenção preventiva (ex.: troca de fluido refrigerante elevando o patamar térmico do mancal da *gearbox*, Fig. 3a), alteração de *setpoints* de controle, ou falhas não descobertas/não corrigidas.
   - **Graduais vs. Abruptas:** Mudanças graduais são quase exclusivamente associadas a falhas em desenvolvimento (ex.: elevação progressiva da temperatura do óleo hidráulico, Fig. 3b), enquanto mudanças abruptas podem ser tanto falhas quanto intervenções de manutenção (ex.: queda temporária na pressão do óleo da *gearbox* por problema no filtro de lubrificação, corrigida em manutenção programada, Fig. 3c).
   - **Assimetria da Física de Falha:** Em sensores de temperatura, falhas raramente produzem temperaturas médias sistematicamente menores; em sensores de pressão de óleo, ocorre o oposto (falhas tendem a reduzir a pressão).
4. **Processo de Anotação (Ground Truth):** Como *logs* SCADA e registros de manutenção nem sempre capturam todas as quebras estruturais, a anotação manual combinou *logs*, histórico de manutenção, inspeção visual em múltiplas resoluções (sinais brutos e normalizados) e comparação cruzada (*trending*) com pelo menos 5 turbinas vizinhas do mesmo parque, com revisão por pares.

---

## 2. Pré-processamento Físico de SCADA e Formulação de Kernel CPD

A alta volatilidade ambiental e sazonal dos sinais SCADA de 10 min mascara quebras estruturais cuja amplitude é pequena frente à variância operacional regular. O autor demonstra que a viabilidade da detecção via *kernel* depende criticamente de três etapas de pré-processamento antes da segmentação.

### 2.1 Pré-processamento Físico de Sinais SCADA (Seção 4.1)

1. **Remoção de Períodos Não Operacionais (`< 10%` da Potência Nominal):**
   - Todos os registros com potência ativa inferior a 10% da potência nominal da turbina são descartados.
   - **Justificativa:** elimina transições partida/parada e valores padrão pré-definidos (*default/frozen values*) frequentemente gravados pelos sensores durante paradas ou manutenções.
2. **Normalização Operacional e Ambiental via Regressão Linear (Eq. 8):**
   - Cada sinal alvo é ajustado por uma regressão linear simples sobre três variáveis físicas dominantes: potência ativa ($X_P$), rotação do rotor ($X_{\text{rpm}}$) e temperatura ambiente ($X_{T_{\text{amb}}}$), subtraindo-se a parcela predita para obter o resíduo estacionário desprovido de sazonalidade e regime de carga:
     $$\text{signal}^* = f(X_P, X_{\text{rpm}}, X_{T_{\text{amb}}}) = w_1 \cdot X_P + w_2 \cdot X_{\text{rpm}} + w_3 \cdot X_{T_{\text{amb}}} + c \quad \text{(Eq. 8)}$$
   - **Por que linear?** Baixo custo computacional, remoção eficaz de efeitos externos/sazonais e incapacidade de sofrer *overfitting* sobre eventuais CPs presentes no sinal alvo (ao contrário de redes neurais ou modelos não lineares complexos).
   - **Ressalva crítica sobre os regressores:** os próprios regressores ($X_P, X_{\text{rpm}}, X_{T_{\text{amb}}}$) não podem ser pré-processados contra si mesmos; se houver um CP em $X_{T_{\text{amb}}}$, ele induzirá CPs espúrios em todos os sinais térmicos correlacionados. Mitigação: regredir os regressores contra turbinas vizinhas antes, ou aplicar regra verificando detecções simultâneas de CP em todos os sinais correlacionados ao mesmo regressor.
3. **Reamostragem Diária Condicional ($\ge 3\text{ h}$ operacionais):**
   - O sinal normalizado é agregado pela média diária apenas nos dias com **pelo menos 3 horas de dados operacionais válidos** ($\ge 18$ intervalos de 10 min).
   - **Justificativa:** extrai a assinatura térmica estacionária diária e reduz $T$ em duas ordens de grandeza (de ~105.000 pontos em 2 anos para $\le 730$ pontos), tornando tratável a complexidade quadrática $\mathcal{O}(T^2)$ da matriz de Gram dos métodos de *kernel*.

### 2.2 Formulação Matemática de Kernel Change-Point Detection (Seções 3.1–3.2)

Assume-se uma série temporal estacionária por partes $X = \{X_1, X_2, \dots, X_T\} \in \mathbb{R}^d$, particionada em $N \ge 1$ segmentos homogêneos $s = \{s_1, \dots, s_N\}$ separados por $N - 1$ CPs desconhecidos $\tau_1^* < \tau_2^* < \dots < \tau_{N-1}^*$ (Eq. 1):

$$s = \{s_1, s_2, \dots, s_N\} = \{\{X_0, \dots, X_{\tau_1}\}, \{X_{\tau_1+1}, \dots, X_{\tau_2}\}, \dots, \{X_{\tau_{N-1}}, \dots, X_T\}\} \quad \text{(Eq. 1)}$$

A estimativa conjunta do número e das posições dos CPs é formulada como seleção de modelo penalizada (Lavielle, 2005; Arlot et al., 2019), resolvida de forma exata por **programação dinâmica** (Bellman, 1958; Guédon, 2013; pacote `ruptures`):

$$\hat{\tau} = \arg\min_{\tau} C(\tau) + P(\tau), \quad \text{onde } C(\tau) = \sum_{n=1}^{N} C(s_n) \quad \text{(Eq. 2)}$$

Para dispensar premissas paramétricas sobre a família de distribuição de cada sensor SCADA e detectar alterações inclusive em momentos de ordem superior, adota-se o critério de mínimos quadrados em espaço de Hilbert com núcleo reprodutor (*RKHS*, Harchaoui & Cappé, 2007), usando o *kernel trick* $k(x, x') = \langle \Phi(x), \Phi(x') \rangle_{\mathcal{H}}$ (Eq. 3):

$$C(\tau) = \frac{1}{T}\sum_{t=1}^{T} k(X_t, X_t) - \frac{1}{T}\sum_{n=1}^{N}\left[\frac{1}{\tau_n - \tau_{n-1}}\sum_{i=\tau_{n-1}+1}^{\tau_n}\sum_{j=\tau_{n-1}+1}^{\tau_n} k(X_i, X_j)\right], \quad \tau_0 = 0 \quad \text{(Eq. 4)}$$

Foram avaliados três *kernels* positivos semidefinidos (Eq. 5):
- **(i) Linear:** $k_{\text{lin}}(x, y) = \langle x, y \rangle$
- **(ii) Laplaciano (Laplace):** $k_{\text{lp}}(x, y) = \exp\left(-\frac{\|x - y\|}{h}\right)$
- **(iii) Gaussiano (RBF):** $k_{\text{rbf}}(x, y) = \exp\left(-\frac{\|x - y\|^2}{h}\right)$

### 2.3 Seleção de Largura de Banda ($h$) e Penalidade ($P(\tau)$) (Seção 4.2)

#### Heurísticas de Largura de Banda $h$ (Eq. 9)
Uma largura de banda $h$ mal calibrada colapsa as entradas da matriz de Gram $G_{i,j} = K(X_i, X_j)$ para $0$ ou $1$. Compararam-se três estratégias:
- **Mediana (Gretton et al., 2012):** $h = \text{median}(\|X_i - X_j\|^n)$ (Eq. 9a)
- **Desvio-padrão global (Arlot et al., 2019):** $h = \text{SD}(X)$ (Eq. 9b)
- **`batch-SD` (proposta por Letzgus):** dividir o sinal em $k = 20$ segmentos de igual comprimento ($\sim$3 a 5 semanas operacionais por segmento em 2 anos), calcular o desvio-padrão empírico em cada bloco $S_{\text{bw}}$ e adotar o máximo (Eq. 9c):
  $$h = \max(\text{SD}(S_{\text{bw}})) \quad \text{(Eq. 9c)}$$

#### Esquemas de Penalidade $P(\tau)$ (Eqs. 10–11)
1. **Heurística de Inclinação (*Slope Heuristic*, Eq. 10):** proposta por Birgé & Massart (2007) e adaptada a CPs por Lebarbier (2002), Baudry et al. (2012) e Arlot et al. (2019), com $N_{\max} = 6$ e $n \in [0{,}6 \cdot N_{\max}, N_{\max}]$:
   $$\text{pen}_{\text{opt-slope}}(\tau_n) = \alpha_{\text{slope}} \cdot \frac{1}{T} \cdot \left(-s_1 \cdot \log\left(\frac{T-1}{n-1}\right) - s_2 n\right) \quad \text{(Eq. 10)}$$
   Os melhores resultados exigiram $\alpha_{\text{slope}} = 12{,}5$ (validação) e $11{,}5$ / $4$ (seleção 2 anos / 1 ano), muito acima do $\alpha_{\text{slope}} = 2$ sugerido na literatura, ficando ainda ~15–20% atrás da heurística baseada em custo em F1.
2. **Penalidade Quadrática Baseada em Custo (proposta por Letzgus, Eq. 11):** observando empiricamente em sinais saudáveis (Fig. 6) que a redução absoluta de custo obtida ao forçar 1 CP cresce aproximadamente de forma **quadrática** com o custo inicial médio sem segmentação $C(\tau = 0)$, o autor define:
   $$\text{pen}_{\text{opt-cost}}(\tau) = \alpha_{\text{cost}} \cdot C(\tau = 0)^2 \quad \text{(Eq. 11)}$$
   - Normalizar pela variável $C(\tau=0)^2$ torna a distribuição de reduções de custo uniforme entre sensores heterogêneos, permitindo um único fator $\alpha_{\text{cost}}$ por horizonte temporal.
   - Faixa recomendada para **Laplace + `batch-SD`**: $\alpha_{\text{cost}} \in [75, 150]$; valores $\alpha_{\text{cost}} > 200$ configuram um regime conservador com raríssimos falsos positivos. Além disso, a redução de custo gerada por um CP funciona como medida natural de confiança.

---

## 3. Resultados Quantitativos por Subsistema (Validação e Seleção Automática de Sequências)

O algoritmo foi avaliado sob **dois objetivos distintos** (Seção 3.3):
1. **Validação Automática de Dados de Treino (*Validation*):** classificação binária por série (há $\ge 1$ CP ou não há CPs), sem exigência de localização temporal exata. Serve para triagem automática antes de inspeção visual.
2. **Seleção Automática de Sequências de Treino (*Selection*):** avaliação individual por CP com margem de tolerância de **$\pm 60$ dias** ao redor da anotação real (Fig. 4). Detecções fora da janela de $\pm 60$ dias sofrem "dupla punição" (contam simultaneamente como FP pela indicação fora da margem e como FN pelo CP real não coberto). A margem de $\pm 60$ dias também corresponde à faixa de dados descartada automaticamente ao redor de um CP detectado.

### 3.1 Validação Automática de Séries (Nível de Sinal)

**Horizonte de 2 anos — Melhor configuração: Laplace / `batch-SD` / $\alpha_{\text{cost}} = 145$ (Tabela 1):**

| Subsistema | TN | TP | FN | FP | Accuracy | Precision | Recall | F1 Score |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Gearbox** | 40 | 57 | 6 | 8 | 0,874 | 0,877 | 0,905 | 0,891 |
| **Generator** | 162 | 21 | 11 | 1 | 0,938 | 0,955 | 0,656 | 0,778 |
| **Pitch system** | 98 | 38 | 13 | 1 | 0,907 | 0,974 | 0,745 | 0,844 |
| **Electrical system** | 24 | 4 | 2 | 0 | 0,933 | 1,000 | 0,667 | 0,800 |
| **Ambient conditions** | 30 | 16 | 0 | 0 | 1,000 | 1,000 | 1,000 | 1,000 |
| **Others** | 50 | 11 | 3 | 2 | 0,924 | 0,846 | 0,786 | 0,815 |
| **Total (2 anos)** | **404** | **147** | **35** | **12** | **0,910** | **0,925** | **0,808** | **0,862** |

**Horizonte de 1 ano — Melhor configuração: Laplace / `SD-max` (`batch-SD`) / $\alpha_{\text{cost}} = 80$ (Tabela C1):**

| Subsistema | TN | TP | FN | FP | Accuracy | Precision | Recall | F1 Score |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Gearbox** | 128 | 66 | 8 | 20 | 0,874 | 0,767 | 0,892 | 0,825 |
| **Generator** | 349 | 15 | 19 | 7 | 0,933 | 0,682 | 0,441 | 0,536 |
| **Pitch system** | 220 | 54 | 15 | 11 | 0,913 | 0,831 | 0,783 | 0,806 |
| **Electrical system** | 45 | 5 | 2 | 8 | 0,833 | 0,385 | 0,714 | 0,500 |
| **Ambient conditions** | 78 | 15 | 1 | 0 | 0,989 | 1,000 | 0,938 | 0,986 |
| **Others** | 110 | 8 | 8 | 6 | 0,894 | 0,571 | 0,500 | 0,533 |
| **Total (1 ano)** | **930** | **163** | **53** | **52** | **0,910** | **0,758** | **0,755** | **0,756** |

> **Nota sobre o decaimento de F1 entre 2 anos (0,862) e 1 ano (0,756):** decorre do desenho experimental — ao dividir uma série de 2 anos com múltiplos CPs ao meio, uma das metades passa a exigir a detecção de um CP secundário menos severo para contar como TP, além de alterar a razão de classes afetadas/saudáveis (Apêndice A1).

### 3.2 Seleção Automática de Sequências (Nível de CP individual, margem $\pm 60$ dias)

**Horizonte de 2 anos — Melhor configuração: Laplace / `SD-max` (`batch-SD`) / $\alpha_{\text{cost}} = 150$ (Tabela 2):**

| Subsistema | TN | TP | FN | FP | Accuracy | Precision | Recall | F1 Score |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Gearbox** | 40 | 60 | 35 | 18 | 0,65 | 0,769 | 0,632 | 0,694 |
| **Generator** | 162 | 22 | 24 | 7 | 0,86 | 0,759 | 0,478 | 0,587 |
| **Pitch system** | 98 | 82 | 39 | 8 | 0,79 | 0,911 | 0,678 | 0,777 |
| **Electrical system** | 24 | 3 | 6 | 1 | 0,79 | 0,750 | 0,333 | 0,462 |
| **Ambient conditions** | 30 | 16 | 0 | 0 | 1,00 | 1,000 | 1,000 | 1,000 |
| **Others** | 50 | 12 | 6 | 3 | 0,87 | 0,800 | 0,667 | 0,727 |
| **Total (2 anos)** | **404** | **195** | **110** | **37** | **0,80** | **0,841** | **0,639** | **0,726** |

**Horizonte de 1 ano — Melhor configuração: Laplace / `SD-max` (`batch-SD`) / $\alpha_{\text{cost}} = 80$ (Tabela C2):**

| Subsistema | TN | TP | FN | FP | Accuracy | Precision | Recall | F1 Score |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Gearbox** | 128 | 77 | 18 | 29 | 0,81 | 0,726 | 0,811 | 0,766 |
| **Generator** | 349 | 21 | 27 | 13 | 0,90 | 0,618 | 0,438 | 0,512 |
| **Pitch system** | 220 | 87 | 33 | 24 | 0,84 | 0,784 | 0,725 | 0,753 |
| **Electrical system** | 45 | 5 | 4 | 8 | 0,81 | 0,385 | 0,556 | 0,455 |
| **Ambient conditions** | 78 | 15 | 1 | 0 | 0,99 | 1,000 | 0,938 | 0,968 |
| **Others** | 110 | 9 | 10 | 6 | 0,88 | 0,600 | 0,474 | 0,529 |
| **Total (1 ano)** | **930** | **214** | **93** | **80** | **0,87** | **0,728** | **0,697** | **0,712** |

### 3.3 Regime Conservador vs. Impacto da Remoção do Pré-processamento

**Regime Conservador (priorizando Precisão / mínima perda de dados de treino — Tabela 3, Laplace + `batch-SD`):**

| Objetivo | Penalidade | Horizonte | TN | TP | FN | FP | Accuracy | Precision | Recall | F1 Score |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| Validation | $\alpha_{\text{cost}}=200$ | 2 anos | 412 | 113 | 69 | 4 | 0,88 | **0,966** | 0,621 | 0,756 |
| Validation | $\alpha_{\text{cost}}=130$ | 1 ano | 972 | 107 | 109 | 10 | 0,90 | 0,914 | 0,495 | 0,643 |
| Selection | $\alpha_{\text{cost}}=200$ | 2 anos | 412 | 142 | 162 | 13 | 0,76 | **0,916** | 0,467 | 0,619 |
| Selection | $\alpha_{\text{cost}}=130$ | 1 ano | 972 | 125 | 182 | 17 | 0,85 | 0,880 | 0,407 | 0,557 |

**Ablação sem Pré-processamento (apenas média diária sobre dados brutos em 2 anos — Apêndice D, Tabela D1):**

| Objetivo | Penalidade | Horizonte | TN | TP | FN | FP | Accuracy | Precision | Recall | F1 Score |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| Validation | $\alpha_{\text{cost}}=7$ | 2 anos | 264 | 155 | 38 | 172 | 0,67 | 0,47 | 0,80 | **0,60** |
| Selection | $\alpha_{\text{cost}}=30$ | 2 anos | 376 | 101 | 212 | 357 | 0,46 | 0,22 | 0,32 | **0,26** |

O impacto do pré-processamento físico é dramático: sem filtragem `<10%` e remoção de tendência operacional/ambiental via regressão linear, o F1 cai de **0,86 para 0,60** na validação e colapsa de **0,73 para 0,26** (0,27 no texto da Seção 5.3; 0,26 na Tabela D1) na seleção automática de sequências, devido à explosão de falsos positivos causados por sazonalidade e regimes de vento/carga.

---

## 4. Limitações, Armadilhas e Lições Diretas para o Projeto Eólico

### Camada `replay` (Ingestão Histórica, Pré-processamento e Higiene de Treino)
1. **Pré-processamento físico é inegociável antes de treinar ou validar NBMs:** rodar segmentação ou detecção diretamente sobre médias diárias brutas destrói a precisão (F1 de 0,73 cai para 0,26). O pipeline de `replay` deve aplicar em ordem: (i) corte operacional `< 10%` da potência nominal; (ii) regressão linear contra potência ativa, RPM do rotor e temperatura ambiente; (iii) agregação diária com exigência mínima de $\ge 3\text{ h}$ válidas.
2. **Contaminação cruzada via regressores:** um CP no sensor de temperatura ambiente ($X_{T_{\text{amb}}}$) propaga CPs artificiais para todos os sinais térmicos regredidos por ele. No `replay` de parque, deve-se validar os regressores contra turbinas vizinhas antes de normalizar os sinais internos, ou disparar um *flag* quando múltiplos subsistemas acusarem CP na mesma data.
3. **Dependência do fator $\alpha_{\text{cost}}$ com o comprimento da janela:** o ótimo de $\alpha_{\text{cost}}$ não é invariante à duração da série ($\alpha_{\text{cost}} \approx 145\text{–}150$ para 2 anos vs. $\alpha_{\text{cost}} = 80$ para 1 ano). Ao configurar janelas móveis ou históricos de tamanhos distintos no `replay`, o fator precisa ser calibrado para o horizonte usado.
4. **Efeito de mascaramento (*shadowing*) em múltiplos CPs:** quando um mesmo sinal contém um CP grande e um CP menor (responsável por ~50% dos FNs de *gearbox* na seleção, Fig. 11a), o primeiro CP inflaciona $C(\tau=0)^2$ e eleva a penalidade a ponto de esconder o segundo. Solução recomendada pelo autor: **aplicação iterativa** do Kernel CPD sobre as subsequências selecionadas.

### Camada `detection` (Monitoramento Online, NBMs e Calibração de Resíduos)
1. **Offline vs. Online ($\mathcal{O}(T^2)$):** o Kernel CPD com programação dinâmica é um método *offline* de complexidade quadrática na matriz de Gram. Não substitui um detector sequencial de 10 minutos em tempo real, mas deve atuar como **portão de qualidade (*quality gate*) pré-treino** e/ou auditor periódico sobre os **resíduos de treino do NBM** (Seção 5.3: aplicar CPD diretamente no erro de treino detecta qualquer mudança estrutural à qual o NBM não se adaptou).
2. **Deriva por desgaste normal vs. falha:** boa parte dos FPs em mancais de *gearbox* decorre de aquecimento gradual lento ao longo dos anos por desgaste mecânico natural (Fig. 9a). Em vez de tratar como erro puro, a camada `detection` deve interpretar essa deriva como gatilho de **retreino periódico programado** ou aplicar remoção de tendência linear (*trend-removal*) quando o objetivo for isolar apenas quebras abruptas.
3. **Falhas temporárias curtas escapam da penalidade quadrática:** picos ou deslocamentos breves (ex.: temperaturas elevadas temporárias em mancal de gerador, Fig. 9b, ou falhas curtas de comunicação em enrolamento de *pitch*, Fig. 11c) exigem **dois CPs** para serem isolados, muitas vezes não compensando a penalidade $2 \cdot P(\tau)$. Devem ser filtrados em conjunto com filtros estatísticos multivariados de *outliers* (e.g., Mahalanobis / Bangalore et al., 2017).
4. **Escolha do kernel e largura de banda:** para séries térmicas e de pressão de SCADA pré-processadas, **Kernel Laplaciano** com **`batch-SD` ($k=20$)** supera sistematicamente RBF e Linear sob penalidade quadrática, além de evitar a instabilidade da *slope heuristic* em séries curtas/heterogêneas.

### Camada `agent_rag` (Diagnóstico Contextual, Triagem e Explicabilidade)
1. **CP detectado não equivale automaticamente a defeito:** como 1/3 dos sinais tem CPs e parte relevante decorre de **manutenções preventivas ou ajustes de *setpoint*** (ex.: troca de fluido refrigerante alterando o patamar térmico da *gearbox*, Fig. 3a), o agente RAG precisa cruzar a data do CP detectado (com janela de busca de $\pm 60$ dias, coerente com a margem de localização do estudo) contra ordens de serviço, *logs* de alarme SCADA e histórico de manutenção antes de classificar como falha.
2. **Priorização orientada por gravidade (redução de custo) e física de falha:** a magnitude da redução da função custo $\Delta C(\tau)$ serve como *score* de confiança/severidade. O `agent_rag` pode usar esse *score* junto à direção física do deslocamento (subida de temperatura vs. queda de pressão de óleo) e à comparação com turbinas vizinhas do mesmo parque (*fleet trending*) para explicar ao operador se o evento indica degradação física, deriva de sensor ou intervenção operacional legítima.

---

## 5. Mapa Estrutural do PDF Original

| Seção / Elemento | Conteúdo Principal | Páginas (PDF) | Páginas (Revista) |
| :--- | :--- | :---: | :---: |
| **Title & Abstract** | Contexto de NBMs em SCADA, sumário dos 600 sinais / 33 turbinas, resultados principais | 1 | 1375 |
| **1. Introduction** | O&M e CBM em eólicas, NBMs de temperatura, problemas de qualidade de dados e CPs | 1–2 | 1375–1376 |
| **2. Change points in wind turbine SCADA data** | Dataset (33 turbinas, 600 sinais, 2 anos e 1 ano), anotação com vizinhas, taxonomia qualitativa e prevalência quantitativa (Fig. 1–3) | 2–5 | 1376–1379 |
| **3. Method for change-point detection** | Formulação *offline* por programação dinâmica (`ruptures`), Kernel CPD (Linear, Laplace, RBF; Eq. 1–5) e métricas de validação vs. seleção ($\pm 60$ d; Eq. 6–7, Fig. 4) | 5–7 | 1379–1381 |
| **4. Algorithm for change-point detection** | Pré-processamento físico (`<10%`, Eq. 8, média diária $\ge 3\text{ h}$, Fig. 5), `batch-SD` ($k=20$, Eq. 9), *slope heuristic* (Eq. 10) e penalidade quadrática (Eq. 11, Fig. 6) | 7–9 | 1381–1383 |
| **5. Results for change-point detection** | Resultados de validação (5.1, Fig. 7–9, Tab. 1), seleção (5.2, Fig. 10–11, Tab. 2) e discussão de ablação/conservadorismo/resíduos (5.3, Tab. 3) | 9–14 | 1383–1388 |
| **6. Summary and outlook** | Síntese, aplicação iterativa, combinação com filtros estatísticos e extensão a vibração/acústica | 14–15 | 1388–1389 |
| **Appendix A** | Estatísticas de CPs para subséries de 1 ano (Fig. A1) | 16 | 1390 |
| **Appendix B** | Lista completa dos 600 sinais analisados por componente (Tab. B1) | 17 | 1391 |
| **Appendix C** | Curvas de F1 por componente/penalidade (Fig. C1–C4) e tabelas detalhadas de 1 ano (Tab. C1–C2) | 18–20 | 1392–1394 |
| **Appendix D** | Resultados de ablação sem pré-processamento em 2 anos (Tab. D1) | 21 | 1395 |
| **Code/Data & References** | Repositório Zenodo (`10.5281/zenodo.3728023`), agradecimentos e referências bibliográficas | 22–23 | 1396–1397 |
