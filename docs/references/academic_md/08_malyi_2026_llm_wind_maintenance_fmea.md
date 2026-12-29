---
title: "Wind Turbine Maintenance Log Labelling Framework: LLM-Driven Data Correction and Enrichment via Semantic Extraction of Reliability Intelligence"
authors:
  - "Max Malyi"
  - "Jonathan Shek"
  - "Alasdair McDonald"
  - "André Biscaya"
year: 2026
venue: "arXiv:2605.31281"
doi: "10.48550/arXiv.2605.31281"
source_pdf: "docs/references/academic_pdfs/papers/08_malyi_2026_llm_wind_maintenance_fmea.pdf"
subsystems_covered:
  - "Pitch/Hydraulic"
  - "Gearbox"
  - "Generator"
  - "Electrical/Transformer"
  - "Yaw"
methods_evaluated:
  - "Topology-Aware Multi-Stage LLM Workflow (OpenAI gpt-5.4-thinking with Medium/High Reasoning Effort)"
  - "RDS-PP Functional Hierarchy Harmonisation & System-Code Audit"
  - "Batch Semantic Clustering for Candidate Action & Failure-Mode Evidence Profiles"
  - "JSON Schema-Constrained Structured Outputs with Deterministic Acceptance & Exclusion Rules"
  - "Unexpected-Action Outlier Clustering & Two-Pass Action Relabelling"
  - "Equal-Probability Balanced Sampling Validation via Deville-Tillé Cube Method (n = 800)"
relevant_project_layers:
  - "agent_rag"
  - "ui"
---

# Síntese Técnica — Malyi et al. (2026): *Wind Turbine Maintenance Log Labelling Framework: LLM-Driven Data Correction and Enrichment via Semantic Extraction of Reliability Intelligence*

## Ficha Técnica Resumida

| Atributo | Detalhamento |
| :--- | :--- |
| **Título Original** | *Wind Turbine Maintenance Log Labelling Framework: LLM-Driven Data Correction and Enrichment via Semantic Extraction of Reliability Intelligence* |
| **Autores & Afiliações** | Max Malyi, Jonathan Shek, Alasdair McDonald (*Institute for Energy Systems, University of Edinburgh, UK*); André Biscaya (*Nadara, Lisboa, Portugal*) |
| **Publicação / Identificadores** | Preprint `arXiv:2605.31281v3 [cs.CL]` (5 de novembro de 2026) · DOI: `10.48550/arXiv.2605.31281` · Repositório aberto (MIT): Zenodo `10.5281/zenodo.20707310` |
| **Escala Empírica da Frota** | **16.316 ordens de serviço únicas** (15.009 em aerogeradores WTG e 1.307 em *Balance-of-Plant* / BoP), oriundas do CMMS **IBM Maximo**, cobrindo **280 turbinas onshore** em **31 parques eólicos** (635,2 MW instalados; 12 modelos de 0,66 a 3,2 MW; idade concentrada entre 17 e 22 anos em 2026) ao longo de **9,16 anos** (04/01/2017 a 04/03/2026) |
| **Modelo & Orquestração** | `gpt-5.4-thinking` via API Python model-agnóstica (`Medium` reasoning effort para tarefas por registro; `High` reasoning effort para extração em lote de taxonomias; filas assíncronas limitadas a 10 requisições simultâneas por registro e 5 por lote) |
| **Economia Computacional** | Custo total de API: **`$368.86`** (**`$0.0226` por registro**); tempo total somado: **6,83 horas** (taxa normalizada de **0,66 registros/s**); volume total: **82.965.247 tokens** (70.050.521 de entrada [84,4%] e 12.914.726 de saída [15,6%]) |
| **Validação Estatística** | Amostragem probabilística balanceada pelo **Método do Cubo** (*Deville & Tillé*, $n = 800$ registros, 3.200 decisões binárias auditadas contra texto-fonte): aprovação média igualitária de **86,3% ± 1,2 pp** (**94,8%** código de sistema, **87,3%** tipo de manutenção, **85,6%** ação de manutenção e **77,5%** desfecho de modo de falha) |

---

## 1. Problema, Escopo e Contribuição Central

A engenharia de confiabilidade de frotas eólicas (*exposure-based reliability analysis*) e a Análise de Modos e Efeitos de Falha (**FMEA**) dependem intrinsecamente da capacidade de vincular **eventos de intervenção documentados no CMMS** (*Computerised Maintenance Management System*, como o IBM Maximo) a **episódios operacionais reconstruídos via telemetria SCADA** (*Supervisory Control and Data Acquisition*) e logs de alarmes/status. Contudo, antes que o cruzamento temporal e topológico entre SCADA e CMMS possa estabelecer taxas de falha, tempo de parada (*downtime*) e causas físicas reais, o registro de manutenção precisa identificar de forma confiável o subsistema afetado e preservar evidências estruturadas sobre a intervenção realizada, a condição observada e o possível modo de falha.

No arquivo histórico de 16.316 ordens de serviço analisado pelos autores, a qualidade dos dados legados do CMMS inviabilizava a comparabilidade entre parques e a reconstrução automatizada de eventos devido a **cinco patologias estruturais recorrentes**:

