---
title: "Failure Rate, Repair Time and Unscheduled O&M Cost Analysis of Offshore Wind Turbines"
authors:
  - "James Carroll"
  - "Alasdair McDonald"
  - "David McMillan"
year: 2016
venue: "Wind Energy (Wiley), 19(6), 1107–1119 (Strathprints 54141)"
doi: "10.1002/we.1887"
source_pdf: "docs/references/academic_pdfs/papers/07_carroll_2016_wind_turbine_om_failure_costs.pdf"
fleet_sample: "~350 turbinas eólicas multi-MW (2-4 MW, rotor 80-120 m, gearbox + indução), 1.768 turbinas-ano (~15,5 milhões de horas)"
subsystems_covered:
  - "Pitch/Hydraulic"
  - "Generator"
  - "Gearbox"
  - "Blades"
  - "Hub"
  - "Power Supply/Converter"
  - "Transformer"
  - "Yaw"
relevant_project_layers:
  - "agent_rag"
  - "ui"
---

# Síntese Técnica — Carroll, McDonald & McMillan (2016)

## Ficha Técnica Resumida

| Campo | Especificação |
| :--- | :--- |
| **Título Original** | *Failure Rate, Repair Time and Unscheduled O&M Cost Analysis of Offshore Wind Turbines* |
| **Autores & Afiliação** | James Carroll, Alasdair McDonald e David McMillan — *Centre for Doctoral Training in Wind Energy Systems* / *Electronic and Electrical Engineering Department*, University of Strathclyde (Glasgow, UK) |
| **Publicação** | *Wind Energy* (Wiley), 19(6), 1107–1119, 2016 (versão Strathprints 54141; apoio EPSRC grant `EP/G037728/1`) |
| **DOI** | `10.1002/we.1887` |
| **Amostra da Frota** | ~350 turbinas eólicas offshore multi-MW de fabricante líder em 5–10 parques na Europa (janela de 5 anos) |
| **Idade Operacional** | Turbinas entre 3 e 10 anos de operação (**68%** entre 3–5 anos e **32%** > 5 anos) |
| **Exposição Acumulada** | **1.768 turbinas-ano** (~**15,5 milhões de horas** operacionais) |
| **Arquitetura das Turbinas** | Multi-MW idênticas na amostra: potência nominal **2–4 MW**, diâmetro de rotor **80–120 m**, trem de força com **caixa multiplicadora (*geared*) e máquina de indução** |
| **Fontes de Dados** | Base de Ordens de Serviço (*Work Orders*) + Base de Consumo de Material (*Material Usage*), cruzadas via SQL/Excel e filtradas para remover manutenções e inspeções programadas |
| **Métricas Extraídas** | Taxa de falha ($\lambda$), tempo efetivo de reparo na turbina (h), custo médio de material (€) e número médio de técnicos por subsistema e classe de severidade |

---

## 1. Problema, Base Empírica (1.768 Turbinas-Ano) e Definições de Severidade

### 1.1 O Problema Industrial e de Modelagem O&M
A confiabilidade de uma turbina eólica offshore e os recursos necessários para mantê-la podem representar **~30% do custo total de energia (CoE)** [1]. Modelos de custo de Operação e Manutenção (O&M) offshore são altamente sensíveis a quatro parâmetros de entrada por subsistema:
1. Taxa de falha ($\lambda$);
2. Tempo de reparo (*repair time*);
3. Quantidade de técnicos necessários;
4. Custo médio do reparo.

Até a publicação deste estudo, a literatura pública baseava-se majoritariamente em frotas **onshore antigas e de menor porte** (como WindStats/LWK com turbinas de até 20 anos e 200 kW, WMEP na Alemanha e dados suecos) ou em estimativas de especialistas (*expert knowledge*) com baixa resolução empírica. Faltavam dados reais de campo para turbinas multi-MW modernas (2–4 MW) operando em ambiente marinho.

### 1.2 Base Empírica e Pipeline de Tratamento (Fig. 2)
O conjunto analisado cobre **~350 turbinas offshore** (5–10 parques europeus, idade 3–10 anos), mantidas conforme os intervalos recomendados pelo fabricante, somando **1.768 turbinas-ano (~15,5 milhões de horas)**. O pipeline de extração seguiu seis etapas:
1. Acesso às bases de Ordens de Serviço (WO) e de Uso de Material de um fabricante líder;
2. Cruzamento via **SQL** pelo número da WO e limpeza em Excel para **excluir eventos programados** (*scheduled services/inspections*);
3. Soma do custo de todos os materiais consumidos em cada WO;
4. Categorização da falha em classes de severidade de custo;
5. Classificação do subsistema/componente por leitura do campo de texto longo da WO (*work order long text*) preenchido pelo técnico;
6. Cálculo de médias de tempo de reparo e de técnicos por subsistema e categoria.

