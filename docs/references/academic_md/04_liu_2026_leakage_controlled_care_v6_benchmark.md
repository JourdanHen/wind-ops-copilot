---
title: "Chronologically calibrated PCA for wind-turbine SCADA health monitoring: a leakage-controlled CARE v6 benchmark"
authors:
  - "Jui-Hung Liu"
  - "Jien-Chen Chen"
  - "Chun-Chieh Wang"
year: 2026
venue: "Wind Energy Science Discussions (Preprint wes-2026-145)"
doi: "10.5194/wes-2026-145"
source_pdf: "docs/references/academic_pdfs/papers/04_liu_2026_leakage_controlled_care_v6_benchmark.pdf"
wind_farms_covered:
  - "A"
  - "B"
  - "C"
dataset_version: "CARE to Compare v6 (zenodo.15846963, 5.242.948 linhas, 95 casos, 45 anomalias / 50 normais)"
methods_evaluated:
  - "Chronologically Calibrated Conformal PCA"
  - "Mondrian 3x3 Wind-Power PCA"
  - "Isolation Forest (Fixed vs Tuned vs Conformal)"
  - "Robust & Physics Residual Views"
relevant_project_layers:
  - "replay"
  - "detection"
---

# Síntese Técnica — Liu et al. (2026): Benchmark CARE v6 com Controle de Vazamento e Calibração Cronológica

## Ficha Técnica Resumida

| Campo | Detalhe |
| :--- | :--- |
| **Título** | Chronologically calibrated PCA for wind-turbine SCADA health monitoring: a leakage-controlled CARE v6 benchmark |
| **Autores / Afiliação** | Jui-Hung Liu (National Chin-Yi University of Technology, Taiwan); Jien-Chen Chen & Chun-Chieh Wang (ITRI, Taiwan) |
| **Publicação / Status** | Wind Energy Science Discussions — Preprint (`wes-2026-145`, discussão iniciada em 31 ago. 2026, CC BY 4.0) |
| **DOI** | `10.5194/wes-2026-145` |
| **Corpus / Checksum** | CARE to Compare v6 (`10.5281/zenodo.15846963`), SHA-256 local: `ca61379e98956d891041ad45c885109bd8a14199fde0688d0184a11c2d4194f1` |
| **Escopo do Dataset** | 5.242.948 registros SCADA de 10 minutos, 95 casos (45 anomalias / 50 normais), 36 turbinas, 3 parques (`A`, `B`, `C`) |
| **Protocolo & Inferência** | Split determinístico disjunto por turbina (`SHA-256`), seed `42`, bootstrap pareado por cluster `farm–turbine` (5.000 reamostragens) |
| **Ambiente / Execução** | Windows 11, Intel Core i9-13980HX, 31,6 GB RAM, CPU-only (`15,8 min`), NumPy/pandas/scikit-learn, 10 testes unitários aprovados |
| **Achado Central** | A calibração cronológica independente reduz drasticamente falsos alarmes frente ao Isolation Forest fixo (`0,506` vs `0,252`), mas não supera baselines tunados/calibrados de forma justa nem evita falha total no Parque A (`0/5` eventos) |

---

## 1. Problema, Governança Anti-Leakage e Dataset CARE v6

### Problema Operacional e Lacuna na Literatura
O monitoramento de integridade (*prognostics and health management*, PHM) via SCADA exige detectores capazes de sinalizar desvios relevantes à saúde da turbina **sem gerar enxurradas de falsos alarmes persistentes**, que consomem tempo dos analistas e levam à desativação prática dos sistemas em operação. Segundo os autores, estudos anteriores frequentemente falham na comparabilidade por três motivos:
1. Uso de dados privados ou estudos de caso selecionados manualmente.
2. Particionamento aleatório de amostras (*random sample splits*), que permite que registros altamente autocorrelacionados da mesma turbina apareçam simultaneamente em treino e validação (*temporal/identity leakage*).
3. Avaliação restrita a métricas pontuais (*pointwise accuracy/recall*), ocultando o custo operacional de falsos positivos em nível de evento.

### Governança Anti-Leakage e Split Disjunto por Identidade de Turbina
Para eliminar vazamento de informação e evitar *pseudo-replication* entre múltiplos casos de uma mesma turbina, o estudo congelou antes da execução completa um protocolo de partição baseado exclusivamente na identidade dos ativos:

- **Regra determinística via SHA-256**: dentro de cada parque, as turbinas foram ordenadas pelo hash `SHA-256(farm | asset identity)`, alocando o menor $\lceil 1/3 \rceil$ para o conjunto de teste travado (*locked-test*). A regra não usa rótulos de evento nem escores de modelos.
- **Conjunto de Desenvolvimento (*dev*)**: **23 turbinas** e **58 casos** (27 anômalos, 31 normais). Toda a seleção de método, pesos de *views*, $\alpha$ e modo de calibração ocorreu exclusivamente aqui.
- **Conjunto *Locked-Test***: **13 turbinas** e **37 casos** (18 anômalos, 19 normais). Inspecionado **apenas uma vez** após o congelamento da configuração selecionada.
- **Identidades retidas (*held-out*) no *locked-test***:
  - **Farm A**: `{13, 21}` (8 casos no teste)
  - **Farm B**: `{12, 7, 2}` (5 casos no teste)
  - **Farm C**: `{38, 34, 5, 53, 50, 56, 55, 35}` (24 casos no teste)

O protocolo distingue claramente **generalização de hiperparâmetros** de **personalização por caso**: um método pode ajustar o modelo de comportamento normal sobre o segmento histórico normal de treinamento do próprio caso de teste (simulando o comissionamento de uma turbina que já possui histórico normal), mas nenhum rótulo de evento, resultado do segmento de predição ou métrica agregada de teste pode influenciar escolhas de modelagem.

### Por que CARE v6 não é um Dataset de Regressão RUL
O corpus CARE to Compare v6 contém **5.242.948 linhas** (amostragem de 10 minutos), **95 casos** (45 anômalos, 50 normais) e **36 turbinas** distribuídas em 3 parques. Os autores ressaltam explicitamente que:
- O CARE foi projetado para **detecção precoce de falhas e anomalias** via janelas de evento e metadados de contexto de falha.
- Ele **não fornece trajetórias ground-truth contínuas de degradação até a falha** (*time-to-fault*) adequadas para regressão supervisionada de *Remaining Useful Life* (RUL).
- O protocolo congelado (Apêndice A) **proíbe explicitamente** a construção de rótulos sintéticos de RUL, alvos censurados de RUL ou intervalos de predição de tempo até falha a partir das anotações de início/fim de evento.

---

## 2. Pré-processamento Cronológico 80/20, Score PCA e Calibração Split-Conformal

### Pré-processamento Cronológico e Filtragem de Qualidade
Dentro de cada caso, o pipeline extrai apenas linhas marcadas como treinamento (`training`) cujo status operacional CARE pertence ao conjunto normal:

$$\text{status\_type\_id} \in \{0, 2\}$$

Sobre essa sequência normal ordenada no tempo:
1. **Fronteira cronológica 80/20**: os primeiros `80%` da sequência normal definem a fronteira entre ajuste (*fit*) e calibração (*calibration*).
2. **Bloco de *fit***: bloco contíguo mais recente imediatamente anterior à fronteira 80%, limitado a no máximo **12.000 linhas**.
3. **Bloco de calibração disjunto**: bloco contíguo subsequente (nos 20% restantes), estritamente posterior e sem sobreposição temporal ao bloco de *fit*, limitado a no máximo **6.000 linhas**.
4. **Isolamento do segmento de predição**: linhas de predição nunca são usadas para ajustar imputadores, padronizadores (*scalers*) ou *loadings* do PCA.
5. **Elegibilidade de canais**: restringe-se a canais de média de 10 minutos presentes no parque; exclui canais com **menos de 50% de cobertura finita** (`< 50%`) no bloco de *fit* ou com variância desprezível. Valores ausentes remanescentes recebem imputação pela mediana do *fit* e padronização por média/desvio-padrão do *fit*. Como os identificadores anonimizados são específicos por parque, não se assume alinhamento de sensores entre parques.

### Score de Não-Conformidade PCA (99% de Variância)
O PCA é ajustado sobre a matriz padronizada do bloco de *fit*, retendo o menor número de componentes principais necessário para preservar **pelo menos 99% da variância** do bloco de *fit*. Para uma observação padronizada $x \in \mathbb{R}^p$, o score de não-conformidade é o erro quadrático médio de reconstrução (Equação 1):

$$s_{\text{PCA}}(x) = p^{-1}\lVert x - P^\top P x \rVert_2^2 \qquad (1)$$

onde $p$ é o número de canais de entrada retidos e $P$ contém os vetores de *loading* retidos. O mesmo imputador, *scaler* e projeção $P$ são aplicados aos blocos independentes de calibração e predição.

