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

O escopo do nosso MVP cobre **100% dos 22 eventos reais** do **Wind Farm A** (`12` falhas reais + `10` sequências normais de controle):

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
* **O fenômeno (`Evento 68`):** Conexões oxidadas/frouxas em barramentos ($I^2R$), degradação dielétrica ou obstrução da ventilação forçada da célula elevam as temperaturas das fases L1, L2 e L3 (`sensor_38_avg`, `sensor_39_avg`, `sensor_40_avg`) acima da resposta térmica normal à corrente trifásica.
* **Por que a trava do Copiloto é inegociável (`FMEA-04 §3.1`):** Exige sequência estrita de Alta Tensão (LOTO BT + MT `20–36 kV`, teste de ausência de tensão, **aterramento temporário trifásico** e EPI contra arco elétrico) antes da abertura da célula.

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

### Resultados Auditados nos 22 Eventos Reais do Wind Farm A (`models/care_benchmark_wfa.json`)

| Modelo NBM (`80% fit / 20% cal` cronológico) | **`CARE Score`** | Coverage ($\bar{C}$) | Accuracy ($\bar{A}$, 2x) | Reliability ($R$) | Earliness ($\bar{E}$) | Detecções | FP Normais | Antecedência Mediana |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`AutoencoderNBM (RMSE)`** | **`0,6014`** | `0,2909` | `0,9335` | `0,7500` | `0,0992` | `6/12` | `1/10` | **`5,85 dias`** |
| `AutoencoderNBM (Mahalanobis)` | `0,5981` | `0,2791` | `0,9326` | `0,7500` | `0,0962` | `6/12` | `1/10` | `5,88 dias` |
| `ConformalPCANBM` | `0,5623` | `0,2732` | `0,9451` | `0,5556` | `0,0927` | `4/12` | `2/10` | `6,24 dias` |
| `IsolationForestNBM` | `0,5318` | `0,2490` | `0,9630` | `0,4170` | `0,0680` | `2/12` | `1/10` | `4,80 dias` |

### Painel de Saúde da Frota (`FastAPI` + `React 19`, Tema Claro *Clean Wind Energy*)

![Painel de Saúde da Frota — Wind Ops Copilot](docs/assets/fleet_panel_generator_bearing.png)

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
| **Wind Farm B (Offshore Alemanha)** | Multi-subsistema | `15` eventos (`6` falhas / `9` normais) | `257` colunas (`Avg-only`) | Expansão (Fase 2) |
| **Wind Farm C (Offshore Alemanha)** | Multi-subsistema | `58` eventos (`27` falhas / `31` normais) | `957` colunas (`Avg-only`) | Expansão (Fase 3) |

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

Para adicionar novos subsistemas (`CONVERTER_COOLING`) ou ativar os parques offshore **Wind Farm B / C** sem alterar código, consulte [`docs/EXPANSION_GUIDE.md`](docs/EXPANSION_GUIDE.md).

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