### 1.3 Definição Operacional de Falha e Fórmula de Taxa de Falha ($\lambda$)
Não há padronização universal na indústria para o termo "falha". Neste trabalho, adota-se a definição de [11]:
> **Falha:** qualquer visita não programada a uma turbina (*outside of a scheduled operation*) na qual há **consumo de material** — desde consumíveis simples (ex.: escovas de carvão) até conjuntos completos (ex.: módulos IGBT ou geradores inteiros).

* **Exclusão de reinícios simples:** falhas resolvidas por reinício remoto, automático ou manual sem troca de peça **não** entram na contagem — a menos que se tornem recorrentes e passem a exigir visita não programada com consumo de material. (Diferente do projeto ReliaWind [16], que contabilizava paradas $\ge 1\text{ h}$ exigindo ao menos reinício manual).

A taxa de falha por turbina por ano ($\lambda$) é calculada pela **Equação (1)**:

$$\lambda = \frac{\sum_{i=1}^{I} \sum_{k=1}^{K} n_{i,k} / N_i}{\sum_{i=1}^{I} T_i / 8760} \qquad (1)$$

Onde:
* $\lambda$: taxa de falha (falhas / turbina / ano);
* $I$: número de intervalos de coleta de dados;
* $K$: número de subconjuntos (*subassemblies*);
* $n_{i,k}$: número de falhas no intervalo $i$ e subconjunto $k$;
* $N_i$: número de turbinas no intervalo $i$;
* $T_i$: duração total do período em horas (normalizada pelo ano de `8.760 h`).

### 1.4 Definição das 3 Classes de Severidade (Base ReliaWind)
Com base nas categorias ReliaWind [17], os eventos com dados financeiros foram agrupados em três faixas baseadas **exclusivamente no custo de material** (sem incluir tempo de deslocamento, *lead time*, mão de obra ou receita cessante — tornando o indicador independente da distância da costa):

| Classe de Severidade | Critério de Custo de Material | Exemplos Típicos Observados no Estudo |
| :--- | :--- | :--- |
| **Minor Repair** *(Reparo Menor)* | **`< €1.000`** | Consumíveis, óleo/reposição de fluido, sensores simples, vedações de porta/escotilha, escovas/anéis, pequenos reparos elétricos |
| **Major Repair** *(Reparo Maior)* | **`€1.000 – €10.000`** | Pacotes de IGBT no conversor, reparos intermediários em gerador, válvulas/bombas hidráulicas maiores |
| **Major Replacement** *(Grande Substituição)* | **`> €10.000`** | Substituição de caixa multiplicadora (`€230k`), cubo (`€95k`), pás (`€90k`), transformador (`€70k`) ou gerador (`€60k`) |
| *No Cost Data* *(Sem Dados de Custo)* | Sem registro de custo na base | `0,7` falhas/turbina/ano sem valor material associado na WO (exibidas separadamente nos gráficos) |

---

## 2. Taxas de Falha ($\lambda$), Modos Dominantes e Comparativo Onshore vs. Offshore

### 2.1 Taxa Global e Distribuição por Severidade
A taxa média global observada na frota é de **8,3 falhas/turbina/ano**, assim distribuída:
* **Minor Repairs:** `6,2` falhas/turbina/ano
* **Major Repairs:** `1,1` falhas/turbina/ano
* **Major Replacements:** `0,3` falhas/turbina/ano
* **No Cost Data:** `0,7` falhas/turbina/ano

> **Nota sobre estabilização temporal (Figs. 4–6):** Na amostra por ano operacional, há leve tendência de queda nos primeiros 5 anos e um pico no **Ano 6** impulsionado por falhas no sistema **Pitch/Hidráulico**. Por volta do 3º ano operacional, os autores destacam uma estabilização próxima a ~10 falhas/turbina/ano (~80% *Minor*, ~17,5% *Major Repair* e ~2,5% *Major Replacement*). O agregado não reproduz claramente a clássica **curva da banheira** (*bathtub curve*), pois o subsistema de maior volume (Pitch/Hidráulico, Fig. 5) não segue esse formato, mascarando subsistemas eletrônicos/elétricos (Conversor, Fig. 6) que apresentam comportamento mais próximo da curva da banheira.