1. **Códigos hierárquicos de sistema ausentes ou inconsistentes:** Registros sem código funcional (1.251 ordens de turbinas sem sistema especificado) ou com códigos contraditos diretamente pela narrativa técnica (ex.: substituição de pastilhas do freio principal do *drivetrain* rotulada genericamente como `Hydraulic Systems`).
2. **Resolução insuficiente na codificação legada RDS-PP (*Reference Designation System for Power Plants*):** No portfólio estudado, a codificação legada agrupava intervenções do **sistema de pitch** sob cabeçalhos de pás do rotor (`Rotor Blades`), cubo (`Rotor Hub`) ou hidráulica central (`Hydraulic Systems`), ocultando o pitch como grupo analítico distinto — apesar de o pitch ser um dos maiores ofensores de confiabilidade eólica e possuir modos de falha radicalmente distintos conforme sua arquitetura (eletromecânica vs. hidráulica). Escolhas organizacionais de taxonomia podem distorcer razões de taxa de falha de subsistemas em fatores de **0,71x a 3,5x** (conforme documentado por Walgern et al.).
3. **Narrativas livres desestruturadas e fragmentadas cronologicamente:** Observações diagnósticas, códigos de alarme (ex.: `FM700`, `FM300`, `FM1201`), trocas de placas (`TDB`, `AEAB`, `CCB`) e atualizações administrativas ficam dispersas em múltiplas entradas sequenciais da tabela `WORKLOG`, com abreviações locais, artefatos de formatação de banco de dados e ruído textual não refletidos nos campos categóricos da tabela `WORKORDER`.
4. **Rótulos inconsistentes de tipo de manutenção (*Maintenance Type*):** Embora a query original no CMMS tivesse filtrado apenas ordens rotuladas como `Corrective` ou `Predictive`, a inspeção das narrativas revelou grande volume de manutenções preventivas de calendário, inspeções sem reparo imediato, *resets* remotos/locais de software e campanhas de *retrofit* (como upgrades aerodinâmicos de pás).
5. **Rótulos de ação genéricos ou vazios (*Action Taken*):** Predominância de verbos vagos como `Repair` (10.474 registros legados) ou campos em branco (`Not specified`, 1.350 registros), incapazes de distinguir uma simples limpeza de bandeja coletora de óleo da substituição efetiva de um componente ou subcomponente.

### Contribuição Central
Malyi et al. propõem, implementam em escala de frota e auditam rigorosamente um **pipeline multi-fase orientado por topologia (*topology-aware*) e restrito por schemas (*schema-constrained*)** utilizando LLMs de raciocínio (`gpt-5.4-thinking`) combinado a **regras determinísticas de roteamento, exclusão e agregação**. Diferentemente de abordagens puras de geração livre ou classificadores supervisionados estáticos que exigem milhares de exemplos previamente anotados, o framework:
- **Separa estritamente** (i) a descoberta/proposição de taxonomias em lote, (ii) a rotulagem individual por registro com justificativa rastreável (*one-sentence evidence rationale*) e (iii) a contagem/agregação determinística em Python (proibindo estimativas quantitativas geradas pelo LLM em lote);
- **Injeta metadados explícitos da topologia física de cada turbina** (tipo de gerador/conversor, *drivetrain* com multiplicadora vs. *direct-drive*, pitch elétrico vs. hidráulico, yaw eletromecânico vs. cáliper hidráulico/freio passivo) para restringir o espaço semântico de componentes e modos de falha;
- **Distingue formalmente** observação documentada na fonte, interpretação proposta pelo modelo, aceitação automatizada pelo workflow (`High` confidence + sem flag de revisão humana), aprovação em auditoria baseada na fonte e corroboração física posterior via SCADA.

---

## 2. Arquitetura Multi-Fase para Extração Semântica de FMEA e Confiabilidade com LLMs

O pipeline completo (Figura 1 do artigo) integra pré-processamento relacional no banco CMMS, harmonização determinística da árvore RDS-PP e **cinco tarefas principais de inferência semântica** (além de um passo extra de refinamento de *outliers* de ação). Cada requisição em nível de registro é executada em uma **conversa isolada (*fresh conversation*)** para evitar contaminação cruzada de contexto entre ordens de serviço.

### 2.1 Pré-Processamento Relacional e Harmonização RDS-PP
- **Consolidação Cronológica (`WO_ID` → `Merged_Descriptors`):** As tabelas `WORKORDER` (1 linha por OS com descrição primária), `WORKLOG` ($0..N$ notas técnicas com *timestamp*) e `FAILURECODE` são unidas pela chave estável `WO_ID`. Notas idênticas duplicadas na mesma OS são suprimidas; notas distintas são ordenadas cronologicamente e concatenadas com separadores identificados pela origem em `Merged_Descriptors`. Isso preserva a sequência documental em que uma abertura genérica ("Turbina parada por alarme") recebe diagnóstico e troca de peça dias depois no `WORKLOG`.
- **Limpeza e Anonimização Zero-Retention:** Expressões regulares removem quebras de linha de banco, tags de markup e sequências de escape, normalizam abreviações recorrentes e mascaram identificadores comerciais sensíveis (operador, parques, localização da turbina, nomes de OEMs e empreiteiras) antes do envio via API sob acordo de *zero-data-retention*.
- **Harmonização de Dicionário RDS-PP:** Um mapeamento determinístico prévio converte **123 códigos legados ativos** (75 WTG + 48 BoP) em **99 códigos-alvo** (63 WTG + 36 BoP), organizados em **24 grupos funcionais** (19 grupos de aerogerador — expandidos de 18 após a separação explícita de `Pitch System` — e 5 grupos de BoP), consolidando categorias duplicadas de refrigeração e *switchgear* e mantendo a proveniência do código legado.

### 2.2 Sequência das Tarefas Semânticas e Refinamento

1. **Classificação Direcionada e Auditoria de Código de Sistema RDS-PP (Tarefas 1 e 2):**
   - *Bypass Direcionado:* Registros sem código (`1.251` OS) e registros candidatos a discrepância histórica de pitch identificados por triagem textual/taxonômica (`1.105` OS) vão direto para a **Classificação de Código de Sistema** (`Medium` reasoning effort), que propõe o código RDS-PP alvo e o componente físico (que pode estar abaixo da granularidade do código RDS-PP).
   - *Auditoria Ampla de Código de Sistema:* Os `13.960` registros restantes passam por uma **Auditoria Binária**, onde o modelo compara o código atual com `Merged_Descriptors` e a topologia da turbina, retornando `relabelling_flag` booleana + justificativa + confiança + flag de revisão. Apenas os `628` registros sinalizados na auditoria são roteados para reclassificação pós-auditoria (`13.332` permanecem intocados).

