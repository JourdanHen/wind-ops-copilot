import type { ScenarioTimelineResponse } from "../types";

interface Props {
  timeline: ScenarioTimelineResponse;
  cursorIndex: number;
  onSelectIndex: (index: number) => void;
}

const AUX_COLORS = ["#6366F1", "#94A3B8"];

export function TelemetryCharts({ timeline, cursorIndex, onSelectIndex }: Props) {
  const { points, thresholds, telemetry_sensors, meta } = timeline;
  const n = points.length;
  if (n < 2) return null;

  const width = 760;
  const hTop = 195;
  const hBot = 170;
  const pad = { l: 48, r: 16, t: 18, b: 26 };
  const plotW = width - pad.l - pad.r;

  const xOf = (i: number) => pad.l + (i / (n - 1)) * plotW;

  const evStartIdx = points.findIndex((p) => p.in_event_window);
  let evEndIdx = -1;
  for (let i = n - 1; i >= 0; i--) {
    if (points[i].in_event_window) {
      evEndIdx = i;
      break;
    }
  }

  const primaryCol = meta.primary_thermal_sensor;
  const auxCols = Object.keys(telemetry_sensors).filter((c) => c !== primaryCol);

  const obsThermalVals = Object.keys(telemetry_sensors).flatMap((c) =>
    points.map((p) => p.sensors[c]).filter((v): v is number => v !== null && Number.isFinite(v)),
  );
  const obsMin = obsThermalVals.length ? Math.min(...obsThermalVals) : 0;
  const obsMax = obsThermalVals.length ? Math.max(...obsThermalVals) : 100;
  const clampedExpectedVals = points
    .map((p) => p.expected_primary_temp)
    .filter((v): v is number => v !== null && Number.isFinite(v))
    .map((v) => Math.max(obsMin - 12, Math.min(obsMax + 12, v)));
  const allThermalVals = [...obsThermalVals, ...clampedExpectedVals];

  const tMin = allThermalVals.length ? Math.floor(Math.min(...allThermalVals) - 3) : 0;
  const tMax = allThermalVals.length ? Math.ceil(Math.max(...allThermalVals) + 3) : 100;
  const tSpan = Math.max(1, tMax - tMin);
  const yTemp = (v: number) =>
    pad.t + (1 - (Math.max(tMin, Math.min(tMax, v)) - tMin) / tSpan) * (hTop - pad.t - pad.b);

  const maxCrit = Math.max(
    thresholds.confirmed_alarm_criticality + 18,
    ...points.map((p) => p.criticality),
  );
  const yCrit = (v: number) => pad.t + (1 - v / Math.max(1, maxCrit)) * (hBot - pad.t - pad.b);

  const critGridTicks = Array.from(
    new Set(
      maxCrit > 300
        ? [
            0,
            thresholds.pre_warning_criticality,
            thresholds.confirmed_alarm_criticality,
            Math.round(maxCrit / 2),
            maxCrit,
          ]
        : [0, thresholds.pre_warning_criticality, thresholds.confirmed_alarm_criticality, maxCrit],
    ),
  );
  const critLabelPriority = [
    thresholds.confirmed_alarm_criticality,
    maxCrit,
    0,
    thresholds.pre_warning_criticality,
    Math.round(maxCrit / 2),
  ];
  const acceptedLabelYs: number[] = [];
  const visibleCritLabels = new Set<number>();
  for (const tick of critLabelPriority) {
    if (!critGridTicks.includes(tick)) continue;
    const y = yCrit(tick);
    if (acceptedLabelYs.every((prevY) => Math.abs(prevY - y) >= 12)) {
      acceptedLabelYs.push(y);
      visibleCritLabels.add(tick);
    }
  }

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
  const confirmIdx =
    meta.first_confirmed_timestamp !== null ? Math.min(meta.decision_index, n - 1) : -1;

  const handleSvgClick = (e: React.MouseEvent<SVGSVGElement>) => {
    const rect = e.currentTarget.getBoundingClientRect();
    const relX = ((e.clientX - rect.left) / rect.width) * width;
    const ratio = Math.max(0, Math.min(1, (relX - pad.l) / plotW));
    onSelectIndex(Math.round(ratio * (n - 1)));
  };

  const fmtDate = (iso: string) => iso.slice(5, 16).replace("T", " ");

  return (
    <div className="space-y-4">
      {/* Gráfico 1: Temperatura Observada vs. Esperada Normal pelo Autoencoder */}
      <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-xs">
        <div className="mb-2 flex flex-wrap items-start justify-between gap-2">
          <div>
            <h3 className="text-sm font-semibold text-slate-900">
              Temperatura Observada vs. Esperada Normal (Autoencoder NBM) — {meta.turbine_code}
            </h3>
            <p className="text-xs text-slate-500">
              Sensor foco: <span className="font-medium text-slate-700">{meta.primary_thermal_label}</span>{" "}
              ({primaryCol}) · Faixa amarela = janela real de degradação/falha
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-3 text-xs">
            <span className="inline-flex items-center gap-1.5 font-semibold text-[#0F4C81]">
              <span className="h-0.5 w-4 bg-[#0F4C81]" /> Observado ({primaryCol})
            </span>
            <span className="inline-flex items-center gap-1.5 font-semibold text-[#0D9488]">
              <span className="h-0.5 w-4 border-t-2 border-dashed border-[#0D9488]" /> Esperado NBM
            </span>
            {auxCols.map((col, idx) => (
              <span key={col} className="inline-flex items-center gap-1 text-slate-500">
                <span
                  className="h-2 w-2 rounded-full"
                  style={{ backgroundColor: AUX_COLORS[idx % AUX_COLORS.length] }}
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

          {auxCols.map((col, idx) => (
            <path
              key={col}
              d={buildPath(
                points.map((p) => p.sensors[col] ?? null),
                yTemp,
              )}
              fill="none"
              stroke={AUX_COLORS[idx % AUX_COLORS.length]}
              strokeWidth={1.15}
              opacity={0.75}
            />
          ))}

          {/* Curva Esperada Normal pelo Autoencoder */}
          <path
            d={buildPath(
              points.map((p) => p.expected_primary_temp),
              yTemp,
            )}
            fill="none"
            stroke="#0D9488"
            strokeWidth={1.8}
            strokeDasharray="5 3"
          />

          {/* Curva Observada do Sensor Foco */}
          <path
            d={buildPath(
              points.map((p) => p.sensors[primaryCol] ?? null),
              yTemp,
            )}
            fill="none"
            stroke="#0F4C81"
            strokeWidth={2.1}
          />

          {confirmIdx >= 0 && (
            <line
              x1={xOf(confirmIdx)}
              y1={pad.t}
              x2={xOf(confirmIdx)}
              y2={hTop - pad.b}
              stroke="#DC2626"
              strokeWidth={1.4}
              strokeDasharray="3 2"
            />
          )}

          <line
            x1={cursorX}
            y1={pad.t}
            x2={cursorX}
            y2={hTop - pad.b}
            stroke="#0F4C81"
            strokeWidth={1.6}
          />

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
              Acumulador de Persistência Criticality (Algoritmo 1 CARE) &amp; Gate ISA-18.2
            </h3>
            <p className="text-xs text-slate-500">
              Pré-Alerta ≥ {thresholds.pre_warning_criticality} (6 h) · Disparo OS ≥{" "}
              {thresholds.confirmed_alarm_criticality} (12 h) · Histerese &lt;{" "}
              {thresholds.clear_hysteresis_criticality}
            </p>
          </div>
          <div className="flex items-center gap-3 text-xs">
            <span className="inline-flex items-center gap-1 text-amber-700">
              <span className="h-0.5 w-4 bg-amber-500" /> Pré-Alerta (36)
            </span>
            <span className="inline-flex items-center gap-1 text-rose-700">
              <span className="h-0.5 w-4 bg-rose-600" /> Disparo OS (72)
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

          {critGridTicks.map((val) => {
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
                  strokeWidth={
                    val === thresholds.pre_warning_criticality ||
                    val === thresholds.confirmed_alarm_criticality
                      ? 1.2
                      : 1
                  }
                  strokeDasharray={val === 0 ? undefined : "4 3"}
                />
                {visibleCritLabels.has(val) && (
                  <text x={pad.l - 6} y={y + 3} textAnchor="end" fontSize="10" fill="#64748B">
                    {val}
                  </text>
                )}
              </g>
            );
          })}

          <path d={critPath} fill="none" stroke="#0F4C81" strokeWidth={2.2} />

          {confirmIdx >= 0 && (
            <g>
              <line
                x1={xOf(confirmIdx)}
                y1={pad.t}
                x2={xOf(confirmIdx)}
                y2={hBot - pad.b}
                stroke="#DC2626"
                strokeWidth={1.4}
                strokeDasharray="3 2"
              />
              <circle
                cx={xOf(confirmIdx)}
                cy={yCrit(points[confirmIdx].criticality)}
                r={4.5}
                fill="#DC2626"
                stroke="#FFFFFF"
                strokeWidth={1.5}
              />
            </g>
          )}

          <circle
            cx={cursorX}
            cy={yCrit(points[Math.min(cursorIndex, n - 1)].criticality)}
            r={4.5}
            fill="#0D9488"
            stroke="#FFFFFF"
            strokeWidth={1.5}
          />
          <line
            x1={cursorX}
            y1={pad.t}
            x2={cursorX}
            y2={hBot - pad.b}
            stroke="#0F4C81"
            strokeWidth={1.5}
          />

          <text x={pad.l} y={hBot - 6} fontSize="10" fill="#64748B">
            {fmtDate(points[0].timestamp)}
          </text>
          <text x={width - pad.r} y={hBot - 6} textAnchor="end" fontSize="10" fill="#64748B">
            {fmtDate(points[n - 1].timestamp)}
          </text>
        </svg>
      </div>
    </div>
  );
}