### 2.2 Ranking de Subsistemas (Pareto — Fig. 3)
Os cinco maiores contribuidores para a taxa global de falhas offshore são:
1. **Pitch / Hydraulic — `13%` do total (`1,076` falhas/turb/ano):** maior ofensor global; junto com *Other Components*, responde por **26%** de todos os *Minor Repairs*.
2. **Other Components — `12,2%` (`1,005` falhas/turb/ano):** componentes auxiliares de acesso e vedação (elevadores, escadas, escotilhas, vedações de porta e nacele); praticamente sem falhas graves por serem itens de baixo custo unitário.
3. **Generator — `12,1%` (`0,999` falhas/turb/ano):** maior contribuidor de *Major Repairs* (`0,321`/ano — cerca de **30%** das falhas do gerador caem na faixa de *Major Repair*) e 2º maior em *Major Replacements* (`0,095`/ano).
4. **Gearbox — `7,6%` (`0,633` falhas/turb/ano):** 4º em frequência total, mas **1º lugar absoluto em *Major Replacements*** (`0,154` falhas/turb/ano vs. `0,095` do gerador).
5. **Blades — `6,2%` (`0,520` falhas/turb/ano):** predominância quase total de *Minor Repairs* (`0,456`/ano) e baixíssima taxa de *Major Replacement* (`0,001`/ano).

**Ponto crítico de criticidade:** Embora representem menos de 20% das ocorrências totais somados, **Gearbox (`0,154`) + Generator (`0,095`) respondem por `95%` de todas as grandes substituições (*Major Replacement*)** da frota. Já **Power Supply / Converter** (3º menor volume total, `0,180`/ano) possui altíssima concentração proporcional de *Major Repairs* (`0,081`/ano) devido à troca de módulos **IGBT** (`€1.000–€10.000`).

<details>
<summary>Detalhamento completo das taxas de falha por subsistema (valores exatos da Figura 3 — falhas/turbina/ano)</summary>

| Subsistema / Grupo | Major Replacement | Major Repair | Minor Repair | No Cost Data | Total (soma) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Pitch / Hyd** | 0,001 | 0,179 | 0,824 | 0,072 | **1,076** |
| **Other Components** | 0,001 | 0,042 | 0,812 | 0,150 | **1,005** |
| **Generator** | 0,095 | 0,321 | 0,485 | 0,098 | **0,999** |
| **Gearbox** | 0,154 | 0,038 | 0,395 | 0,046 | **0,633** |
| **Blades** | 0,001 | 0,010 | 0,456 | 0,053 | **0,520** |
| **Grease / Oil / Cooling Liq.** | 0,000 | 0,006 | 0,407 | 0,058 | **0,471** |
| **Electrical Components** | 0,002 | 0,016 | 0,358 | 0,059 | **0,435** |
| **Contactor / Circuit Breaker / Relay** | 0,002 | 0,054 | 0,326 | 0,048 | **0,430** |
| **Controls** | 0,001 | 0,054 | 0,355 | 0,018 | **0,428** |
| **Safety** | 0,000 | 0,004 | 0,373 | 0,015 | **0,392** |
| **Sensors** | 0,000 | 0,070 | 0,247 | 0,029 | **0,346** |
| **Pumps / Motors** | 0,000 | 0,043 | 0,278 | 0,025 | **0,346** |
| **Hub** | 0,001 | 0,038 | 0,182 | 0,014 | **0,235** |
| **Heaters / Coolers** | 0,000 | 0,007 | 0,190 | 0,016 | **0,213** |
| **Yaw System** | 0,001 | 0,006 | 0,162 | 0,020 | **0,189** |
| **Tower / Foundation** | 0,000 | 0,089 | 0,092 | 0,004 | **0,185** |
| **Power Supply / Converter** | 0,005 | 0,081 | 0,076 | 0,018 | **0,180** |
| **Service Items** | 0,000 | 0,001 | 0,108 | 0,016 | **0,125** |
| **Transformer** | 0,001 | 0,003 | 0,052 | 0,009 | **0,065** |

</details>

### 2.3 Modos de Falha Dominantes nos Top 3 Subsistemas (Figs. 7, 8 e 9)