2. **Extração em Lote de Taxonomias Candidatas Consciente de Topologia (*Topology-Aware Batching* — Tarefa 3):**
   - Todos os registros são agrupados pelo código de sistema aceito/retido **e subdivididos pela configuração topológica de hardware** aplicável àquela subfrota (`125` lotes no total, processados com **`High` reasoning effort** e concorrência máxima de 5).
   - Os quatro eixos topológicos injetados nos prompts são:
     1. **Topologia do Gerador:** Indução gaiola de esquilo (*squirrel-cage*), indução rotor bobinado (*wound-rotor*), duplamente alimentado (**DFIG**) ou síncrono de excitação elétrica *direct-drive*, com a respectiva arquitetura de conversor;
     2. **Topologia do Drivetrain:** Multiplicadora de alta velocidade (*high-speed geared*) vs. acionamento direto (*direct-drive*);
     3. **Arquitetura do Sistema de Pitch:** Acionamento eletromecânico (motores, inversores, carregadores e baterias de backup) vs. sistema hidráulico (bombas, válvulas proporcionais, cilindros e acumuladores);
     4. **Arquitetura do Yaw:** Motores eletromecânicos (*yaw drives*), cálipers hidráulicos de fricção ou conjuntos de freio passivo.
   - Esse condicionamento topológico impede interpretações fisicamente impossíveis de termos ambíguos como *"drive"*, *"controller"* ou *"accumulator"*. O prompt exige explicitamente a **retenção de anomalias raras e tecnicamente específicas (incluindo casos de ocorrência única)** e a criação de perfis separados quando mecanismos ou causas distintos são inferidos. As estimativas numéricas geradas durante o lote são descartadas.

3. **Classificação de Tipo de Manutenção e Rotulagem de Ação (Tarefa 4):**
   - Executada individualmente por registro (`Medium` reasoning effort) usando o texto consolidado, contexto do sistema, topologia e o dicionário de ações candidato daquele sistema.
   - **Taxonomia de 6 Classes Mutuamente Exclusivas (adaptada da norma EN 13306:2017):**
     - `Corrective`: Reparo/restauração após detecção de falha ou degradação funcional;
     - `Preventive`: Serviço rotineiro baseado em calendário ou tempo/uso de operação;
     - `Predictive`: Intervenção direcionada motivada por antecipação de falha via monitoramento de condição;
     - `Inspection`: Verificações/ensaios **sem reparo imediato** (se uma inspeção é seguida de reparo na mesma OS, o propósito global não é `Inspection`);
     - `Reset`: Restauração operacional exclusivamente via ações de controle, software ou religamento;
     - `Retrofit`: Campanhas, upgrades ou modificações de projeto;
     - *Desfechos de escape:* `Other` (evidência informativa sem classe adequada) e `Not enough information`.
   - **Padronização Semântica de Verbo Ativo + Componente:** A troca de um subcomponente passa a ser sistematicamente classificada como `Replace <subcomponente>` mesmo quando registrada historicamente como `Repair` no sistema-pai.

4. **Roteamento Determinístico e Extração Estruturada do Perfil de Evidência FMEA (Tarefa 5):**
   - Antes de invocar o LLM para modos de falha, regras determinísticas interceptam registros inelegíveis (ver Seção 3.1).
   - Para os `12.088` registros elegíveis, cada requisição recebe o texto-fonte, componente, topologia, `Maintenance_Type` e `Action_Taken` já inferidos, além do **Dicionário de Evidência de Modos de Falha** específico do par `(Sistema, Topologia)`.
   - O modelo vincula o registro a um **Perfil Estruturado de Evidência FMEA (*Failure-Mode Evidence Profile*)** contendo a cadeia diagnóstica completa articulada com a ação:
     - **`Failure_Mode` (Título do Modo de Falha):** Condição física/funcional atribuída ao item (avaliada em nível de registro);
     - **`Possible_Symptoms` (Sintomas Possíveis):** Indicações observáveis, códigos de alarme SCADA/CMS (`FM700`, vibração crescente, óleo na bandeja de retenção, queda de tensão em teste de autonomia);
     - **`Common_Mechanisms` (Mecanismos Comuns):** Explicação física representativa de como a degradação evolui (ex.: fadiga de contato rolante gerando *spalling* na pista, perda de pré-carga e redistribuição cíclica de carga em prisioneiros de raiz de pá, permeação de gás e fadiga de elastômero em acumuladores);
     - **`Candidate_Causes` (Causas Candidatas):** Fatores iniciadores ou contribuintes sintetizados do histórico de 9,2 anos e conhecimento de domínio (ex.: envelhecimento térmico, contaminação hidráulica, arco elétrico em alta frequência de chaveamento, perda de adesivo na base do sensor);
     - **`Action_Taken` (Ação Vinculada):** Intervenção executada ou recomendada sobre o item.

5. **Refinamento em Duas Passagens de Ações Inesperadas (*Unexpected-Action Refinement*):**
   - Registros que obtiveram um `Failure_Mode` específico aceito, mas caíram em `Other` no campo `Action_Taken` (`1.392` registros inicialmente), passam por um sub-lote de clusterização semântica (`57` sub-batches) para descobrir novas categorias granulares de ação, seguido de uma segunda passagem de re-rotulagem por registro — reduzindo o residual `Other` de ações para apenas **`136` registros (0,83% do corpus)**.

---

## 3. Guardrails Anti-Alucinação, Contratos JSON/Schema e Limiares de Confiança

O artigo estabelece uma arquitetura rigorosa de controle onde **o LLM nunca tem autoridade direta para alterar o banco ou agregar estatísticas** sem passar por validadores estruturais e portões determinísticos.

