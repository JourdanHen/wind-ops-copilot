import { useEffect, useState } from "react";
import {
  Activity,
  AlertTriangle,
  BarChart3,
  BookOpen,
  CheckCircle2,
  FastForward,
  Pause,
  Play,
  ShieldAlert,
  Wind,
  Wrench,
} from "lucide-react";
import { ArcanaBarChart } from "./components/ArcanaBarChart";
import { FmeaDrawer } from "./components/FmeaDrawer";
import { TelemetryCharts } from "./components/TelemetryCharts";
import type {
  BenchmarkResponse,
  ScenarioSummary,
  ScenarioTimelineResponse,
} from "./types";

const SEVERITY_BADGE: Record<string, string> = {
  CRITICAL: "bg-rose-100 text-rose-800 border-rose-200",
  HIGH: "bg-amber-100 text-amber-800 border-amber-200",
  MEDIUM: "bg-yellow-100 text-yellow-800 border-yellow-200",
  LOW: "bg-sky-100 text-sky-800 border-sky-200",
  NORMAL: "bg-emerald-100 text-emerald-800 border-emerald-200",
};

const ALARM_BADGE: Record<string, string> = {
  CONFIRMED_ALARM: "bg-rose-600 text-white",
  PRE_WARNING: "bg-amber-500 text-white",
  NORMAL: "bg-teal-600 text-white",
};

