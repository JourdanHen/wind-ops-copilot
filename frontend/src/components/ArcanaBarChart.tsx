import type { ArcanaComparisonItem } from "../types";

interface Props {
  items: ArcanaComparisonItem[];
}

export function ArcanaBarChart({ items }: Props) {
  if (!items.length) return null;
  const maxPct = Math.max(25, ...items.flatMap((i) => [i.arcana_pct, i.raw_error_pct]));

  return (
    <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-xs">
      <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
        <div>
          <h3 className="text-sm font-semibold text-slate-900">
            Causa Raiz ARCANA (α = 0,80) vs. Erro de Reconstrução Bruto
          </h3>
          <p className="text-xs text-slate-500">
            Eliminação de smearing: ARCANA concentra atribuição no sensor causador físico
          </p>
        </div>
        <div className="flex items-center gap-3 text-xs">
          <span className="inline-flex items-center gap-1.5 text-[#0F4C81] font-medium">
            <span className="h-2.5 w-2.5 rounded-xs bg-[#0F4C81]" /> ARCANA (%)
          </span>
          <span className="inline-flex items-center gap-1.5 text-slate-500">
            <span className="h-2.5 w-2.5 rounded-xs bg-slate-300" /> Erro Bruto (%)
          </span>
        </div>
      </div>

      <div className="space-y-3">
        {items.slice(0, 5).map((item) => (
          <div key={item.sensor_name} className="space-y-1">
            <div className="flex flex-wrap items-baseline justify-between gap-2 text-xs">
              <div className="min-w-0">
                <span className="font-mono font-semibold text-slate-800">{item.sensor_name}</span>
                <span className="ml-2 text-slate-500 truncate">{item.description}</span>
              </div>
              <div className="flex items-center gap-2 text-[11px] text-slate-600">
                {item.observed_value !== null && (
                  <span className="rounded bg-slate-100 px-1.5 py-0.5 font-mono">
                    obs {item.observed_value.toFixed(1)} {item.unit}
                  </span>
                )}
                {item.thermal_delta_vs_ambient !== null && (
                  <span className="rounded bg-teal-50 px-1.5 py-0.5 font-mono text-teal-800">
                    ΔT {item.thermal_delta_vs_ambient >= 0 ? "+" : ""}
                    {item.thermal_delta_vs_ambient.toFixed(1)} °C
                  </span>
                )}
              </div>
            </div>

            <div className="space-y-1">
              <div className="flex items-center gap-2">
                <div className="h-2.5 flex-1 overflow-hidden rounded-full bg-slate-100">
                  <div
                    className="h-full rounded-full bg-[#0F4C81] transition-all"
                    style={{ width: `${Math.min(100, (item.arcana_pct / maxPct) * 100)}%` }}
                  />
                </div>
                <span className="w-12 text-right font-mono text-xs font-semibold text-[#0F4C81]">
                  {item.arcana_pct.toFixed(1)}%
                </span>
              </div>
              <div className="flex items-center gap-2">
                <div className="h-1.5 flex-1 overflow-hidden rounded-full bg-slate-100">
                  <div
                    className="h-full rounded-full bg-slate-400 transition-all"
                    style={{ width: `${Math.min(100, (item.raw_error_pct / maxPct) * 100)}%` }}
                  />
                </div>
                <span className="w-12 text-right font-mono text-[11px] text-slate-500">
                  {item.raw_error_pct.toFixed(1)}%
                </span>
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