### 3.1 Contratos Estritos de JSON Schema e Retries Estruturais
- Todas as respostas da API são validadas contra **JSON Schemas específicos por tarefa**, exigindo obrigatoriamente: rótulo proposto (restrito às taxonomias/dicionários fornecidos ou tokens de escape), **`evidence_rationale` de uma frase** ancorando a proposta ao texto-fonte, **`confidence_tier` ordinal** (`High`, `Medium`, `Low`) e **`human_review_flag` booleana**.
- Respostas não parseáveis ou estruturalmente incompletas disparam repetição automática da requisição (*retry loop*). Ao final da execução sobre os 16.316 registros, **zero requisições permaneceram sem resposta ou estruturalmente inválidas**.

### 3.2 Regra Conjunta de Aceitação e Tratamento de Confiança Não-Calibrada
- Os autores tratam explicitamente o `confidence_tier` gerado pelo LLM como uma **autoavaliação ordinal não calibrada** (e não como probabilidade frequentista real de acerto).
- **Portão de Aceitação Automatizada (*Joint Acceptance Rule*):** Uma proposta em nível de registro só é **aceita** se, e somente se:
  $$\text{Accepted} \iff (\text{confidence\_tier} = \text{High}) \land (\text{human\_review\_flag} = \text{False})$$
- Na requisição combinada de `Maintenance_Type` + `Action_Taken`, **cada campo é avaliado independentemente** contra essa regra.
- **Política de Fallback Conservadora (*Fail-Safe*):**
  - *Em Códigos de Sistema:* Se a proposta falhar no portão de aceitação, a atualização é **descartada**, preservando intacto o código legado original ou o status `Not specified` (evitando corromper a árvore RDS-PP com palpites de média/baixa confiança).
  - *Em Tipo de Manutenção, Ação e Modo de Falha:* Se a proposta falhar no portão, o campo recebe automaticamente `Not enough information` e é roteado para fila de revisão humana.

### 3.3 Regras Determinísticas de Exclusão, Precedência e Flag de Candidato a Falha Funcional
1. **Precedência Antes da Inferência de Modo de Falha:**
   - *Regra 1 (Propagação de Incerteza):* Se `Action_Taken == "Not enough information"`, então `Failure_Mode` recebe deterministicamente `"Not enough information"` (**3.137 registros** interceptados sem gastar tokens de LLM).
   - *Regra 2 (Exclusão Física por Tipo):* Caso contrário, se `Maintenance_Type` $\in \{\text{Preventive}, \text{Retrofit}\}$, então `Failure_Mode` recebe deterministicamente `"Not Applicable"` (**1.091 registros**: 921 `Preventive` + 170 `Retrofit`). Nota-se que 465 registros `Preventive` com ação não resolvida caíram em `Not enough information` no modo de falha justamente porque a Regra 1 precede a Regra 2.
2. **Regra Determinística de Seleção de Candidatos a Falha Funcional (*Candidate Functional-Failure Flag*):**
   - Utilizada para filtrar a população analítica descritiva (10.772 registros WTG elegíveis):
     - Para `Corrective`, `Predictive` ou `Reset`: retém o registro **a menos que ambos** `Action_Taken` e `Failure_Mode` pertençam a `{Not enough information, Not Applicable}` (logo, `Other` ou uma ação informativa com modo não resolvido ainda qualificam o registro para revisão de engenharia);
     - Para `Inspection` ou `Other`: retém o registro **somente se** `Failure_Mode` $\notin \{\text{Not enough information}, \text{Not Applicable}, \text{Other}\}$;
     - Exclui todos os demais (`Preventive`, `Retrofit`, `Not enough information`).
3. **Agregação 100% Determinística:** Contagens, proporções e distribuições são calculadas exclusivamente por scripts Python sobre os rótulos finais por registro; estimativas de frequência emitidas pelo LLM durante a extração de taxonomias em lote são explicitamente descartadas.

### 3.4 Desenho de Validação Amostral Balanceada (Método do Cubo) e Métricas de Aprovação
Para auditar a qualidade sem viés de seleção e respeitando o orçamento de revisão humana:
- **Amostragem Balanceada de Igual Probabilidade (*Cube Method*, Deville & Tillé, 2004):** Selecionou-se uma amostra sem reposição de **$n = 800$ registros únicos** ($N = 16.316$, probabilidade de inclusão $\pi_i = n/N \approx 0,04903$, peso de expansão $20,395$), balanceada simultaneamente sobre **15 indicadores categóricos** das quatro distribuições marginais de saída (matriz de balanceamento de posto 12, estágio de voo + *pairwise pivotal landing*). O erro absoluto máximo entre a proporção da amostra e a do arquivo completo foi de apenas **0,224 pontos percentuais** (Tabela 5).
- **Rubrica Assimétrica de Auditoria Baseada na Fonte (3.200 julgamentos binários):**
  - *Rótulos específicos alterados (`Changed`):* Exigiam **suporte positivo explícito** na narrativa-fonte na especificidade afirmada (rejeitando especificidade diagnóstica não comprovada, ex.: cravar *"fadiga de contato rolante"* quando o texto só provava defeito genérico de rolamento via alarme e melhora pós-troca).
  - *Rótulos específicos mantidos (`Unchanged`):* Aprovados **a menos que claramente contraditos** pelo texto-fonte (texto curto/insuficiente isoladamente não reprova rótulo legado consistente).
  - *Desfechos de escape (`Not specified`, `Not enough information`, `Not Applicable`, `Other`):* Auditados estritamente — um `Not enough information` ou `Not Applicable` era **rejeitado** caso o texto contivesse qualquer evidência válida de condição anormal, falha de lâmpada de aviação, vazamento, corrosão ou recomendação identificável.