| Subsistema (Top 3) | Top 5 Modos de Falha (% das falhas do subsistema) | Natureza Operacional Observada |
| :--- | :--- | :--- |
| **1. Pitch / Hydraulic** *(Fig. 7)* | 1. **Óleo (`17,0%`)**<br>2. **Válvulas (`13,9%`)**<br>3. **Acumulador (`10,7%`)**<br>4. **Borra / *Sludge* (`6,4%`)**<br>5. **Bomba (`5,9%`)** | Óleo + válvulas somam ~30% (vazamentos, trocas/completamentos não programados de óleo). Acumulador, válvulas e bombas são resolvidos majoritariamente por **substituição direta**; *sludge* está associado a falhas de sensores e vazamentos. |
| **2. Other Components** *(Fig. 8)* | 1. **Porta / Escotilha / Claraboia (`24,6%`)**<br>2. **Tampas / *Covers* (`6,0%`)**<br>3. **Parafusos defeituosos (`5,5%`)**<br>4. **Iluminação (`5,2%`)**<br>5. **Elevador / *Lift* (`4,7%`)** | Itens auxiliares de segurança, vedação e acesso humano à nacele/torre que geram visitas não programadas frequentes de baixo custo material. |
| **3. Generator** *(Fig. 9)* | 1. **Anéis coletores / *Slip rings* (`31,1%`)**<br>2. **Rolamentos (`11,6%`)**<br>3. **Tubulação de graxa (`7,9%`)**<br>4. **Rotor (`7,4%`)**<br>5. **Ventilador / *Fan* (`4,1%`)** | Desgaste eletromecânico e de lubrificação altamente concentrado nos anéis coletores (~1/3 das ocorrências do gerador) e rolamentos. |

### 2.4 Influência do Vento e Comparativo Onshore vs. Offshore (Figs. 10, 11 e 12)
* **Sensibilidade à velocidade média do vento (Fig. 10):** Turbinas em locais de maior vento médio apresentam maior taxa de falha. Offshore, o coeficiente angular da regressão é **`1,77`**, muito superior ao observado onshore (`0,08` em [18]), indicando sensibilidade acentuadamente maior ao regime de vento no mar. A intensidade de turbulência não apresentou tendência clara.
* **Comparativo Gerador e Conversor (Onshore [11] vs. Offshore):**

| Subsistema | Ambiente | Minor Repair | Major Repair | Major Replacement | Total ($\lambda$/turb/ano) | Razão Offshore / Onshore |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| **Generator** *(Fig. 11)* | Onshore | `0,091` | `0,030` | `0,002` | **`0,123`** | **~8,1× maior offshore** |
| **Generator** *(Fig. 11)* | Offshore | `0,538` | `0,356` | `0,105` | **`0,999`** | (~8× segundo os autores) |
| **Converter** *(Fig. 12)* | Onshore | `0,069` | `0,037` | `0,001` | **`0,107`** | **+40% (texto) / 1,68× (tabela)** |
| **Converter** *(Fig. 12)* | Offshore | `0,084` | `0,090` | `0,006` | **`0,180`** | Diferença menor que eletromecânicos |

* **Fatores explicativos quantificados (Seção 5.4):**
  * Vento médio maior offshore (`8,2 m/s` vs. `6,3 m/s` na Alemanha [19]) explica **+33%** na taxa de falha pela curva da Fig. 10;
  * Maior potência nominal das turbinas offshore explica **+27%** (extrapolando [20]);
  * Somados (**~60%**), esses dois fatores explicam bem o aumento no **conversor** (puramente elétrico), mas ficam muito aquém do salto de **~8× no gerador** — sugerindo fatores adicionais ligados a carregamento, acesso mais restrito para manutenção preventiva de qualidade e exposição de naceles hermeticamente seladas durante reparos no ambiente salino.
  * *(Nota de leitura crítica: na Seção 6 — Conclusão, p. 20, há um erro de revisão dos autores afirmando "higher failure rate onshore than they do offshore"; os dados numéricos da Seção 5.4 e das Figs. 11 e 12 demonstram inequivocamente o oposto: **offshore > onshore**).*

---

## 3. Tabelas de Tempo de Reparo (h), Custo de Material (€) e Técnicos Necessários por Subsistema

> **Definições importantes (Seções 5.5–5.7):**
> * **Tempo de reparo (Fig. 13):** horas efetivas que os técnicos passam **dentro da turbina** executando o reparo. **Não inclui** deslocamento, espera logística (*lead time*) nem janelas de inacessibilidade climática/marítima (ou seja, não é o *downtime* total).
> * **Custo de reparo (Fig. 14):** exclusivamente custo de **material (€)**, sem mão de obra nem perda de geração.
> * **Técnicos necessários (Fig. 15):** média de técnicos que registraram horas na WO. Um valor elevado (ex.: `17,2` ou `21,0`) indica uma equipe núcleo atuando em todo o reparo somada a técnicos de apoio que registram parcelas menores de tempo, e não necessariamente 20 pessoas simultâneas durante 100% da janela.

