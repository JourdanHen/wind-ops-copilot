import { useEffect, useState } from "react";
import { BookOpen, X } from "lucide-react";

interface Props {
  docId: string | null;
  highlightSection: string | null;
  onClose: () => void;
}

function stripFrontmatterAndFormat(raw: string): string[] {
  let body = raw;
  if (raw.startsWith("---")) {
    const parts = raw.split("---");
    if (parts.length >= 3) {
      body = parts.slice(2).join("---");
    }
  }
  return body
    .split("\n")
    .map((ln) =>
      ln
        .replace(/\$\\text\{N\}_2\$/g, "N₂")
        .replace(/\\Delta T \/ \\Delta t \\approx 0/g, "ΔT/Δt ≈ 0")
        .replace(/\$([^$]+)\$/g, "$1")
        .replace(/\*\*/g, "")
        .replace(/`/g, "")
        .replace(/\*([^*]+)\*/g, "$1")
        .trim(),
    )
    .filter((ln) => ln.length > 0);
}

export function FmeaDrawer({ docId, highlightSection, onClose }: Props) {
  const [markdown, setMarkdown] = useState<string>("");
  const [loading, setLoading] = useState<boolean>(false);

  useEffect(() => {
    if (!docId) return;
    let active = true;
    setLoading(true);
    fetch(`/api/fmea/${encodeURIComponent(docId)}`)
      .then((res) => (res.ok ? res.json() : Promise.reject(new Error("FMEA não encontrado"))))
      .then((data) => {
        if (active) setMarkdown(String(data.markdown || ""));
      })
      .catch(() => {
        if (active) setMarkdown("Não foi possível carregar o documento FMEA.");
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [docId]);

  if (!docId) return null;

  const cleanSec = highlightSection?.replace("§", "") ?? "";
  const lines = stripFrontmatterAndFormat(markdown);

  return (
    <div className="fixed inset-0 z-50 flex justify-end bg-slate-900/35 backdrop-blur-[1px]">
      <div className="flex h-full w-full max-w-2xl flex-col bg-white shadow-2xl">
        <div className="flex items-center justify-between border-b border-slate-200 px-5 py-4">
          <div className="flex items-center gap-2.5">
            <BookOpen className="h-5 w-5 text-[#0F4C81]" />
            <div>
              <h2 className="text-base font-semibold text-slate-900">
                Manual Técnico FMEA — {docId} {highlightSection ?? ""}
              </h2>
              <p className="text-xs text-slate-500">
                Procedimento literal auditável indexado no Hybrid RAG (BM25 + Dense RRF)
              </p>
            </div>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="rounded-lg p-1.5 text-slate-500 hover:bg-slate-100 hover:text-slate-800"
            aria-label="Fechar FMEA"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <div className="flex-1 overflow-y-auto px-5 py-4 space-y-2.5 text-sm leading-relaxed text-slate-700">
          {loading ? (
            <p className="text-slate-500">Carregando documento FMEA...</p>
          ) : (
            lines.map((line, idx) => {
              const isHighlighted =
                Boolean(cleanSec) &&
                (line.includes(`[${docId} §${cleanSec}]`) ||
                  line.startsWith(`- ${cleanSec} `) ||
                  line.startsWith(`${cleanSec} `));
              if (line.startsWith("# ")) {
                return (
                  <h3 key={idx} className="pt-1 text-base font-bold text-[#0F4C81]">
                    {line.slice(2)}
                  </h3>
                );
              }
              if (line.startsWith("## ")) {
                return (
                  <h4
                    key={idx}
                    className="pt-3 text-sm font-semibold text-slate-900 border-b border-slate-100 pb-1"
                  >
                    {line.slice(3)}
                  </h4>
                );
              }
              return (
                <p
                  key={idx}
                  className={
                    isHighlighted
                      ? "rounded-lg border-l-4 border-[#0D9488] bg-teal-50/80 px-3 py-2 text-slate-900 font-medium"
                      : "text-slate-700"
                  }
                >
                  {line.replace(/^-\s*/, "• ")}
                </p>
              );
            })
          )}
        </div>
      </div>
    </div>
  );
}