- **Estimador de Variância sob Amostragem Balanceada (Deville & Tillé, 2005):** Calculado via resíduos $e_{ij}$ da regressão OLS das aprovações $y_{ij} \in \{0,1\}$ sobre os indicadores de balanceamento de posto $r$, com correção de população finita $(1 - n/N)$:
  $$\widehat{\mathrm{Var}}(\hat{p}_j) = \frac{1 - n/N}{n(n - r)} \sum_{i \in s} e_{ij}^2$$
  A mesma formulação aplicada à fração aprovada por registro $z_i = \frac{1}{4}\sum_{j=1}^4 y_{ij}$ preserva a dependência intra-registro entre os 4 campos.

---

## 4. Resultados Quantitativos e Taxonomia Empírica de Modos de Falha Eólicos

### 4.1 Rendimento de Aceitação (*Workflow Acceptance Yields*) no Corpus Completo ($N = 16.316$)
- **Códigos de Sistema RDS-PP:** Dos `2.984` registros direcionados, **`2.178` atualizações foram aceitas (73,0% dos alvos; 13,35% do corpus)**:
  - *Extração de Sistema de Pitch:* **99,1% de aceitação** (`1.095 / 1.105` registros), realocando massivamente registros antes escondidos em `Rotor Blades` (830), `Hydraulic Systems` (174) e `Rotor Hub` (155) para `Pitch System` geral (481), `Pitch emergency power supply/batteries` (177), `Pitch motor converter/inverter` (82), `Pitch controller` (77), `Pitch hydraulic oil tank` (72) e outros subgrupos de pitch;
  - *Reclassificação Pós-Auditoria:* **93,5% de aceitação** (`587 / 628` registros sinalizados entre os 13.960 auditados);
  - *Recuperação de Códigos Ausentes:* **39,6% de aceitação** (`496 / 1.251` registros), refletindo descrições curtas sem contexto inicial de sistema (recuperando principalmente distribuição elétrica BT da turbina [151], torre [130], sistema de controle [48], gerador [45] e luzes de obstáculo de aviação [38]).
- **Tipo de Manutenção:** **`14.251` registros aceitos (87,34%)** e `2.065` não resolvidos (12,66%). Exatamente **`3.997` registros (24,50% do corpus)** mudaram em relação ao rótulo legado (`Corrective`/`Predictive`), migrando sobretudo de `Corrective` para `Preventive` (1.386), `Inspection` (1.370), `Other` (456), `Reset` (367), `Predictive` (239) e `Retrofit` (170).
- **Ação de Manutenção:** **`13.179` registros aceitos (80,77%)** e `3.137` não resolvidos (19,23%). Em **`8.611` registros (52,78%)** houve mudança do verbo ativo ou adição de granularidade em nível de componente, além de **`1.350` campos vazios restaurados (8,27%)**. Entre os 10.772 registros WTG candidatos a falha, os verbos dominantes são `Replace` (5.761 ocorrências), `Repair` (1.828), `Inspect` (770), `Adjust` (376), `Clean` (284), `Reset` (224) e `Install` (166). As ações específicas mais frequentes incluem `Repair blade surface` (669), `Inspect tower surfaces` (134), `Replace fuse` (133, transversal a 7 sistemas funcionais, incluindo conversor, *drivetrain*, pitch, transformador e yaw), `Replace emergency lantern` (133), `Replace safety signage` (113), `Replace broken bolt` (108) e `Replace gearbox` (101).
- **Perfis de Evidência de Modos de Falha:** **`11.661` registros aceitos (71,47%)** — sendo `11.627` títulos específicos e `34` `Other` (10.654 em turbinas e 1.007 em BoP) —, **`3.441` `Not enough information` (21,09%)** (média de 22,2 palavras por registro, mediana 20, intervalo 3–97 palavras, nenhum em branco, dominados por notificações administrativas ou paradas sem narrativa diagnóstica) e **`1.214` `Not Applicable` (7,44%)**.
- **Impacto na Distribuição Relativa de Falhas Candidatas por Subsistema (Figura 11):** Ao comparar a linha de base legada (13.758 registros WTG com código) contra a população enriquecida e filtrada pela flag de candidato (10.649 registros WTG), a nova categoria **`Pitch System` salta +9,67 pp**, enquanto caem `Rotor Blades` (**−6,99 pp**), `Hub & Main Shaft` (**−2,71 pp**) e `Non-Pitch Hydraulics` (**−2,57 pp**), além de ganhos de visibilidade em `Electrical Other` (+0,90 pp), `Yaw System` (+0,85 pp) e `Control System` (+0,60 pp).

### 4.2 Resultados da Validação Auditada ($n = 800$) e Padrões de Rejeição

| Campo Avaliado | Aprovação Global (± IC 95%) | Rótulos Específicos / Alterados | Rótulos Mantidos (*Unchanged*) | Desfechos de Escape (`Unresolved` / `Inapplicable` / `Other`) |
| :--- | :---: | :---: | :---: | :--- |
| **Código de Sistema RDS-PP** | **94,8% ± 1,5 pp** (758/800) | Alterados: **94,3%** (99/105) | **94,6%** (619/654) | `Not specified`: **97,6%** (40/41) |
| **Tipo de Manutenção** | **87,3% ± 1,7 pp** (698/800) | Alterados: **64,9%** (113/174) | **99,2%** (499/503) | `Unresolved`: **81,2%** (82/101) · `Other`: **18,2%** (4/22) |
| **Ação de Manutenção** | **85,6% ± 2,3 pp** (685/800) | Específicos: **84,7%** (542/640) | n.a. | `Unresolved`: **89,0%** (137/154) · `Other`: 6/6 |
| **Modo de Falha (Título + Escapes)** | **77,5% ± 2,6 pp** (620/800) | Títulos específicos: **87,7%** (500/570) | n.a. | `Unresolved`: **46,7%** (79/169) · `Not Applicable`: **67,8%** (40/59) · `Other`: 1/2 |
| **Média Igualitária Cross-Field** | **86,3% ± 1,2 pp** (2.761/3.200) | — | — | **58,8%** (470/800) com os **4 campos aprovados simultaneamente** |