### 3.1 Consolidação Completa por Subsistema (Figs. 3, 13, 14 e 15)

| Subsistema / Componente | Minor Repair<br>*(Tempo \| Custo \| Téc.)* | Major Repair<br>*(Tempo \| Custo \| Téc.)* | Major Replacement<br>*(Tempo \| Custo \| Téc.)* | No Cost Data<br>*(Tempo \| Téc.)* | Impacto O&M / Observação |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Gearbox** | `8 h` \| `€125` \| `2,2` | `22 h` \| `€2.500` \| `3,2` | **`231 h`** \| **`€230.000`** \| **`17,2`** | `7 h` \| `2,2` | **Maior custo e principal driver de O&M** ($\lambda_{\text{MajRepl}} = 0,154$) |
| **Hub** | `10 h` \| `€160` \| `2,3` | `40 h` \| `€1.500` \| `4,2` | `298 h` \| `€95.000` \| `10,0` | `8 h` \| `2,4` | Maior tempo unitário (`298 h`), mas $\lambda_{\text{MajRepl}}$ baixo (`0,001`) |
| **Blades** | `9 h` \| `€170` \| `2,1` | `21 h` \| `€1.500` \| `3,3` | `288 h` \| `€90.000` \| `21,0` | `28 h` \| `2,6` | Maior equipe registrada (`21,0` téc.), $\lambda_{\text{MajRepl}}$ baixo (`0,001`) |
| **Transformer** | `7 h` \| `€95` \| `2,5` | **`26 h`** \| `€2.300` \| `3,4` | `1 h`* \| **`€70.000`** \| `1,0`* | `19 h` \| `2,8` | Alto custo de substituição (`€70.000`); *amostra mínima em Maj. Repl. |
| **Generator** | `7 h` \| `€160` \| `2,2` | `24 h` \| `€3.500` \| `2,7` | **`81 h`** \| **`€60.000`** \| **`7,9`** | `13 h` \| `2,4` | **2º maior driver crítico** ($\lambda_{\text{MajRepl}} = 0,095$; 30% Major Repair) |
| **Pitch / Hydraulic** | `9 h` \| `€210` \| `2,3` | **`19 h`** \| **`€1.900`** \| **`2,9`** | **`25 h`** \| **`€14.000`** \| **`4,0`** | `17 h` \| `2,8` | **1º em frequência total** (`13%` de todas as falhas) |
| **Contactor / CB / Relay** | `4 h` \| `€260` \| `2,2` | `19 h` \| `€2.300` \| `3,0` | `150 h` \| `€13.500` \| `8,3` | `5 h` \| `2,0` | Longo reparo quando exige troca pesada (`150 h`) |
| **Power Supply / Converter** | `7 h` \| `€240` \| `2,2` | `14 h` \| **`€5.300`** \| `2,3` | `57 h` \| **`€13.000`** \| `5,9` | `10 h` \| `2,7` | **Maior custo médio em Major Repair (`€5.300`)** — módulos IGBT |
| **Controls** | `8 h` \| `€200` \| `2,2` | `14 h` \| `€2.000` \| `3,1` | `12 h` \| `€13.000` \| `2,0` | `17 h` \| `3,2` | — |
| **Yaw System** | `5 h` \| `€140` \| `2,2` | `20 h` \| `€3.000` \| `2,6` | `49 h` \| `€12.500` \| `5,0` | `9 h` \| `2,4` | — |
| **Electrical Components** | `5 h` \| `€100` \| `2,2` | `14 h` \| `€2.000` \| `2,9` | `18 h` \| `€12.000` \| `3,5` | `7 h` \| `2,4` | — |
| **Other Components** | `5 h` \| `€110` \| `2,0` | `21 h` \| `€2.400` \| `3,2` | `36 h` \| `€10.000` \| `5,0` | `8 h` \| `2,3` | **2º em frequência total** (`12,2%`); escotilhas/portas/elevador |
| **Sensors** | `8 h` \| `€150` \| `2,3` | `6 h` \| `€2.500` \| `2,2` | `0 h` \| `€0` \| `0,0` | `8 h` \| `2,7` | Sem ocorrências de Major Replacement |
| **Safety** | `2 h` \| `€130` \| `2,0` | `7 h` \| `€2.400` \| `3,3` | `0 h` \| `€0` \| `0,0` | `2 h` \| `2,0` | Sem ocorrências de Major Replacement |
| **Pumps / Motors** | `4 h` \| `€330` \| `1,8` | `10 h` \| `€2.000` \| `2,5` | `0 h` \| `€0` \| `0,0` | `7 h` \| `2,7` | Sem ocorrências de Major Replacement |
| **Grease / Oil / Cooling Liq.** | `4 h` \| `€160` \| `1,9` | `18 h` \| `€2.000` \| `3,2` | `0 h` \| `€0` \| `0,0` | `3 h` \| `2,0` | Sem ocorrências de Major Replacement |
| **Heaters / Coolers** | `5 h` \| `€465` \| `2,3` | `14 h` \| `€1.300` \| `3,0` | `0 h` \| `€0` \| `0,0` | `5 h` \| `2,7` | Maior custo unitário em Minor Repair (`€465`) |
| **Service Items** | `5 h` \| `€80` \| `2,6` | `2 h` \| `€1.200` \| `1,4` | `0 h` \| `€0` \| `0,0` | `9 h` \| `2,3` | Sem ocorrências de Major Replacement |
| **Tower / Foundation** | `2 h` \| `€140` \| `2,2` | `7 h` \| `€1.100` \| `0,0` | `0 h` \| `€0` \| `0,0` | `6 h` \| `2,2` | Sem ocorrências de Major Replacement |