### Limiar Split-Conformal e Alternativa Mondrian 3×3
Sejam $s_1, \dots, s_n$ os erros de reconstrução do bloco de calibração ordenados de forma crescente. Para uma probabilidade nominal de cauda $\alpha \in \{0.005, 0.010, 0.020, 0.030, 0.050\}$, o limiar global *split-conformal* é dado pelo quantil com correção de posto para amostra finita (Equação 2):

$$q_\alpha = s_{(k)}, \qquad k = \min\left\{n,\; \max\left[1,\; \lceil (n + 1)(1 - \alpha) \rceil\right]\right\} \qquad (2)$$

Um *timestamp* de predição dispara alerta se $s_{\text{PCA}}(x) > q_\alpha$.

> [!NOTE]
> Os autores esclarecem que o termo *conformal* refere-se estritamente à correção de posto (*ceiling rank*) sobre o bloco de calibração disjunto. Devido à autocorrelação e não-estacionariedade das séries SCADA, a hipótese de permutabilidade (*exchangeability*) não é estritamente válida; logo, **não há garantia teórica de cobertura por timestamp** — a validade é avaliada empiricamente nas métricas operacionais futuras.

- **Candidato Mondrian $3 \times 3$**: como alternativa dependente de regime, particionou-se a calibração em uma grade $3 \times 3$ usando tercis (específicos de parque e caso) de velocidade do vento e potência ativa; células com `< 100` observações de calibração revertiam ao limiar global (*fallback*). Esse modo foi avaliado na grade de *dev*, mas **não foi selecionado**.
- **Views alternativas pré-especificadas**:
  - *Robust view*: média dos 3 maiores desvios absolutos padronizados entre os canais.
  - *Physics view*: combinação empírica de (a) regressões *ridge* de 1 passo para até 10 canais térmicos (usando temperatura ambiente, potência ativa, velocidade do vento, rotação e temperatura defasada do próprio canal) e (b) modelo *Histogram Gradient Boosting* para curva de potência normal (vento, rotação, temperatura ambiente). Os escores de cada *view* eram convertidos em quantis empíricos antes da fusão ponderada (10 combinações de pesos avaliadas).

### Seleção em Desenvolvimento e Métrica CARE-Style (Equação 3)
A grade completa (`10` configurações de pesos $\times$ `5` valores de $\alpha$ $\times$ `2` modos de calibração) foi ranqueada apenas nos 58 casos de desenvolvimento. Os critérios adotados seguem o protocolo CARE:
- Elegibilidade restrita a *timestamps* em status operacional normal.
- **Acumulador de criticidade**: incrementa `+1` em alerta elegível e decrementa `-1` (piso `0`) em não-alerta elegível; um evento é classificado como anômalo se a criticidade máxima atingir **`72`** (equivalente a 12 horas consecutivas de alertas de 10 minutos).
- **Fórmula do CARE-style score (Equação 3)** com **peso dobrado para normal accuracy**:

$$\text{CARE} = \frac{F_{0.5} + \text{WS} + F_{0.5,\text{event}} + 2\,\text{Acc}}{5} \qquad (3)$$

onde $F_{0.5}$ é a média pontual nos casos anômalos (*coverage*), $\text{WS}$ é o *earliness* ponderado por posição na janela (*weighted score*), $F_{0.5,\text{event}}$ é a confiabilidade por evento após criticidade e $\text{Acc}$ é a acurácia média em casos normais. Regras especiais preservadas:
- $\text{CARE} = 0$ se **nenhum evento anômalo** for detectado;
- $\text{CARE} = \text{Acc}$ se $\text{Acc} < 0.5$.

A seleção exclusiva em *dev* escolheu **Conformal PCA apenas, $\alpha = 0.005$, calibração global** (CARE-style em *dev* = `0.544`, `13/27` anomalias detectadas, `11/31` falsos positivos, $F_{0.5,\text{event}} = 0.528$, $\text{Acc} = 0.775$).

---

## 3. Resultados Quantitativos Locked-Test, Heterogeneidade entre Parques e Achados Negativos

### Comparativo Completo no Conjunto Locked-Test (Tabela 2)
Nos 37 casos retidos (13 turbinas, 18 anomalias / 19 normais), o método selecionado e os comparadores (incluindo *fairness baselines* tunados/calibrados apenas em *dev* e ablações secundárias) obtiveram os resultados abaixo:

| Método | CARE-style | IC 95% Cluster-Bootstrap | Eventos Detectados | Eventos Falso-Positivos | Acurácia Normal (`Acc`) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Conformal PCA ($\alpha = 0.005$, selecionado)** | **0.506** | `0.378–0.632` | **5/18** | **4** | **0.865** |
| Isolation forest + PCA (fixo, contam. `0.09`) | 0.252 | `0.098–0.425` | 13/18 | 17 | 0.252 |
| Development-tuned isolation forest | **0.542** | `0.430–0.661` | 12/18 | 9 | 0.650 |
| Conformalized isolation forest | 0.502 | `0.395–0.603` | 7/18 | 6 | 0.831 |
| In-sample PCA threshold | 0.420 | `0.223–0.594` | 13/18 | 12 | 0.420 |
| Empirical-calibration PCA | **0.506** | `0.378–0.632` | **5/18** | **4** | **0.865** |
| Conformal PCA ($\alpha = 0.010$) | 0.511 | `0.387–0.633` | 6/18 | 5 | 0.838 |
| Robust deviation | **0.544** | `0.423–0.659` | 7/18 | 4 | 0.896 |
| Physics residual | **0.000** | `0.000–0.000` | **0/18** | **0** | 0.992 |
| Equal fusion | 0.447 | `0.000–0.519` | 1/18 | 2 | 0.963 |
| Regime conformal PCA (Mondrian $3\times 3$) | 0.517 | `0.400–0.622` | 8/18 | 8 | 0.814 |

**Leituras estatísticas e pareadas:**
- **Vs. Isolation Forest Fixo (comparador primário pré-especificado)**: diferença pareada de **`+0.249`** (IC 95% `0.026–0.466`, positivo em `98,68%` das 5.000 reamostragens por cluster `farm–turbine`). O resultado se manteve sob bootstrap estratificado por parque (`+0.247`, IC 95% `0.070–0.412`) e nas 13 análises *leave-one-turbine-out* (`0.171–0.314`). Contudo, o ganho foi **operacional (supressão de falsos alarmes)** — FPs caíram de `17` para `4` e `Acc` normal saltou de `0.252` para `0.865` — enquanto a sensibilidade caiu de `13/18` para `5/18` (com $F_{0.5,\text{event}}$ semelhante: `0.463` vs `0.471`).
- **Vs. Baselines ajustados de forma justa**: os intervalos pareados contra *Development-tuned IF* (`-0.188` a `0.080`) e *Conformalized IF* (`-0.092` a `0.083`) **contêm o zero**. Logo, a evidência **não comprova superioridade intrínseca do PCA sobre o Isolation Forest** quando ambos recebem calibração ou sintonia equivalente.
- **Equivalência Conformal vs. Empírica**: *Empirical-calibration PCA* produziu **exatamente os mesmos alertas e o mesmo score (`0.506`, diferença `0.000`)** que a regra *split-conformal* $\lceil (n+1)(1-\alpha)\rceil$. Já o *In-sample PCA* caiu para `0.420` (`12` FPs). Isso prova que o ganho real provém da **separação cronológica entre ajuste e calibração**, não da correção de posto finita.

### Heterogeneidade entre Parques (Tabela 3) e Lead Time Condicional
A desagregação por parque revela que um score agregado satisfatório (`0.506`) pode mascarar falha total em um domínio específico:

| Parque | Casos (Teste) | Anomalias Detectadas | Eventos Falso-Positivos | Acurácia Normal | CARE-style | Lead Time Mediano (dias)* |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **A** | 8 | **0/5** | 0 | 0.999 | **0.000** | `–` |
| **B** | 5 | 1/2 | 0 | 0.987 | 0.608 | 58.46 |
| **C** | 24 | 4/11 | 4 | 0.806 | 0.517 | 14.99 |

*\*Nota: Lead time refere-se ao primeiro alerta elegível dentro da janela anotada (mediana global nos 5 casos detectados = `18,17 d`), condicionado à existência de alerta; não implica atingimento de criticidade 72 nem constitui estimativa de RUL.*

- No **Farm A**, o limiar global $\alpha = 0.005$ manteve acurácia normal de `0.999` com `0` falsos positivos, mas **suprimiu 100% dos 5 eventos anômalos**, zerando o CARE-style score pela regra de 0 detecções.
- No **Farm C**, o detector capturou `4/11` anomalias ao custo de `4` FPs e `Acc = 0.806`.

