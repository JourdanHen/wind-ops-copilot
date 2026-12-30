import { useEffect, useState } from "react";
import {
  Activity,
  AlertTriangle,
  BarChart3,
  BookOpen,
  CheckCircle2,
  Clock,
  Crosshair,
  FastForward,
  Pause,
  Play,
  ShieldAlert,
  Wind,
  Wrench,
  Zap,
} from "lucide-react";
import { ArcanaBarChart } from "./components/ArcanaBarChart";
import { FmeaDrawer } from "./components/FmeaDrawer";
import { TelemetryCharts } from "./components/TelemetryCharts";
import type {
  BenchmarkResponse,
  FarmInfo,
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

const FLEET_STATUS_PILL: Record<string, { label: string; cls: string }> = {
  CONFIRMED_ALARM: {
    label: "ALARME CONFIRMADO",
    cls: "bg-rose-100 text-rose-800 border-rose-200",
  },
  SUB_THRESHOLD: {
    label: "PICO SUB-LIMIAR (<12h)",
    cls: "bg-amber-100 text-amber-800 border-amber-200",
  },
  NORMAL: {
    label: "SAUDÁVEL",
    cls: "bg-emerald-100 text-emerald-800 border-emerald-200",
  },
};

function summarizeClause(text: string, maxLen = 175): string {
  if (text.length <= maxLen) return text;
  const cut = text.slice(0, maxLen);
  const lastSpace = cut.lastIndexOf(" ");
  return `${cut.slice(0, lastSpace > 80 ? lastSpace : maxLen)}…`;
}

export function App() {
  const [farms, setFarms] = useState<FarmInfo[]>([]);
  const [selectedFarm, setSelectedFarm] = useState<string>("A");
  const [hasFarmData, setHasFarmData] = useState<boolean>(true);
  const [scenarios, setScenarios] = useState<ScenarioSummary[]>([]);
  const [selectedEventId, setSelectedEventId] = useState<number | null>(10);
  const [timeline, setTimeline] = useState<ScenarioTimelineResponse | null>(null);
  const [benchmark, setBenchmark] = useState<BenchmarkResponse | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [cursorIndex, setCursorIndex] = useState<number>(0);
  const [playing, setPlaying] = useState<boolean>(false);
  const [speedMs, setSpeedMs] = useState<number>(120);
  const [drawerDoc, setDrawerDoc] = useState<{ docId: string; section: string } | null>(null);
  const [showBenchmark, setShowBenchmark] = useState<boolean>(false);
  const [statusFilter, setStatusFilter] = useState<"ALL" | "CONFIRMED_ALARM" | "SUB_THRESHOLD" | "NORMAL">("ALL");

  useEffect(() => {
    fetch("/api/farms")
      .then((r) => r.json())
      .then((data) => setFarms((data?.farms ?? []) as FarmInfo[]))
      .catch(() => {});
  }, []);

  useEffect(() => {
    let active = true;
    setLoading(true);
    setPlaying(false);
    setTimeline(null);
    setShowBenchmark(false);
    setStatusFilter("ALL");
    Promise.all([
      fetch(`/api/scenarios?wind_farm=${encodeURIComponent(selectedFarm)}`).then((r) => r.json()),
      fetch(`/api/benchmark?wind_farm=${encodeURIComponent(selectedFarm)}`).then((r) =>
        r.ok ? r.json() : null,
      ),
    ])
      .then(([scenData, benchData]) => {
        if (!active) return;
        const list = (scenData?.scenarios ?? []) as ScenarioSummary[];
        const dataOk = Boolean(scenData?.has_local_data) && list.length > 0;
        setHasFarmData(dataOk);
        setScenarios(list);
        setBenchmark(benchData ? (benchData as BenchmarkResponse) : null);
        if (dataOk) {
          setSelectedEventId(list[0].event_id);
        } else {
          setSelectedEventId(null);
          setLoading(false);
        }
      })
      .catch(() => {
        if (active) {
          setHasFarmData(false);
          setScenarios([]);
          setSelectedEventId(null);
          setLoading(false);
        }
      });
    return () => {
      active = false;
    };
  }, [selectedFarm]);

  useEffect(() => {
    if (selectedEventId === null || !hasFarmData) return;
    let active = true;
    setLoading(true);
    setPlaying(false);
    fetch(
      `/api/scenarios/${selectedEventId}/timeline?wind_farm=${encodeURIComponent(selectedFarm)}`,
    )
      .then((r) => (r.ok ? r.json() : null))
      .then((data: ScenarioTimelineResponse | null) => {
        if (!active || !data) return;
        setTimeline(data);
        setCursorIndex(Math.min(data.meta.decision_index, Math.max(0, data.points.length - 1)));
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [selectedEventId, selectedFarm, hasFarmData]);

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
  const activeFarmInfo = farms.find((f) => f.farm_id === selectedFarm);
  const careScore = benchmark?.models?.autoencoder_rmse?.summary?.care_score ?? null;
  const filteredScenarios =
    statusFilter === "ALL"
      ? scenarios
      : scenarios.filter((s) => s.fleet_status === statusFilter);
  const isLargeFleet = scenarios.length > 6;
  const gridColsClass = isLargeFleet
    ? "grid-cols-2 sm:grid-cols-3 md:grid-cols-5 lg:grid-cols-6"
    : "grid-cols-1 sm:grid-cols-2 lg:grid-cols-5";

  const confirmedCount = scenarios.filter((s) => s.fleet_status === "CONFIRMED_ALARM").length;
  const subThresholdCount = scenarios.filter((s) => s.fleet_status === "SUB_THRESHOLD").length;
  const normalCount = scenarios.filter((s) => s.fleet_status === "NORMAL").length;
  const totalProtectedEur = scenarios
    .filter((s) => s.fleet_status === "CONFIRMED_ALARM")
    .reduce((acc, s) => acc + s.avoided_replacement_eur, 0);

  const primaryCol = timeline?.meta.primary_thermal_sensor ?? "";
  const obsPrimaryTemp = currentPt && primaryCol ? (currentPt.sensors[primaryCol] ?? null) : null;
  const expPrimaryTemp = currentPt?.expected_primary_temp ?? null;
  const tempDeltaNbm =
    obsPrimaryTemp !== null && expPrimaryTemp !== null ? obsPrimaryTemp - expPrimaryTemp : null;

  return (
    <div className="min-h-screen bg-[#F5F7FA] text-slate-900">
      {/* Cabeçalho Sala de Controle */}
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-4 px-5 py-3.5">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-[#0F4C81] text-white shadow-xs">
              <Wind className="h-5 w-5" />
            </div>
            <div>
              <div className="flex flex-wrap items-center gap-2">
                <h1 className="text-lg font-bold tracking-tight text-[#0F4C81]">
                  Wind Ops Copilot — Sala de Controle do Parque Eólico {selectedFarm}
                </h1>
                <span className="rounded-full border border-teal-200 bg-teal-50 px-2.5 py-0.5 text-xs font-semibold text-[#0D9488]">
                  {activeFarmInfo
                    ? `${activeFarmInfo.turbines_count} Aerogeradores · ${
                        activeFarmInfo.environment === "offshore" ? "Offshore" : "Onshore"
                      }`
                    : "CARE v6"}
                </span>
              </div>
              <p className="text-xs text-slate-500">
                Autoencoder NBM (1 ano histórico) + ARCANA Físico + Gate ISA-18.2 + Copiloto O&amp;M (Hybrid RAG FMEA)
              </p>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2.5 text-xs">
            {farms.length > 0 && (
              <div className="inline-flex rounded-lg border border-slate-200 bg-slate-100 p-0.5">
                {farms.map((f) => {
                  const isActive = f.farm_id === selectedFarm;
                  return (
                    <button
                      key={f.farm_id}
                      type="button"
                      onClick={() => {
                        if (f.farm_id !== selectedFarm) {
                          setSelectedEventId(null);
                          setTimeline(null);
                          setSelectedFarm(f.farm_id);
                        }
                      }}
                      className={`inline-flex items-center gap-1.5 rounded-md px-2.5 py-1 text-xs font-semibold transition ${
                        isActive
                          ? "bg-[#0F4C81] text-white shadow-xs"
                          : "text-slate-600 hover:text-slate-900"
                      }`}
                    >
                      <span
                        className={`h-1.5 w-1.5 rounded-full ${
                          f.has_local_data ? "bg-emerald-400" : "bg-amber-400"
                        }`}
                      />
                      Parque {f.farm_id}
                    </button>
                  );
                })}
              </div>
            )}
            {hasFarmData && (
              <>
                <span className="rounded-lg border border-rose-200 bg-rose-50 px-2.5 py-1 font-semibold text-rose-800">
                  {confirmedCount} {confirmedCount === 1 ? "Alarme" : "Alarmes"} ≥12h (€{" "}
                  {totalProtectedEur.toLocaleString("pt-BR")} protegidos)
                </span>
                <span className="rounded-lg border border-amber-200 bg-amber-50 px-2.5 py-1 font-semibold text-amber-800">
                  {subThresholdCount} Sub-Limiar
                </span>
                <span className="rounded-lg border border-emerald-200 bg-emerald-50 px-2.5 py-1 font-semibold text-emerald-800">
                  {normalCount} {normalCount === 1 ? "Saudável" : "Saudáveis"}
                </span>
              </>
            )}
            {careScore !== null && (
              <button
                type="button"
                onClick={() => setShowBenchmark((v) => !v)}
                className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-slate-50 px-3 py-1.5 font-semibold text-slate-700 hover:bg-slate-100"
              >
                <BarChart3 className="h-4 w-4 text-[#0F4C81]" />
                CARE Score NBM ({activeFarmInfo?.datasets_count ?? 22} Ev.): {careScore.toFixed(4)}
              </button>
            )}
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-7xl space-y-5 px-5 py-5">
        {/* Empty State quando o parque selecionado ainda não possui CSVs baixados localmente */}
        {!hasFarmData ? (
          <section className="rounded-xl border border-amber-200 bg-white p-8 text-center shadow-xs space-y-3">
            <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-full bg-amber-50 text-amber-700">
              <AlertTriangle className="h-6 w-6" />
            </div>
            <h2 className="text-base font-bold text-slate-900">
              Parque Eólico {selectedFarm} ({activeFarmInfo?.name ?? "Offshore"}) pronto no catálogo — dados locais pendentes
            </h2>
            <p className="mx-auto max-w-2xl text-xs leading-relaxed text-slate-600">
              O backend e o painel já suportam o <strong>Wind Farm {selectedFarm}</strong>{" "}
              ({activeFarmInfo?.datasets_count ?? 15} eventos, {activeFarmInfo?.total_columns ?? 257} colunas,{" "}
              <code>prefer_avg_statistics_only=true</code>). Para carregar os CSVs reais do CARE to Compare v6
              (Zenodo 15846963), execute:
            </p>
            <div className="mx-auto max-w-xl rounded-lg border border-slate-200 bg-slate-50 px-4 py-2.5 font-mono text-xs text-[#0F4C81]">
              python scripts/download_care_v6.py --all-farms
            </div>
          </section>
        ) : (
        <>
        {/* Nível 1: Mapa de Saúde da Frota */}
        <section className="space-y-2.5">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h2 className="text-xs font-bold uppercase tracking-wider text-slate-600">
                Visão Completa da Frota — Parque {selectedFarm} ({scenarios.length} Aerogeradores Reais)
              </h2>
              <p className="text-[11px] text-slate-500">
                1 card por turbina física · ordenado por severidade ISA-18.2 e criticidade (clique para abrir o diagnóstico)
              </p>
            </div>

            <div className="inline-flex flex-wrap items-center gap-1 rounded-lg border border-slate-200 bg-white p-1 text-[11px] shadow-xs">
              {(
                [
                  { key: "ALL", label: `Todas (${scenarios.length})`, activeCls: "bg-[#0F4C81] text-white" },
                  { key: "CONFIRMED_ALARM", label: `Alarmes (${confirmedCount})`, activeCls: "bg-rose-600 text-white" },
                  { key: "SUB_THRESHOLD", label: `Sub-Limiar (${subThresholdCount})`, activeCls: "bg-amber-500 text-white" },
                  { key: "NORMAL", label: `Saudáveis (${normalCount})`, activeCls: "bg-emerald-600 text-white" },
                ] as const
              ).map((tab) => (
                <button
                  key={tab.key}
                  type="button"
                  onClick={() => setStatusFilter(tab.key)}
                  className={`rounded-md px-2.5 py-1 font-semibold transition ${
                    statusFilter === tab.key
                      ? tab.activeCls
                      : "text-slate-600 hover:bg-slate-100"
                  }`}
                >
                  {tab.label}
                </button>
              ))}
            </div>
          </div>

          <div
            className={`grid gap-2.5 ${gridColsClass} ${
              isLargeFleet ? "max-h-[260px] overflow-y-auto pr-1 pb-1" : ""
            }`}
          >
            {filteredScenarios.map((sc) => {
              const active = sc.event_id === selectedEventId;
              const pill = FLEET_STATUS_PILL[sc.fleet_status] ?? FLEET_STATUS_PILL.NORMAL;
              const statusBorder =
                sc.fleet_status === "CONFIRMED_ALARM"
                  ? "border-l-4 border-l-rose-500"
                  : sc.fleet_status === "SUB_THRESHOLD"
                    ? "border-l-4 border-l-amber-400"
                    : "border-l-4 border-l-emerald-500";
              const shortTitle = sc.subsystem_name_pt.split("(")[0].trim();
              return (
                <button
                  key={`${sc.turbine_code}-${sc.event_id}`}
                  type="button"
                  onClick={() => setSelectedEventId(sc.event_id)}
                  className={`flex flex-col justify-between rounded-xl border text-left transition ${
                    isLargeFleet ? "p-2.5" : "p-3.5"
                  } ${
                    active
                      ? "border-[#0F4C81] bg-[#0F4C81] text-white shadow-md ring-2 ring-[#0F4C81]/20"
                      : `border-slate-200 bg-white text-slate-800 hover:border-slate-300 shadow-xs ${statusBorder}`
                  }`}
                >
                  <div className="space-y-1">
                    <div className="flex items-center justify-between gap-1">
                      <span className="font-mono text-xs font-bold">{sc.turbine_code}</span>
                      <span
                        className={`rounded-full border px-1.5 py-0.5 text-[9px] font-bold ${
                          active ? "border-white/30 bg-white/15 text-white" : pill.cls
                        }`}
                      >
                        {sc.fleet_status === "CONFIRMED_ALARM"
                          ? isLargeFleet
                            ? "ALARME"
                            : pill.label
                          : sc.fleet_status === "SUB_THRESHOLD"
                            ? "SUB-72"
                            : "OK"}
                      </span>
                    </div>

                    <div
                      className={`text-xs font-semibold leading-snug line-clamp-1 ${
                        active ? "text-white" : "text-slate-900"
                      }`}
                      title={sc.subsystem_name_pt}
                    >
                      {shortTitle}
                    </div>
                    <div className={`font-mono text-[10px] ${active ? "text-sky-100" : "text-slate-500"}`}>
                      {sc.rds_pp_code} · Ev #{sc.event_id} · Crit {sc.benchmark_max_criticality}
                    </div>
                  </div>

                  <div className={`mt-2 border-t pt-1.5 text-[10px] ${active ? "border-white/20" : "border-slate-100"}`}>
                    <div className="flex items-center justify-between font-semibold">
                      <span>
                        {sc.lead_time_days !== null
                          ? `⏱ ${sc.lead_time_days.toFixed(1)}d`
                          : sc.fleet_status === "SUB_THRESHOLD"
                            ? "⚡ Sub-72"
                            : "✓ Nominal"}
                      </span>
                      <span className="font-mono">
                        {sc.avoided_replacement_eur > 0
                          ? `€ ${(sc.avoided_replacement_eur / 1000).toFixed(0)}k`
                          : "100%"}
                      </span>
                    </div>
                  </div>
                </button>
              );
            })}
          </div>
        </section>

        {/* Tabela Colapsável do Benchmark Oficial CARE Score */}
        {showBenchmark && benchmark && (
          <section className="rounded-xl border border-slate-200 bg-white p-4 shadow-xs">
            <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
              <h2 className="text-sm font-semibold text-slate-900">
                Benchmark Oficial CARE Score — Todos os {activeFarmInfo?.datasets_count ?? 22} Eventos Reais do Parque {selectedFarm} ({benchmark.dataset})
              </h2>
              <span className="text-xs text-slate-500">
                Fórmula Fraunhofer IEE: (C + E + R + 2·A) / 5 · Criticality ≥ 72 · ignore_normal_index=
                {activeFarmInfo?.ignore_normal_index_in_eval ? "True" : "False"}
                {activeFarmInfo?.prefer_avg_statistics_only ? " · Canais Avg-only" : ""}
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
            Ajustando Autoencoder NBM (~1 ano histórico saudável) e diagnóstico ARCANA para o Evento #{selectedEventId}...
          </div>
        ) : (
          <>
            {/* Barra de Controles de Replay + KPIs Sincronizados */}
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
                    setCursorIndex(timeline.meta.decision_index);
                  }}
                  className="inline-flex items-center gap-1.5 rounded-lg border border-rose-200 bg-rose-50 px-2.5 py-1.5 text-xs font-semibold text-rose-800 hover:bg-rose-100"
                >
                  <Crosshair className="h-3.5 w-3.5" />
                  {timeline.meta.first_confirmed_timestamp ? "Disparo (Crit ≥72)" : "Pico Evento"}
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
                  Início Janela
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
                <span className="ml-auto font-mono text-[11px] font-medium text-slate-600">
                  {currentPt.timestamp.slice(0, 16).replace("T", " ")}
                </span>
              </div>

              <div className="grid grid-cols-1 gap-3 sm:grid-cols-3 lg:col-span-7">
                <div className="rounded-xl border border-slate-200 bg-white px-4 py-2.5 shadow-xs">
                  <div className="text-[11px] font-medium text-slate-500">
                    Criticality no Cursor (Pico: {timeline.meta.max_criticality})
                  </div>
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
                  <div className="text-[11px] font-medium text-slate-500">
                    Obs vs. Esperado NBM ({primaryCol})
                  </div>
                  <div className="mt-0.5 flex items-baseline justify-between gap-1">
                    <span className="font-mono text-base font-bold text-slate-900">
                      {obsPrimaryTemp !== null ? `${obsPrimaryTemp.toFixed(1)}°C` : "—"}{" "}
                      <span className="text-xs font-normal text-slate-400">
                        / {expPrimaryTemp !== null ? `${expPrimaryTemp.toFixed(1)}°C` : "—"}
                      </span>
                    </span>
                    {tempDeltaNbm !== null && (
                      <span
                        className={`font-mono text-xs font-semibold ${
                          Math.abs(tempDeltaNbm) >= 5 ? "text-rose-600" : "text-[#0D9488]"
                        }`}
                      >
                        {tempDeltaNbm >= 0 ? "+" : ""}
                        {tempDeltaNbm.toFixed(1)}°C
                      </span>
                    )}
                  </div>
                </div>

                <div className="rounded-xl border border-slate-200 bg-white px-4 py-2.5 shadow-xs">
                  <div className="text-[11px] font-medium text-slate-500">
                    Antecedência &amp; Treino NBM
                  </div>
                  <div className="mt-0.5 flex items-baseline justify-between">
                    <span className="inline-flex items-center gap-1 font-mono text-base font-bold text-[#0D9488]">
                      <Clock className="h-3.5 w-3.5" />
                      {timeline.meta.lead_time_days !== null
                        ? `+${timeline.meta.lead_time_days.toFixed(1)} dias`
                        : timeline.meta.event_label === "normal"
                          ? "0 FP"
                          : "Sub-72"}
                    </span>
                    <span className="text-[11px] text-slate-500">
                      {(timeline.meta.train_rows_used / 1000).toFixed(1)}k pts
                    </span>
                  </div>
                </div>
              </div>
            </section>

            {/* Nível 2: Drill-Down Técnico da Turbina Selecionada */}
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
                <ArcanaBarChart
                  items={timeline.arcana_comparison}
                  isNormalScenario={
                    timeline.meta.event_label === "normal" && report.subsystem_key === "NORMAL"
                  }
                  turbineCode={timeline.meta.turbine_code}
                />
              </div>

              {/* Painel de Decisão Sala de Controle + Ordem de Serviço O&M */}
              <div className="space-y-4 lg:col-span-5">
                <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs space-y-4">
                  {/* Cabeçalho da Turbina & Subsistema */}
                  <div className="flex items-start justify-between gap-3">
                    <div>
                      <div className="flex items-center gap-2">
                        <Activity className="h-4 w-4 text-[#0F4C81]" />
                        <span className="text-xs font-semibold uppercase tracking-wider text-slate-500">
                          {timeline.meta.turbine_code} · RDS-PP {report.rds_pp_code}
                        </span>
                      </div>
                      <h2 className="mt-1 text-base font-bold text-slate-900">
                        {report.subsystem_name_pt}
                      </h2>
                      {timeline.meta.event_description && (
                        <p className="mt-0.5 text-[11px] font-medium text-slate-500">
                          Logbook O&amp;M: {timeline.meta.event_description}
                        </p>
                      )}
                    </div>
                    <span
                      className={`rounded-full border px-2.5 py-0.5 text-xs font-bold ${
                        SEVERITY_BADGE[report.severity]
                      }`}
                    >
                      {report.severity}
                    </span>
                  </div>

                  {/* Decisão Operacional Imediata (leitura em 2 segundos) */}
                  <div className="rounded-lg border border-sky-200 bg-sky-50/80 p-3.5 space-y-1">
                    <div className="flex items-center gap-1.5 text-xs font-bold text-[#0F4C81]">
                      <Zap className="h-4 w-4" />
                      Decisão Recomendada na Sala de Controle
                    </div>
                    <p className="text-xs font-semibold text-slate-900">
                      {timeline.meta.scada_decision}
                    </p>
                    <p className="text-[11px] text-slate-600">{timeline.meta.decision_rationale}</p>
                  </div>

                  {/* Síntese Diagnóstica */}
                  <p className="text-xs leading-relaxed text-slate-700">{report.root_cause_summary}</p>

                  {/* Travas de Segurança Obrigatórias */}
                  <div className="rounded-lg border border-rose-200 bg-rose-50/70 p-3.5 space-y-1.5">
                    <div className="flex items-center gap-1.5 text-xs font-bold text-rose-800">
                      <ShieldAlert className="h-4 w-4" />
                      Trava Crítica de Segurança / LOTO
                    </div>
                    {report.safety_interlocks.map((lock, idx) => (
                      <p key={idx} className="text-xs leading-relaxed text-rose-900">
                        {summarizeClause(lock, 240)}
                      </p>
                    ))}
                  </div>

                  {/* Ordem de Serviço Enxuta */}
                  <div className="rounded-lg border border-slate-200 bg-slate-50 p-3.5 space-y-2.5">
                    <div className="flex items-center gap-1.5 text-xs font-bold text-[#0F4C81]">
                      <Wrench className="h-4 w-4 shrink-0" />
                      <span>{report.work_order.title}</span>
                    </div>

                    <div className="grid grid-cols-3 gap-2 text-center text-xs">
                      <div className="rounded-md border border-slate-200 bg-white p-2">
                        <div className="text-[10px] text-slate-500">Janela SLA</div>
                        <div className="font-mono font-bold text-slate-800">
                          {report.work_order.priority_window_hours} h
                        </div>
                      </div>
                      <div className="rounded-md border border-slate-200 bg-white p-2">
                        <div className="text-[10px] text-slate-500">Equipe / Horas</div>
                        <div className="font-mono font-bold text-slate-800">
                          {report.work_order.recommended_crew_size} téc ·{" "}
                          {report.work_order.estimated_repair_hours} h
                        </div>
                      </div>
                      <div className="rounded-md border border-slate-200 bg-white p-2">
                        <div className="text-[10px] text-slate-500">Custo Evitado</div>
                        <div className="font-mono font-bold text-[#0D9488]">
                          € {report.work_order.estimated_avoided_replacement_eur.toLocaleString("pt-BR")}
                        </div>
                      </div>
                    </div>

                    <ul className="space-y-1.5 pt-1 text-xs text-slate-700">
                      {report.work_order.inspection_checklist.map((step, idx) => (
                        <li key={idx} className="flex items-start gap-2">
                          <CheckCircle2 className="mt-0.5 h-3.5 w-3.5 shrink-0 text-[#0D9488]" />
                          <span>{summarizeClause(step, 155)}</span>
                        </li>
                      ))}
                    </ul>
                  </div>

                  {/* Citações Clicáveis FMEA */}
                  <div>
                    <div className="mb-2 flex items-center gap-1.5 text-xs font-semibold text-slate-600">
                      <BookOpen className="h-3.5 w-3.5 text-[#0F4C81]" />
                      Auditoria FMEA Literal (clique para ler a cláusula completa)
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

                  {/* Governança SCADA */}
                  <div className="flex items-center gap-2 border-t border-slate-100 pt-3 text-[11px] text-slate-500">
                    {timeline.scada_quality.is_telemetry_reliable ? (
                      <CheckCircle2 className="h-3.5 w-3.5 text-emerald-600" />
                    ) : (
                      <AlertTriangle className="h-3.5 w-3.5 text-amber-600" />
                    )}
                    <span>Governança SCADA: {timeline.scada_quality.notes}</span>
                  </div>
                </div>
              </div>
            </section>
          </>
        )}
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