export function App() {
  const [scenarios, setScenarios] = useState<ScenarioSummary[]>([]);
  const [selectedEventId, setSelectedEventId] = useState<number>(0);
  const [timeline, setTimeline] = useState<ScenarioTimelineResponse | null>(null);
  const [benchmark, setBenchmark] = useState<BenchmarkResponse | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [cursorIndex, setCursorIndex] = useState<number>(0);
  const [playing, setPlaying] = useState<boolean>(false);
  const [speedMs, setSpeedMs] = useState<number>(120);
  const [drawerDoc, setDrawerDoc] = useState<{ docId: string; section: string } | null>(null);
  const [showBenchmark, setShowBenchmark] = useState<boolean>(false);

  useEffect(() => {
    Promise.all([
      fetch("/api/scenarios").then((r) => r.json()),
      fetch("/api/benchmark").then((r) => (r.ok ? r.json() : null)),
    ])
      .then(([scenData, benchData]) => {
        const list = (scenData?.scenarios ?? []) as ScenarioSummary[];
        setScenarios(list);
        if (benchData) setBenchmark(benchData as BenchmarkResponse);
        if (list.length > 0) setSelectedEventId(0);
      })
      .catch(() => {});
  }, []);

  useEffect(() => {
    let active = true;
    setLoading(true);
    setPlaying(false);
    fetch(`/api/scenarios/${selectedEventId}/timeline`)
      .then((r) => r.json())
      .then((data: ScenarioTimelineResponse) => {
        if (!active) return;
        setTimeline(data);
        setCursorIndex(Math.min(data.meta.pre_fault_index + 20, Math.max(0, data.points.length - 1)));
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [selectedEventId]);

  useEffect(() => {
    if (!playing || !timeline) return;
    const timer = window.setInterval(() => {
      setCursorIndex((prev) => {
        if (prev >= timeline.points.length - 1) {
          setPlaying(false);
          return prev;
        }
        return prev + 1;
      });
    }, speedMs);
    return () => window.clearInterval(timer);
  }, [playing, speedMs, timeline]);

  const currentPt = timeline?.points[Math.min(cursorIndex, (timeline?.points.length ?? 1) - 1)];
  const report = timeline?.report;
  const careScore = benchmark?.models?.autoencoder_rmse?.summary?.care_score ?? 0.6014;

  return (
    <div className="min-h-screen bg-[#F5F7FA] text-slate-900">
      {/* Header Clean Wind Energy */}
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-4 px-5 py-3.5">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-[#0F4C81] text-white shadow-xs">
              <Wind className="h-5 w-5" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h1 className="text-lg font-bold tracking-tight text-[#0F4C81]">
                  Wind Ops Copilot
                </h1>
                <span className="rounded-full bg-teal-50 px-2.5 py-0.5 text-xs font-semibold text-[#0D9488] border border-teal-200">
                  CARE v6 · WF-A
                </span>
              </div>
              <p className="text-xs text-slate-500">
                Autoencoder NBM + ARCANA + Gate ISA-18.2 + Agente O&amp;M (Hybrid RAG FMEA)
              </p>
            </div>
          </div>

          <div className="flex items-center gap-3">
            <button
              type="button"
              onClick={() => setShowBenchmark((v) => !v)}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-slate-50 px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-100"
            >
              <BarChart3 className="h-4 w-4 text-[#0F4C81]" />
              Benchmark CARE: {careScore.toFixed(4)}
            </button>
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-7xl space-y-5 px-5 py-5">
        {/* Seletor dos 5 Cenários Canônicos do Wind Farm A */}
        <section className="flex flex-wrap items-center gap-2">
          {scenarios.map((sc) => {
            const active = sc.event_id === selectedEventId;
            return (
              <button
                key={sc.event_id}
                type="button"
                onClick={() => setSelectedEventId(sc.event_id)}
                className={`rounded-xl border px-3.5 py-2 text-left transition ${
                  active
                    ? "border-[#0F4C81] bg-[#0F4C81] text-white shadow-xs"
                    : "border-slate-200 bg-white text-slate-700 hover:border-slate-300"
                }`}
              >
                <div className="flex items-center gap-2 text-xs font-semibold">
                  <span>{sc.subsystem_key.replace("_", " ")}</span>
                  <span
                    className={`rounded px-1.5 py-0.5 font-mono text-[10px] ${
                      active ? "bg-white/20 text-white" : "bg-slate-100 text-slate-600"
                    }`}
                  >
                    #{sc.event_id}
                  </span>
                </div>
                <div className={`text-[11px] ${active ? "text-sky-100" : "text-slate-500"}`}>
                  {sc.rds_pp_code} ·{" "}
                  {sc.avoided_replacement_eur > 0
                    ? `€ ${sc.avoided_replacement_eur.toLocaleString("pt-BR")}`
                    : "Operação Normal"}
                </div>
              </button>
            );
          })}
        </section>

        {/* Tabela Opcional do Benchmark Oficial CARE Score (22 eventos reais WF-A) */}
        {showBenchmark && benchmark && (
          <section className="rounded-xl border border-slate-200 bg-white p-4 shadow-xs">
            <div className="mb-3 flex items-center justify-between">
              <h2 className="text-sm font-semibold text-slate-900">
                Benchmark Oficial CARE Score — 22 Eventos Reais do Wind Farm A ({benchmark.dataset})
              </h2>
              <span className="text-xs text-slate-500">
                Fórmula oficial: (C + E + R + 2·A) / 5 · Criticality ≥ 72
              </span>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="border-b border-slate-200 text-slate-500">
                  <tr>
                    <th className="py-2 pr-3">Modelo NBM</th>
                    <th className="py-2 px-3 font-semibold text-[#0F4C81]">CARE Score</th>
                    <th className="py-2 px-3">Coverage (C)</th>
                    <th className="py-2 px-3">Accuracy (A, 2×)</th>
                    <th className="py-2 px-3">Reliability (R)</th>
                    <th className="py-2 px-3">Earliness (E)</th>
                    <th className="py-2 px-3">Detecções</th>
                    <th className="py-2 px-3">FP Normais</th>
                    <th className="py-2 pl-3">Antecedência Med.</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {Object.entries(benchmark.models).map(([name, m]) => (
                    <tr
                      key={name}
                      className={name === "autoencoder_rmse" ? "bg-teal-50/50 font-semibold" : ""}
                    >
                      <td className="py-2 pr-3 font-mono">{name}</td>
                      <td className="py-2 px-3 font-mono text-[#0F4C81]">
                        {m.summary.care_score.toFixed(4)}
                      </td>
                      <td className="py-2 px-3 font-mono">{m.summary.coverage.toFixed(3)}</td>
                      <td className="py-2 px-3 font-mono">{m.summary.accuracy.toFixed(3)}</td>
                      <td className="py-2 px-3 font-mono">{m.summary.reliability.toFixed(3)}</td>
                      <td className="py-2 px-3 font-mono">{m.summary.earliness.toFixed(3)}</td>
                      <td className="py-2 px-3 font-mono">{m.detected_anomalies}</td>
                      <td className="py-2 px-3 font-mono">{m.false_alarm_events}</td>
                      <td className="py-2 pl-3 font-mono">
                        {m.summary.median_lead_time_days !== null
                          ? `${m.summary.median_lead_time_days.toFixed(2)} d`
                          : "—"}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>
        )}

        {loading || !timeline || !currentPt || !report ? (
          <div className="rounded-xl border border-slate-200 bg-white p-10 text-center text-sm text-slate-500">
            Executando Autoencoder NBM, ARCANA e Copiloto O&amp;M para o Evento #{selectedEventId}...
          </div>
        ) : (
          <>
            {/* Barra de Controles de Replay + KPIs */}
            <section className="grid grid-cols-1 gap-3 lg:grid-cols-12">
              <div className="flex flex-wrap items-center gap-2 rounded-xl border border-slate-200 bg-white px-4 py-3 shadow-xs lg:col-span-5">
                <button
                  type="button"
                  onClick={() => setPlaying((p) => !p)}
                  className="inline-flex items-center gap-1.5 rounded-lg bg-[#0F4C81] px-3 py-1.5 text-xs font-semibold text-white hover:bg-[#0c3c66]"
                >
                  {playing ? <Pause className="h-3.5 w-3.5" /> : <Play className="h-3.5 w-3.5" />}
                  {playing ? "Pausar" : "Replay"}
                </button>
                <button
                  type="button"
                  onClick={() => {
                    setPlaying(false);
                    setCursorIndex(timeline.meta.pre_fault_index);
                  }}
                  className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-100"
                >
                  <FastForward className="h-3.5 w-3.5 text-[#0D9488]" />
                  Pré-Falha
                </button>
                <select
                  value={speedMs}
                  onChange={(e) => setSpeedMs(Number(e.target.value))}
                  className="rounded-lg border border-slate-200 bg-white px-2 py-1.5 text-xs text-slate-700"
                  aria-label="Velocidade de replay"
                >
                  <option value={240}>1x</option>
                  <option value={120}>5x</option>
                  <option value={40}>20x</option>
                </select>
                <span className="ml-auto font-mono text-[11px] text-slate-500">
                  {currentPt.timestamp.slice(0, 16).replace("T", " ")}
                </span>
              </div>

              <div className="grid grid-cols-3 gap-3 lg:col-span-7">
                <div className="rounded-xl border border-slate-200 bg-white px-4 py-2.5 shadow-xs">
                  <div className="text-[11px] font-medium text-slate-500">Criticality (10 min)</div>
                  <div className="mt-0.5 flex items-center justify-between">
                    <span className="font-mono text-xl font-bold text-[#0F4C81]">
                      {currentPt.criticality}
                    </span>
                    <span
                      className={`rounded-full px-2 py-0.5 text-[10px] font-bold ${
                        ALARM_BADGE[currentPt.alarm_state]
                      }`}
                    >
                      {currentPt.alarm_state}
                    </span>
                  </div>
                </div>

                <div className="rounded-xl border border-slate-200 bg-white px-4 py-2.5 shadow-xs">
                  <div className="text-[11px] font-medium text-slate-500">Score NBM / Limiar</div>
                  <div className="mt-0.5 font-mono text-lg font-bold text-slate-900">
                    {currentPt.anomaly_score.toFixed(2)}{" "}
                    <span className="text-xs font-normal text-slate-400">
                      / {timeline.thresholds.anomaly_score.toFixed(2)}
                    </span>
                  </div>
                </div>

                <div className="rounded-xl border border-slate-200 bg-white px-4 py-2.5 shadow-xs">
                  <div className="text-[11px] font-medium text-slate-500">Custo Evitado (Carroll)</div>
                  <div className="mt-0.5 font-mono text-lg font-bold text-[#0D9488]">
                    € {report.work_order.estimated_avoided_replacement_eur.toLocaleString("pt-BR")}
                  </div>
                </div>
              </div>
            </section>

            {/* Grid Principal: Gráficos à Esquerda (7 cols) + Copiloto O&M à Direita (5 cols) */}
            <section className="grid grid-cols-1 gap-5 lg:grid-cols-12">
              <div className="space-y-5 lg:col-span-7">
                <TelemetryCharts
                  timeline={timeline}
                  cursorIndex={cursorIndex}
                  onSelectIndex={(idx) => {
                    setPlaying(false);
                    setCursorIndex(idx);
                  }}
                />
                <ArcanaBarChart items={timeline.arcana_comparison} />
              </div>

              {/* Painel do Copiloto O&M + Ordem de Serviço + Citações FMEA */}
              <div className="space-y-4 lg:col-span-5">
                <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs space-y-4">
                  <div className="flex items-start justify-between gap-3">
                    <div>
                      <div className="flex items-center gap-2">
                        <Activity className="h-4 w-4 text-[#0F4C81]" />
                        <span className="text-xs font-semibold uppercase tracking-wider text-slate-500">
                          Laudo do Copiloto O&amp;M · {report.rds_pp_code}
                        </span>
                      </div>
                      <h2 className="mt-1 text-base font-bold text-slate-900">
                        {report.subsystem_name_pt}
                      </h2>
                    </div>
                    <span
                      className={`rounded-full border px-2.5 py-0.5 text-xs font-bold ${
                        SEVERITY_BADGE[report.severity]
                      }`}
                    >
                      {report.severity}
                    </span>
                  </div>

                  <p className="text-sm leading-relaxed text-slate-700">{report.root_cause_summary}</p>

                  {/* Travas de Segurança Obrigatórias */}
                  <div className="rounded-lg border border-rose-200 bg-rose-50/70 p-3.5 space-y-1.5">
                    <div className="flex items-center gap-1.5 text-xs font-bold text-rose-800">
                      <ShieldAlert className="h-4 w-4" />
                      Travas de Segurança &amp; LOTO Obrigatórias
                    </div>
                    {report.safety_interlocks.map((lock, idx) => (
                      <p key={idx} className="text-xs leading-relaxed text-rose-900">
                        {lock}
                      </p>
                    ))}
                  </div>

                  {/* Ordem de Serviço Estruturada */}
                  <div className="rounded-lg border border-slate-200 bg-slate-50 p-3.5 space-y-2.5">
                    <div className="flex items-center justify-between gap-2">
                      <div className="flex items-center gap-1.5 text-xs font-bold text-[#0F4C81]">
                        <Wrench className="h-4 w-4" />
                        {report.work_order.title}
                      </div>
                    </div>

                    <div className="grid grid-cols-3 gap-2 text-center text-xs">
                      <div className="rounded-md bg-white p-2 border border-slate-200">
                        <div className="text-[10px] text-slate-500">Janela SLA</div>
                        <div className="font-mono font-bold text-slate-800">
                          {report.work_order.priority_window_hours} h
                        </div>
                      </div>
                      <div className="rounded-md bg-white p-2 border border-slate-200">
                        <div className="text-[10px] text-slate-500">Equipe / Horas</div>
                        <div className="font-mono font-bold text-slate-800">
                          {report.work_order.recommended_crew_size} téc ·{" "}
                          {report.work_order.estimated_repair_hours} h
                        </div>
                      </div>
                      <div className="rounded-md bg-white p-2 border border-slate-200">
                        <div className="text-[10px] text-slate-500">Categoria</div>
                        <div className="font-mono font-bold text-[#0D9488]">
                          {report.work_order.maintenance_category.replace("_", " ")}
                        </div>
                      </div>
                    </div>

                    <ul className="space-y-1.5 pt-1 text-xs text-slate-700">
                      {report.work_order.inspection_checklist.map((step, idx) => (
                        <li key={idx} className="flex items-start gap-2">
                          <CheckCircle2 className="mt-0.5 h-3.5 w-3.5 shrink-0 text-[#0D9488]" />
                          <span>{step}</span>
                        </li>
                      ))}
                    </ul>
                  </div>

                  {/* Citações Clicáveis FMEA */}
                  <div>
                    <div className="mb-2 flex items-center gap-1.5 text-xs font-semibold text-slate-600">
                      <BookOpen className="h-3.5 w-3.5 text-[#0F4C81]" />
                      Citações Auditáveis (clique para abrir o FMEA literal)
                    </div>
                    <div className="flex flex-wrap gap-1.5">
                      {report.citations.map((cit) => (
                        <button
                          key={`${cit.doc_id}-${cit.section}`}
                          type="button"
                          onClick={() => setDrawerDoc({ docId: cit.doc_id, section: cit.section })}
                          className="inline-flex items-center gap-1 rounded-full border border-sky-200 bg-sky-50 px-2.5 py-1 font-mono text-[11px] font-semibold text-[#0F4C81] hover:bg-sky-100"
                        >
                          {cit.doc_id} {cit.section}
                        </button>
                      ))}
                    </div>
                  </div>

                  {/* Qualidade SCADA */}
                  <div className="flex items-center gap-2 border-t border-slate-100 pt-3 text-[11px] text-slate-500">
                    {timeline.scada_quality.is_telemetry_reliable ? (
                      <CheckCircle2 className="h-3.5 w-3.5 text-emerald-600" />
                    ) : (
                      <AlertTriangle className="h-3.5 w-3.5 text-amber-600" />
                    )}
                    <span>SCADA: {timeline.scada_quality.notes}</span>
                  </div>
                </div>
              </div>
            </section>
          </>
        )}
      </main>

      <FmeaDrawer
        docId={drawerDoc?.docId ?? null}
        highlightSection={drawerDoc?.section ?? null}
        onClose={() => setDrawerDoc(null)}
      />
    </div>
  );
}

export default App;