**Achados Críticos da Análise de Rejeições:**
- **Os escapes dominam os erros de Modo de Falha:** Enquanto títulos específicos de modos de falha tiveram **87,7% de aprovação** (500/570), **61,1% de todas as rejeições de modo de falha (110 de 180)** vieram de desfechos de escape (`Unresolved` com apenas 46,7% de aprovação e `Not Applicable` com 67,8%). O pipeline (por limiar conservador ou propagação determinística) descartou como "sem informação" ou "não aplicável" registros que continham condições anormais amplas, alarmes informativos, vazamentos ou falhas secundárias descritas junto a serviços rotineiros.
- **Confusão Atividade vs. Propósito em Tipo de Manutenção:** A queda para 64,9% nos tipos alterados e 18,2% em `Other` decorreu de confundir a atividade física (limpeza, troca, inspeção seguida de reparo) com o propósito da intervenção (ex.: na OS `1131182`, a correção de nível excessivo de óleo da *gearbox* ocorreu durante uma manutenção anual, mas seu propósito documentado era corretivo/remedial).
- **Inflação de Contagem por Múltiplas OS sobre o Mesmo Evento Físico (Auditoria `Replace gearbox`):** A revisão qualitativa das **101 ordens rotuladas como `Replace gearbox`** (Tabela 9) revelou que apenas **48 eram relatos principais ancorando grupos provisórios de troca**, enquanto **34 eram relatos adicionais/potencialmente duplicados da mesma intervenção**, **9 eram apenas planos/sugestões sem confirmação de conclusão**, **4 eram trabalhos administrativos/colaterais** e **6 eram menções residuais em texto de alarme**. Isso comprova que **contagem de OS $\neq$ contagem de falhas físicas independentes**.
- **Patologias Qualitativas nos Perfis FMEA:** A revisão de coerência (Seção 3.5.2) apontou: (i) *excesso de especificidade diagnóstica* (assumir fadiga de contato rolante apenas por vibração/ruído); (ii) *intervenção travestida de modo de falha* (ex.: `Temporary oil cleanliness conditioning intervention`) ou *intervenção listada como sintoma* ("renovação preventiva da string de baterias" dentro de `Possible Symptoms`); (iii) *sobreposição de fronteiras* entre `Blade shell or coating damage` e `Composite crack or laminate delamination`; (iv) *desfechos funcionais opostos fundidos no mesmo título* (`Pitch brake assembly fails to release or hold as intended`); e (v) *alocação pelo local de coleta em vez da origem física* (`Hydraulic oil leakage into hub retention tray` alocado em `Hub & Main Shaft` embora o óleo frequentemente venha do circuito hidráulico de pitch).

### 4.3 Economia Computacional e Distribuição de Tokens por Tarefa
Dos **`$368.86`** e **6,83 h** totais:
- As duas etapas densas em nível de registro consumiram **76,2% do orçamento financeiro** e **91,0%–82,5% de tokens de entrada** (por repetirem taxonomias/dicionários estáticos em cada requisição individual): *Failure-mode labelling* (`$152.87` [41,4%], 1,92 h, 3.169 input tokens/registro) e *Maintenance-type & action labelling* (`$128.21` [34,8%], 2,48 h, 1.381 input tokens/registro).
- Já a *Extração em Lote de Taxonomias* (`High` reasoning effort) custou apenas **`$25.43` (6,9%)** em 1,55 h (`$0.2034`/batch), invertendo o perfil de tokens (**61,8% de saída** [12.293 tokens/batch] vs. 38,2% de entrada [7.597 tokens/batch]). Auditoria completa de códigos de sistema custou `$37.03` (10,0%, 0,45 h, 8,55 it/s).

### 4.4 Taxonomia Empírica Extraída: Top Modos de Falha e Contraste Topológico de Pitch
- **Principais Modos de Falha na Frota (Tabela 7, dentro dos 11.661 aceitos):**
  1. *Rotor Blades:* `Blade shell or coating damage requiring repair` (**704 OS**) e `Blade root attachment bolt fracture or loosening` (**127 OS** — fratura por fadiga, perda de pré-carga e alarmes de pitch);
  2. *Generator:* `Drive-end bearing rolling-contact fatigue` (**122 OS**) e `Non-drive-end bearing rolling-contact fatigue` (**110 OS**), claramente separados dos defeitos da instrumentação CMS;
  3. *Control System:* `InterBus node, input/output card or bus controller failed` (**116 OS** — códigos `FM700`, `FM300`, `FM345`);
  4. *Converter:* `Converter control, distribution, or driver printed circuit board fails` (**114 OS** — placas `TDB`, `AEAB`, `AEBI`, `AEPS`, `AEDB`, `DB`, `CCB`) e `Main inverter stator/line/control contactor or relay fails` (**86 OS** — trips `FM300`, `FM1201`, `FM1208`, `FM1209`);
  5. *Condition Monitoring:* `Vibration sensor becomes detached or shifts position` (**111 OS** — falha de adesivo/base exigindo recolagem, sem falha mecânica real do ativo monitorado!) e `CMS communication path fails at fibre converter` (**109 OS**);
  6. *Hub & Main Shaft:* `Hydraulic oil leakage into hub retention tray` (**89 OS**).
