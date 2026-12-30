import type { ScenarioTimelineResponse } from "../types";

interface Props {
  timeline: ScenarioTimelineResponse;
  cursorIndex: number;
  onSelectIndex: (index: number) => void;
}

const SENSOR_COLORS = ["#0F4C81", "#0D9488", "#64748B", "#6366F1"];

export function TelemetryCharts({ timeline, cursorIndex, onSelectIndex }: Props) {
  const { points, thresholds, telemetry_sensors } = timeline;
  const n = points.length;
  if (n < 2) return null;

  const width = 760;
  const hTop = 185;
  const hBot = 165;
  const pad = { l: 48, r: 16, t: 16, b: 26 };
  const plotW = width - pad.l - pad.r;

  const xOf = (i: number) => pad.l + (i / (n - 1)) * plotW;

  // Janela real do evento (event_start..event_end)
  const evStartIdx = points.findIndex((p) => p.in_event_window);
  let evEndIdx = -1;
  for (let i = n - 1; i >= 0; i--) {
    if (points[i].in_event_window) {
      evEndIdx = i;
      break;
    }
  }

  // Sensores térmicos (exclui power_30_avg da escala °C para não distorcer eixo Y)
  const thermalCols = Object.keys(telemetry_sensors).filter((c) => c !== "power_30_avg");
  const allThermalVals = thermalCols.flatMap((c) =>
    points.map((p) => p.sensors[c]).filter((v): v is number => v !== null && Number.isFinite(v)),
  );
  const tMin = allThermalVals.length ? Math.floor(Math.min(...allThermalVals) - 3) : 0;
  const tMax = allThermalVals.length ? Math.ceil(Math.max(...allThermalVals) + 3) : 100;
  const tSpan = Math.max(1, tMax - tMin);
  const yTemp = (v: number) => pad.t + (1 - (v - tMin) / tSpan) * (hTop - pad.t - pad.b);

  // Criticidade (eixo Y não-negativo com linhas 36 e 72 sempre visíveis)
  const maxCrit = Math.max(
    thresholds.confirmed_alarm_criticality + 18,
    ...points.map((p) => p.criticality),
  );
  const yCrit = (v: number) => pad.t + (1 - v / Math.max(1, maxCrit)) * (hBot - pad.t - pad.b);

  const buildPath = (vals: (number | null)[], yFn: (v: number) => number) => {
    let d = "";
    vals.forEach((v, i) => {
      if (v === null || !Number.isFinite(v)) return;
      d += `${d ? " L" : "M"} ${xOf(i).toFixed(1)} ${yFn(v).toFixed(1)}`;
    });
    return d;
  };

  const critPath = buildPath(
    points.map((p) => p.criticality),
    yCrit,
  );
  const cursorX = xOf(Math.min(cursorIndex, n - 1));

  const handleSvgClick = (e: React.MouseEvent<SVGSVGElement>) => {
    const rect = e.currentTarget.getBoundingClientRect();
    const relX = ((e.clientX - rect.left) / rect.width) * width;
    const ratio = Math.max(0, Math.min(1, (relX - pad.l) / plotW));
    onSelectIndex(Math.round(ratio * (n - 1)));
  };

  const fmtDate = (iso: string) => iso.slice(5, 16).replace("T", " ");

  return (
    <div className="space-y-4">
      {/* Gráfico 1: Sensores Térmicos SCADA */}
      <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-xs">
        <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
          <div>
            <h3 className="text-sm font-semibold text-slate-900">
              Telemetria SCADA Térmica (Médias de 10 min)
            </h3>
            <p className="text-xs text-slate-500">
              Clique na linha do tempo para inspecionar qualquer instante · Faixa sombreada = janela real do evento
            </p>
          </div>
          <div className="flex flex-wrap gap-3 text-xs">
            {thermalCols.map((col, idx) => (
              <span key={col} className="inline-flex items-center gap-1.5 text-slate-600">
                <span
                  className="h-2.5 w-2.5 rounded-full"
                  style={{ backgroundColor: SENSOR_COLORS[idx % SENSOR_COLORS.length] }}
                />
                <span className="font-mono text-[11px]">{col}</span>
              </span>
            ))}
          </div>
        </div>

        <svg
          viewBox={`0 0 ${width} ${hTop}`}
          className="w-full cursor-pointer select-none"
          onClick={handleSvgClick}
        >
          {evStartIdx >= 0 && evEndIdx >= evStartIdx && (
            <rect
              x={xOf(evStartIdx)}
              y={pad.t}
              width={Math.max(4, xOf(evEndIdx) - xOf(evStartIdx))}
              height={hTop - pad.t - pad.b}
              fill="#FEF3C7"
              opacity={0.55}
            />
          )}

          {[0, 0.5, 1].map((frac) => {
            const val = tMin + frac * tSpan;
            const y = yTemp(val);
            return (
              <g key={frac}>
                <line x1={pad.l} y1={y} x2={width - pad.r} y2={y} stroke="#E2E8F0" strokeDasharray="3 3" />
                <text x={pad.l - 6} y={y + 3} textAnchor="end" fontSize="10" fill="#64748B">
                  {val.toFixed(0)}°C
                </text>
              </g>
            );
          })}

          {thermalCols.map((col, idx) => (
            <path
              key={col}
              d={buildPath(
                points.map((p) => p.sensors[col] ?? null),
                yTemp,
              )}
              fill="none"
              stroke={SENSOR_COLORS[idx % SENSOR_COLORS.length]}
              strokeWidth={idx === 0 ? 2 : 1.4}
            />
          ))}

          <line x1={cursorX} y1={pad.t} x2={cursorX} y2={hTop - pad.b} stroke="#0F4C81" strokeWidth={1.5} strokeDasharray="4 2" />

          <text x={pad.l} y={hTop - 6} fontSize="10" fill="#64748B">
            {fmtDate(points[0].timestamp)}
          </text>
          <text x={width - pad.r} y={hTop - 6} textAnchor="end" fontSize="10" fill="#64748B">
            {fmtDate(points[n - 1].timestamp)}
          </text>
        </svg>
      </div>

      {/* Gráfico 2: Curva de Criticality + Gate ISA-18.2 */}
      <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-xs">
        <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
          <div>
            <h3 className="text-sm font-semibold text-slate-900">
              Curva de Criticality (Algoritmo 1 CARE) & Gate ISA-18.2
            </h3>
            <p className="text-xs text-slate-500">
              Pré-Alerta ≥ {thresholds.pre_warning_criticality} (6 h) · Alarme Confirmado ≥{" "}
              {thresholds.confirmed_alarm_criticality} (12 h) · Histerese &lt;{" "}
              {thresholds.clear_hysteresis_criticality}
            </p>
          </div>
          <div className="flex items-center gap-3 text-xs">
            <span className="inline-flex items-center gap-1 text-amber-700">
              <span className="h-0.5 w-4 bg-amber-500" /> Pré-Alerta (36)
            </span>
            <span className="inline-flex items-center gap-1 text-rose-700">
              <span className="h-0.5 w-4 bg-rose-600" /> Confirmado (72)
            </span>
          </div>
        </div>

        <svg
          viewBox={`0 0 ${width} ${hBot}`}
          className="w-full cursor-pointer select-none"
          onClick={handleSvgClick}
        >
          {evStartIdx >= 0 && evEndIdx >= evStartIdx && (
            <rect
              x={xOf(evStartIdx)}
              y={pad.t}
              width={Math.max(4, xOf(evEndIdx) - xOf(evStartIdx))}
              height={hBot - pad.t - pad.b}
              fill="#FEE2E2"
              opacity={0.45}
            />
          )}

          {[0, thresholds.pre_warning_criticality, thresholds.confirmed_alarm_criticality, maxCrit].map(
            (val) => {
              const y = yCrit(val);
              const stroke =
                val === thresholds.confirmed_alarm_criticality
                  ? "#DC2626"
                  : val === thresholds.pre_warning_criticality
                    ? "#D97706"
                    : "#E2E8F0";
              return (
                <g key={val}>
                  <line
                    x1={pad.l}
                    y1={y}
                    x2={width - pad.r}
                    y2={y}
                    stroke={stroke}
                    strokeWidth={val === 36 || val === 72 ? 1.2 : 1}
                    strokeDasharray={val === 0 ? undefined : "4 3"}
                  />
                  <text x={pad.l - 6} y={y + 3} textAnchor="end" fontSize="10" fill="#64748B">
                    {val}
                  </text>
                </g>
              );
            },
          )}

          <path d={critPath} fill="none" stroke="#0F4C81" strokeWidth={2.2} />
          <circle
            cx={cursorX}
            cy={yCrit(points[Math.min(cursorIndex, n - 1)].criticality)}
            r={4.5}
            fill="#0D9488"
            stroke="#FFFFFF"
            strokeWidth={1.5}
          />
          <line x1={cursorX} y1={pad.t} x2={cursorX} y2={hBot - pad.b} stroke="#0F4C81" strokeWidth={1.5} strokeDasharray="4 2" />

          <text x={pad.l} y={hBot - 6} fontSize="10" fill="#64748B">
            Step {points[0].step}
          </text>
          <text x={width - pad.r} y={hBot - 6} textAnchor="end" fontSize="10" fill="#64748B">
            Step {points[n - 1].step}
          </text>
        </svg>
      </div>
    </div>
  );
}