### 3.2 Referência de Embarcações (CTV/FSV/HLV) e Comparação com Modelos de Mercado (Tabelas 1 e 2)
A Seção 6 compara os dados empíricos de Carroll et al. (2016) com o *benchmark* de simulação O&M de **Dinwoodie et al. [21]** (baseado em conhecimento de especialistas de desenvolvedores/operadores, usando embarcações **CTV** — *Crew Transfer Vessel*, **FSV** — *Field Support Vessel* e **HLV** — *Heavy Lift Vessel*):

#### Tabela 1 — Parâmetros de Entrada de Referência da Literatura ([21])

| Parâmetro | Manual Reset | Minor Repair | Medium Repair | Major Repair | Major Replacement | Annual Service |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Tempo de Reparo** | `3 h` | `7,5 h` | `22 h` | `26 h` | `52 h` | `60 h` |
| **Técnicos Necessários** | `2` | `2` | `3` | `4` | `5` | `3` |
| **Tipo de Embarcação** | **CTV** | **CTV** | **CTV** | **FSV** | **HLV** | **CTV** |
| **Taxa de Falha ($\lambda$)** | `7,5` | `3` | `0,275` | `0,04` | `0,08` | `1` |
| **Custo de Reparo** | `£0` | `£1.000` | `£18.500` | `£73.500` | `£334.500` | `£18.500` |

#### Tabela 2 — Comparação Direta: Empírico Carroll (2016) vs. Dinwoodie et al. [21]
*(Na Tabela 2, "Medium Repair" e "Major Repair" de [21] foram combinados; custos em Euro convertidos à taxa **€1 = £0,77**).*

| Métrica | Minor Repair<br>*(Carroll vs. [21])* | Major Repair<br>*(Carroll vs. [21])* | Major Replacement<br>*(Carroll vs. [21])* |
| :--- | :---: | :---: | :---: |
| **$\lambda$ (/ Turbina / Ano)** | **`6,81`** vs. `3,00` | **`1,17`** vs. `0,31` | **`0,29`** vs. `0,08` |
| **Tempo de Reparo*** | **`6,67`** vs. `7,50` | **`17,64`** vs. `24,00` | **`116,19`** vs. `52,00` |
| **Técnicos Necessários** | **`2,61`** vs. `2,00` | **`3,44`** vs. `3,50` | **`9,14`** vs. `5,00` |
| **Custo de Reparo** | **`£140`** vs. `£1.000` | **`£1.726`** vs. `£46.000` | **`£40.906`** vs. `£334.500` |

*\*Nota metodológica sobre a Tabela 2 original: o cabeçalho da linha no PDF imprime "Repair Time (Days)", mas os valores da coluna [21] (`7,50`, `24,00` média ponderada/agrupada de `22 h`/`26 h`, e `52,00`) provêm diretamente das **horas** da Tabela 1, bem como os valores empíricos (`6,67 h`, `17,64 h`, `116,19 h`) refletem as horas da Fig. 13. Trata-se de erro tipográfico de unidade na legenda da Tabela 2 do PDF.*