- **Contraste Topológico Pitch Elétrico (130 turbinas) vs. Pitch Hidráulico (150 turbinas) (Tabela 8):**
  - *Pitch Elétrico:* Dominado por armazenamento de energia de emergência, eletrônica de potência e comutação — (1) perda de capacidade/colapso de tensão de baterias de pitch (**65 OS**), (2) falha de chaveamento/feedback do contator de bateria (**30 OS**), (3) falha eletrônica interna do inversor de pitch (**26 OS**), (4) falha do carregador de baterias (**23 OS**), (5) falha elétrica/mecânica interna do motor de pitch (**23 OS**), (6) falha do módulo eletrônico mestre do controlador de pitch (**21 OS**) e (7) falha do freio de pitch em liberar ou segurar (**20 OS**).
  - *Pitch Hidráulico:* Dominado por contenção de fluido, armazenamento pneumático-hidráulico e atuadores — (1) vazamento hidráulico combinado com folga mecânica (**29 OS**), (2) falha de cabo/conexão de comunicação **CAN bus** oxidada ou afrouxada por vibração (**20 OS** — capturando com precisão a interface eletroeletrônica dentro do pitch hidráulico), (3) degradação da capacidade de pressão do acumulador por permeação de gás/fadiga de elastômero (**17 OS**), (4) falha funcional do cilindro/atuador de pitch (**13 OS**), (5) vazamento externo de óleo no cilindro por desgaste de vedação (**13 OS**), (6) bomba hidráulica incapaz de manter pressão requerida (**10 OS**) e (7) falha de válvula proporcional/controle de pitch por contaminação ou bobina degradada (**10 OS**).

---

## 5. Lições Diretas para a Camada 3 (Agente O&M + Hybrid RAG + Pydantic v2) e UI

As descobertas empíricas, falhas auditadas e escolhas arquiteturais de Malyi et al. traduzem-se diretamente em requisitos de engenharia para o **Wind Ops Copilot**:

### 5.1 Camada 3 — Agente O&M, Contratos Pydantic v2 e Hybrid RAG
1. **Modelagem Estrita em Pydantic v2 com Proveniência e Contratos de Confiança:**
   - Todo output estruturado extraído de ordens de serviço ou gerado pelo Agente O&M deve implementar validadores **Pydantic v2** espelhando os *Output Controls* da Tabela 2: `evidence_rationale: str` (citação curta obrigatória ancorada no `WO_ID`), `confidence_tier: Literal["High", "Medium", "Low"]`, `human_review_flag: bool` e enums dinâmicos vinculados ao subsistema RDS-PP.
   - **Separação Ontológica Rígida no Schema FMEA:** Para evitar a patologia detectada na Seção 3.5.2 (misturar intervenções dentro de sintomas ou causas vazias do tipo *"causa não registrada"*), os modelos Pydantic devem validar separadamente `observed_condition` (título do modo de falha sem inferir mecanismo microscópico não provado, preferindo *"Generator DE bearing defect"* a *"rolling-contact fatigue"* quando não houver laudo metalúrgico), `symptoms_and_alarms` (apenas sinais SCADA/CMS e observações sensoriais), `candidate_mechanisms`, `candidate_causes`, `planning_status: Literal["Planned/Recommended", "Performed/Completed", "Unconfirmed"]` e `action_taken` (`verb` + `target_component`).
2. **Injeção Obrigatória de Metadados de Topologia no Hybrid RAG (*Topology-Conditioned Retrieval & Prompting*):**
   - Ao indexar históricos de manutenção, manuais OEM e tabelas FMEA no **Hybrid RAG** (busca vetorial densa + BM25 lexical para códigos exatos como `FM700`, `FM1201`, `AEAB`, `RDS-PP`), os chunks devem carregar metadados filtráveis de topologia da turbina (`pitch_type: electrical | hydraulic`, `drivetrain_type: geared | direct_drive`, `generator_topology`, `yaw_topology`).
   - Isso impede que o RAG recupere diagnósticos de acumuladores/válvulas proporcionais para uma turbina com pitch elétrico a baterias, além de separar falhas reais do ativo monitorado (ex.: rolamento do gerador) de falhas da própria cadeia de instrumentação CMS (sensor de vibração descolado ou conversor de fibra óptica inoperante).
3. **Desacoplamento entre Inferência Semântica e Agregação/Cálculo (Zero-Math no LLM) + Deduplicação de Episódios:**
   - Jamais permitir que o LLM estime frequências, MTBF ou contagens de troca de grandes componentes a partir de múltiplos chunks. Conforme provado pelo caso `Replace gearbox` (101 OS $\rightarrow$ apenas 48 relatos principais, 34 duplicatas e 9 planos não confirmados), o Agente O&M deve agrupar ordens correlatas por `(turbine_id, subsystem_code, janela_temporal)` e reconciliá-las com **episódios de não-geração reconstruídos do SCADA** antes de computar indicadores de confiabilidade, mantendo contagens separadas para *ordens de serviço*, *eventos de manutenção confirmados* e *episódios operacionais de downtime*.
4. **Revisão Inteligente dos Desfechos de Escape (`Not enough information` / `Not Applicable`) e Prompt Caching:**
   - Como 61,1% dos erros de modo de falha ocorreram nos escapes (especialmente quando a falha de `Action_Taken` propagou deterministicamente `Not enough information` para `Failure_Mode`, ou quando manutenções preventivas continham achados corretivos secundários), o pipeline do Copilot não deve descartar cegamente uma OS preventiva/inspeção se o texto contiver entidades de defeito (vazamento, corrosão, alarme ativo).
   - Como 84,4% dos 83 milhões de tokens do pipeline foram tokens de entrada repetindo dicionários RDS-PP e taxonomias estáticas (chegando a 91,0% de input na etapa de modos de falha), o uso de **Prompt Caching** prefixando a taxonomia do par `(Sistema, Topologia)` e agrupando requisições por subsistema reduzirá drasticamente a latência e o custo por OS.