### Achados Negativos e Ablações
1. **Colapso da *Physics Residual View***: embora tenha obtido `0.482` (`2` eventos detectados) em *dev*, atingiu **`0/18` detecções no *locked-test*** (CARE-style `0.000`, diferença pareada frente ao PCA selecionado de `0.501`, IC 95% `0.378–0.632`). A inclusão na *Equal fusion* derrubou o score para `0.447` (`1/18` detecção). Possíveis causas: regressões térmicas de 1 passo com temperatura defasada são conservadoras demais e absorvem degradações lentas na variabilidade normal, além de dependerem de semântica de sensores específica por parque, enquanto a curva de potência é pouco sensível a falhas internas de componentes.
2. **Sensibilidade a $\alpha$ e *views* alternativas**: no *locked-test*, $\alpha = 0.010$ (`0.511`), *Regime Mondrian PCA* (`0.517`, `8/18` detecções, `8` FPs) e *Robust deviation* (`0.544`, `7/18` detecções, `4` FPs) tiveram médias numéricas acima de `0.506`, mas com ICs pareados cruzando zero (`-0.029 a 0.008`, `-0.074 a 0.038` e `-0.137 a 0.041`, respectivamente), não permitindo alegar superioridade estatística.

---

## 4. Limitações, Armadilhas e Lições Diretas para o Projeto Eólico

### Camada `replay`
- **Isolamento obrigatório por identidade de turbina**: jamais avaliar modelos com split aleatório ou *cross-validation* que compartilhe a mesma turbina entre *dev* e *test*. Adotar partição determinística por ativo (ex.: `SHA-256(farm | asset_id)`) antes de qualquer experimento.
- **Ordem cronológica estrita dentro do caso**: manter separação temporal contígua entre *fit* ($\le 12.000$ linhas nos primeiros 80%), calibração ($\le 6.000$ linhas nos 20% subsequentes) e predição futura, filtrando estritamente `status_type_id in {0, 2}` e descartando canais com cobertura finita `< 50%`.
- **Inferência estatística agrupada**: múltiplas ocorrências na mesma turbina geram dependência intra-turbina; intervalos de confiança precisam usar *cluster-bootstrap* no nível `farm–turbine`, ainda assim reconhecendo que 13 turbinas geram ICs largos.
- **Proibição de alvos RUL sintéticos**: o benchmark CARE não sustenta regressão de *time-to-fault* nem conversão de janela anotada em RUL; *replay* deve avaliar detecção precoce e carga de alarmes, nunca regressão de vida útil remanescente.

### Camada `detection`
- **Calibração disjunta > sofisticação do algoritmo**: o maior ganho contra falsos alarmes vem de calibrar limiares em um bloco normal cronologicamente independente do bloco de *fit* (`0.506` / `4` FP vs `0.420` / `12` FP *in-sample*), e não de trocar Isolation Forest por PCA ou aplicar correções conformais $(n+1)(1-\alpha)$ (que foram numericamente idênticas ao quantil empírico para $n \le 6.000$).
- **Cuidado com o $\alpha$ global e a métrica CARE**: porque a fórmula CARE aplica peso `2x` em normal accuracy, otimizar $\alpha$ globalmente em *dev* tende a selecionar limiares ultra-conservadores (`0.005`) que podem cegar completamente um parque específico (Farm A: `0/5`). Em produção, é necessário investigar calibração hierárquica (*partial pooling* por parque/componente) ou calibração condicionada por parque, reportando sempre **FP, FN e métricas por parque** separadamente.
- **Desconfiar de resíduos físicos 1-passo ingênuos**: modelos autorregressivos térmicos de 1 passo e desvios globais de curva de potência zeraram no teste (`0/18`) e não devem ser promovidos sem validação externa dedicada. Em contrapartida, o baseline simples *Robust deviation* (média dos 3 maiores z-scores absolutos: `0.544`, `7/18`, `4` FP) mostrou excelente custo-benefício como candidato de comparação.
- **Escopo de comissionamento**: o fluxo avalia personalização em turbinas com histórico normal prévio, não transferência *zero-shot* para ativos recém-instalados sem dados históricos, nem integra latência online ou roteamento IEC 61400-25.

### Camada `agent_rag`
- **Barreira semântica contra alucinação de RUL**: quando o agente consultar métricas de detecção ou históricos do CARE, nunca deve traduzir `lead time` do primeiro alerta (`18,17 d` ou `58,46 d`) em estimativa de tempo restante até falha (RUL) ou recomendação de prazo de manutenção baseado em vida útil.
- **Explicabilidade com contexto de parque e criticidade**: relatórios gerados pelo agente devem explicitar a diferença entre um alerta pontual (score $> q_\alpha$) e a confirmação de evento pela criticidade CARE (`72` passos = 12 h equivalentes), além de sinalizar explicitamente o risco de sub-detecção em parques com comportamento anômalo ao Farm A.
- **Rigor científico nas justificativas**: o agente não deve afirmar garantias formais de taxa de falso alarme por *timestamp* via conformal prediction em séries SCADA autocorrelacionadas, nem recomendar arquiteturas *physics-informed* 1-passo como superiores sem evidência empírica anti-leakage.