**Por que os custos diferem tanto?**
* Carroll (2016) reporta **apenas custo de material** (isolado da logística);
* Os especialistas em [21] embutem custos de **embarcação/transporte (CTV/FSV/HLV), mão de obra, armazenagem** e referências de custo mais antigas [22] — o que explica £334.500 vs. £40.906 em *Major Replacement*. Além disso, os modelos de especialistas **subestimavam a frequência real de falhas** (~3,39/ano somando Minor+Major+Repl. vs. **8,27/ano** empíricos) e **subestimavam horas e técnicos** necessários para *Major Replacement* (`116,19 h` e `9,14` técnicos vs. `52 h` e `5` técnicos em [21]).

---

## 4. Lições Diretas para os FMEAs/SOPs (RAG Camada 3) e Estimativa de ROI na UI (Camada 4)

### 4.1 Ancoragem em FMEAs, SOPs e RAG (Camada 3 — `agent_rag`)
1. **Matriz de Criticidade Bidimensional (Frequência × Consequência):**
   * O RAG não deve ranquear prioridades apenas por contagem de alarmes/WOs: **Pitch/Hidráulico** (`13%`, óleo/válvulas/acumulador) e **Other Components** (`12,2%`, portas/escotilhas) dominam o volume de visitas, mas **Gearbox + Generator** geram **95% das grandes substituições**.
   * **Conversor / IGBT** deve receber peso específico elevado na classe *Major Repair* (`€5.300` médios — maior que o de Gearbox ou Gerador nessa faixa) e monitoramento via curva de mortalidade infantil/desgaste (Fig. 6).
2. **Dimensionamento Auditável de Ordens de Serviço (SOPs):**
   * Ao gerar planos de intervenção ou checklists de OS, o Copiloto pode pré-popular estimativas empíricas ancoradas na literatura:
     * *Gearbox Major Replacement:* `231 h` de trabalho na turbina, equipe total registrada de `17,2` técnicos (núcleo + apoio), logística pesada (`HLV` offshore / guindaste de grande porte onshore).
     * *Generator Major Replacement:* `81 h`, `7,9` técnicos; *Major Repair* de gerador (ex.: anéis coletores/rolamentos): `24 h`, `2,7` técnicos.
     * *Pitch/Hidráulico:* `9 h` (`2,3` téc.) para *Minor* até `19 h` (`2,9` téc.) para *Major Repair* (válvulas, acumuladores, bombas, descontaminação de óleo/sludge).
3. **Qualidade de Dados em WOs e Modos de Falha:**
   * A pesquisa precisou ler manualmente o *long text* das WOs para atribuir subsistemas e ainda assim `0,7` falhas/turbina/ano ficaram sem custo de material. Nos SOPs do Copiloto, exigir **taxonomia estruturada** (Subsistema → Modo de Falha como *slip ring*, *bearing*, *oil leak*, *valve*, *IGBT* → Material Consumido) elimina a cegueira de dados.
4. **Calibração Onshore vs. Offshore:**
   * Para parques com vento médio elevado ou infraestrutura offshore, aplicar a sensibilidade empírica observada (`slope 1,77` vs. `0,08` onshore; fator **~8×** para geradores e **~1,4×–1,7×** para conversores) ao calibrar intervalos de inspeção preditiva de anéis coletores, rolamentos e linha de graxa.

### 4.2 Estimativa de ROI e Valor Evitado na UI (Camada 4 — `ui`)
Para que os indicadores financeiros exibidos na UI do `wind-ops-copilot` sejam **auditáveis** e livres de números arbitrários, a interface deve separar explicitamente duas camadas de economia:

1. **Camada A — Custo Direto de Material Evitado (100% empírico da Fig. 14):**
   * **Prevenção de escalonamento em Gearbox** (detecção precoce via vibração/temperatura/óleo antes da falha catastrófica): transformar uma substituição completa (`€230.000`) em reparo menor/maior (`€125 – €2.500`) representa economia direta de material de **`€227.500 – €229.875` por evento evitado**.
   * **Prevenção de escalonamento em Gerador** (monitoramento de anéis coletores — `31,1%` das falhas — rolamentos e tubulação de graxa): evitar *Major Replacement* (`€60.000`) via intervenção *Minor/Major* (`€160 – €3.500`) preserva **`€56.500 – €59.840` em material por evento**.
   * **Diagnóstico assertivo de Conversor/IGBT e Pitch/Hidráulico:** evita visitas reincidentes por reinício manual frustrado ou troca cega de válvulas/acumuladores (`€1.900 – €5.300` em *Major Repair* vs. `€13.000 – €14.000` em *Major Replacement*).