### 5.2 Camada de UI — Copiloto *Human-in-the-Loop* para Triagem, Auditoria e Entrada no CMMS
Inspirado diretamente nas diretrizes de interface *human-in-the-loop* da Seção 4.5 e nos achados de viés de ancoragem humana (Wang et al., Seção 4.1):
1. **Cards de Evidência Lado a Lado (*Source-First Provenance UI*):** Exibir sempre o histórico cronológico consolidado (`Merged_Descriptors` com *timestamps* do `WORKLOG` e `WO_ID` clicável) ao lado dos rótulos sugeridos e do `evidence_rationale` destacado no texto, permitindo aceitar, corrigir ou postergar com registro de versão do modelo/taxonomia e usuário revisor.
2. **Fila Prioritária de Revisão Orientada pelas Fragilidades Empíricas do Estudo:** Priorizar automaticamente na UI de auditoria: (i) outputs com confiança `< High` ou `human_review_flag = True`; (ii) **mudanças de `Maintenance_Type`** (onde a aprovação caiu para 64,9%, destacando conflito entre atividade vs. propósito); (iii) **desfechos de escape (`Not enough information` e `Not Applicable`) em Modo de Falha** (onde a aprovação foi de apenas 46,7% e 67,8%); e (iv) alertas de **possível duplicata de evento** quando múltiplas OS do mesmo ativo citarem substituições maiores (ex.: *gearbox*, gerador, pá).
3. **Formulário Inteligente de Entrada/Enriquecimento de OS:** Separar visualmente na UI:
   - *Status de Execução* (`Planejado/Recomendado` vs. `Executado/Concluído`) separado do `Maintenance_Type` (e identificadores de campanha/retrofit para não inflar taxas de falha com upgrades aerodinâmicos);
   - *Três Timestamps Operacionais Distintos:* (a) início/fim do trabalho físico, (b) restauração operacional da turbina (link direto com a linha do tempo SCADA) e (c) encerramento administrativo da OS;
   - *Diferenciação Visual entre Condição Confirmada na OS vs. Contexto FMEA do Perfil:* Exibir o título do `Failure_Mode` como afirmação específica sobre a OS atual, enquanto `Common Mechanisms`, `Possible Symptoms` e `Candidate Causes` aparecem claramente rotulados na UI como **contexto de perfil FMEA da frota** (evitando que o engenheiro assuma que todas as causas candidatas ocorreram naquele evento específico).

---

## 6. Mapa Estrutural do PDF Original

| Seção no Artigo | Páginas | Conteúdo Técnico Principal |
| :--- | :---: | :--- |
| **Title, Abstract, Keywords & Nomenclature** | p. 1 | Escopo (16.316 registros, 280 turbinas, 31 parques, 9,2 anos), síntese metodológica, métricas de aprovação (`n = 800`, média 86,3%) e siglas (API, CMMS, FMEA, LLM, NLP, RDS-PP, SCADA). |
| **1. Introduction** (`1.1 Background`, `1.2 Problem statement`, `1.3 Research objectives and scope`) | pp. 2–4 | Revisão de confiabilidade eólica, FMEA e NLP/LLMs em CMMS; caracterização das 5 falhas de qualidade de dados legados (Tabela 1); questão de pesquisa e 5 objetivos operacionais. |
| **2. Methodology** (`2.1 Data description` – `2.3 Data processing and automated labelling pipeline`) | pp. 4–7 | Caracterização da frota (635,2 MW, IBM Maximo, 2017–2026); terminologia formal; integração `WORKORDER` + `WORKLOG` + `FAILURECODE`; harmonização RDS-PP (123 $\rightarrow$ 99 códigos, 24 grupos); sequência das 5 tarefas + refinamento de ações inesperadas e fluxograma completo (**Figura 1**, p. 7). |
| **2. Methodology (cont.)** (`2.4 Design considerations`, `2.5 Input/output structure`, `2.6 Validation design`) | pp. 6, 8–11 | Configuração `gpt-5.4-thinking` (`Medium`/`High` effort); prompts conscientes de 4 eixos de topologia; validação JSON Schema; portão `High` confidence + sem review flag; regras determinísticas e flag de candidato; **Tabela 2** (p. 9); amostragem balanceada pelo Método do Cubo ($n = 800$), rubrica de auditoria e variância OLS (Equações 1–3). |
| **3. Results — Labelling & Unresolved Outcomes** (`3.1` – `3.1.5`) | pp. 11–17 | Exemplos enriquecidos (**Tabela 3**); rendimentos de código de sistema (**Figura 2** e Sankey **Figura 3**), tipo de manutenção (Sankey **Figura 4**), ações (Sankey **Figura 5**) e modos de falha (**Figura 6**); análise de registros `Not enough information` e `Not Applicable` (**Tabela 4**, p. 17). |
| **3. Results — Validation & Economics** (`3.2` – `3.3.2`) | pp. 15–21 | Balanço da amostra (**Tabela 5**); taxas globais e por subgrupo (**Figura 7**, **Tabela 6**); combinações conjuntas de rejeição (**Figura 8**); síntese qualitativa dos 439 campos rejeitados; custos de API (`$368.86`), tempo (6,83 h), throughput (**Figura 9**) e distribuição dos 82,97M tokens (**Figura 10**, p. 21). |
| **3. Results — Descriptive Outputs & Qualitative Reviews** (`3.4` – `3.5.2`) | pp. 20–27 | Mudança de share por subsistema com destaque para Pitch +9,67 pp (**Figura 11**); distribuição de verbos (**Figura 12**) e top 20 ações (**Figura 13**); top 10 perfis FMEA (**Tabela 7**, p. 24); comparação Pitch Elétrico vs. Hidráulico (**Tabela 8**, p. 26); auditoria das 101 OS `Replace gearbox` (**Tabela 9**, p. 26) e crítica de coerência de perfis FMEA. |
| **4. Discussion** (`4.1 LLM limitations` – `4.5 Future research directions`) | pp. 27–31 | Limitações do LLM, vieses de retenção e propagação entre estágios; *trade-offs* de implementação e estimativa para deploy local; condições de transferência entre frotas; protocolo multi-especialista de benchmark e teste de propagação; reconciliação futura SCADA/CMMS e design de interface CMMS *human-in-the-loop*. |
| **5. Conclusion, Data Availability, Governance & References** | pp. 31–33 | Conclusões executivas, link do repositório MIT (Zenodo/GitHub), governança de anonimização e zero-data-retention, declarações e 38 referências bibliográficas. |