---

## 5. Mapa Estrutural do PDF Original

| Páginas | Seção / Elemento | Conteúdo Principal |
| :---: | :--- | :--- |
| **1** | Título, Autores, Abstract & `1 Introduction` | Resumo dos achados em 5,24M registros CARE v6; contextualização do trade-off detecção vs. falsos alarmes em SCADA PHM. |
| **2** | `1 Introduction` (cont.) | Crítica a splits aleatórios; distinção entre CARE e datasets RUL; lista das 4 contribuições (governança, baselines, cluster-bootstrap, achados negativos). |
| **3** | `2 Background and related work` | `2.1` Modelos de comportamento normal (PCA, NNs, IF); `2.2` Calibração split-conformal, comparação conceitual com Laguna et al. (2026) e protocolo CARE (criticidade 72); `2.3` Lacuna de evidência. |
| **4** | `3 Data and evidence governance` | `3.1` Arquivo CARE v6 (Zenodo DOI, SHA-256, 95 casos, proibição de RUL); `3.2` Split disjunto por turbina via SHA-256 (23 dev / 13 test e IDs exatos dos Parques A, B, C). |
| **5** | `Figure 1` & `4 Methods` | Diagrama do workflow anti-leakage (`Figure 1`); `4.1` Pré-processamento cronológico 80/20 (12k fit / 6k cal, `status_type_id in {0, 2}`, `< 50%` cobertura); `4.2` Início do score PCA. |
| **6** | `4.2`–`4.5` | `Eq. 1` (erro de reconstrução PCA $\ge 99\%$ var.); `4.3` e `Eq. 2` (quantil split-conformal e Mondrian $3\times 3$); `4.4` *Views* alternativas (*robust* e *physics*); `4.5` Seleção em *dev*. |
| **7** | `Table 1`, `4.5`–`4.6` | `Table 1` (parâmetros congelados); baselines adicionais de equidade (*fairness*); `4.6` e `Eq. 3` (fórmula CARE com $2\times\text{Acc}$ e cluster-bootstrap de 5.000 réplicas). |
| **8** | `5 Results` (`5.1`, `5.2`) & `Figure 2` | `5.1` Integridade da execução (15,8 min, 10 testes unitários, dev score `0.544`); `5.2` Resultado *locked-test* (`0.506` vs `0.252`); `Figure 2` (comparativo com ICs). |
| **9** | `Figure 3`, `Table 2` & `5.2` (cont.) | `Figure 3` (trade-off detecção vs. falsos alarmes); `Table 2` (11 métodos avaliados no *locked-test*); equivalência entre conformal e calibração empírica. |
| **10** | `5.2`–`5.4`, `Figure 4`, `Table 3` | Bootstrap estratificado e *leave-one-turbine-out*; `5.3` Heterogeneidade entre parques (`Figure 4` e `Table 3`: Farm A `0/5`, B `1/2`, C `4/11`); `5.4` Sensibilidade a $\alpha$. |
| **11** | `5.4`–`5.5`, `6 Discussion` (`6.1`, `6.2`) | Achado negativo da *physics view* (`0.000`); `5.5` *Lead time* condicional (`18,17 d`); `6.1` Significado operacional do ganho; `6.2` Alegações não suportadas. |
| **12** | `6.2`–`6.4`, `7 Conclusions` | Interpretação da falha física; `6.3` Implicações de deploy (pooling hierárquico); `6.4` Limitações (13 turbinas, incerteza de onset, histórico prévio); `7` Início das conclusões. |
| **13** | `7 Conclusions`, `Appendix A`, Disponibilidade | Fechamento como protocolo reutilizável; `Appendix A` (artefatos SHA-256, 10 testes, manifesto, Fig. S1/S2); `Code/Data availability`; `Author contributions`. |
| **14–15** | Metadados Finais & `References` | Conflitos de interesse, agradecimentos (uso de LLM apenas para revisão linguística/formatação) e lista completa de referências (Angelopoulos & Bates, Gück et al., Hotelling, Laguna et al., Liu et al., Vovk et al., etc.). |