2. **Camada B — Horas de Intervenção e Mobilização Evitadas (Figs. 13, 15 e Tabelas 1–2):**
   * Exibir na UI o delta de esforço técnico preservado:
     * **Gearbox:** `231 h` (`17,2` téc.) vs. `8–22 h` (`2,2–3,2` téc.) — economia de **~209–223 h de intervenção interna na turbina**, além de evitar mobilização de **HLV** (ou guindaste pesado) e perda de receita durante janelas climáticas.
     * **Generator:** `81 h` (`7,9` téc.) vs. `7–24 h` (`2,2–2,7` téc.) — economia de **~57–74 h de intervenção**.
   * *Boa prática de transparência na UI:* sempre rotular os valores em Euro da Fig. 14 como **"Custo de Material (Carroll et al., 2016)"**, distinguindo-os de estimativas totais com embarcação/guindaste e receita cessante (como o pacote completo de referência `£334.500` em [21]).

---

## 5. Mapa Estrutural do PDF Original

| Páginas | Seção / Conteúdo Principal | Elementos-Chave (Equações, Figuras e Tabelas) |
| :---: | :--- | :--- |
| **1** | Título, Autores, Afiliação, Resumo e Palavras-chave | Resumo executivo da amostra (~350 turbinas offshore europeias) e escopo |
| **2–3** | **1. Introduction** & **2. Offshore O&M Literature Review** | Impacto de ~30% da confiabilidade no CoE [1]; perfil da frota (2–4 MW, rotor 80–120 m, *geared* + indução, 3–10 anos); comparação com bases WindStats/LWK, WMEP, Suécia e ReliaWind |
| **4–5** | **3. Population Analysis** & **4.1 Failure Definition** | Distribuição de idade operacional (**Fig. 1**: 68% 3–5 anos, 32% > 5 anos; 1.768 turbinas-ano / ~15,5M h); definição de falha por visita não programada com consumo de material |
| **5–7** | **4.2 Failure rates & categories** & **4.3 Method** | **Eq. (1)** ($\lambda$ por turbina/ano); faixas ReliaWind (`<€1k`, `€1k–€10k`, `>€10k`); **Fig. 2** (fluxograma SQL/Excel de 6 passos) |
| **8–9** | **5.1 Subassembly failure rates & Pareto chart** | Taxa global (`8,3` falhas/turb/ano); **Fig. 3** (Pareto detalhado dos 19 subsistemas por categoria de custo; 95% de *Major Replacements* em Gearbox + Gerador) |
| **9–11** | **5.2 Overall failure per year of operation** | **Fig. 4** (anos 1–8 agregado + pico no ano 6), **Fig. 5** (Pitch/Hidráulico sem curva da banheira), **Fig. 6** (Conversor/Elétrico próximo à curva da banheira) |
| **11–12** | **5.3 Detailed analysis on top 3 failure modes** | **Fig. 7** (Pitch/Hidráulico: óleo 17%, válvulas 13,9%, acumulador 10,7%), **Fig. 8** (Other Components: porta/escotilha 24,6%), **Fig. 9** (Gerador: anéis coletores 31,1%, rolamentos 11,6%, tubulação de graxa 7,9%) |
| **12–15** | **5.4 Wind speed and onshore to offshore comparison** | **Fig. 10** (taxa de falha × velocidade do vento, slope `1,77`), **Fig. 11** (Gerador onshore `0,123` vs. offshore `0,999`), **Fig. 12** (Conversor onshore `0,107` vs. offshore `0,180`) |
| **15–16** | **5.5 Average repair times** & **5.6 Average repair costs** | **Fig. 13** (horas de reparo por subsistema/classe: Hub `298 h`, Blades `288 h`, Gearbox `231 h`), **Fig. 14** (custo de material €: Gearbox `€230k`, Hub `€95k`, Blades `€90k`, Transformer `€70k`, Generator `€60k`) |
| **17–18** | **5.7 Average number of technicians required** | **Fig. 15** (média de técnicos registrados por subsistema/classe: Blades `21,0`, Gearbox `17,2`, Hub `10,0`, Generator `7,9`) |
| **18–19** | **6. Comparison to input parameters currently used** | **Tabela 1** (parâmetros [21] com embarcações CTV/FSV/HLV) e **Tabela 2** (empírico Carroll vs. [21] com câmbio €1 = £0,77) |
| **19–21** | **6. Conclusion** & **Acknowledgement** | Síntese dos 5 achados centrais, trabalhos futuros e financiamento EPSRC `EP/G037728/1` |
| **21–24** | **References** (p. 21–23) e página final sem texto extraível (p. 24) | 22 referências bibliográficas (`[1]`–`[22]`) |
