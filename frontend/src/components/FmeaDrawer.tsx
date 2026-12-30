import { useEffect, useState } from "react";
import { BookOpen, X } from "lucide-react";

interface Props {
  docId: string | null;
  highlightSection: string | null;
  onClose: () => void;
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

  return (
    <div className="fixed inset-0 z-50 flex justify-end bg-slate-900/35 backdrop-blur-[1px]">
      <div className="flex h-full w-full max-w-2xl flex-col bg-white shadow-2xl">
        <div className="flex items-center justify-between border-b border-slate-200 px-5 py-4">
          <div className="flex items-center gap-2.5">
            <BookOpen className="h-5 w-5 text-[#0F4C81]" />
            <div>
              <h2 className="text-base font-semibold text-slate-900">
                Auditoria Literal — {docId} {highlightSection ?? ""}
              </h2>
              <p className="text-xs text-slate-500">Base técnica FMEA / O&M indexada no Hybrid RAG</p>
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

        <div className="flex-1 overflow-y-auto px-5 py-4 space-y-2 text-sm leading-relaxed text-slate-700">
          {loading ? (
            <p className="text-slate-500">Carregando documento FMEA...</p>
          ) : (
            markdown.split("\n").map((line, idx) => {
              const isHighlighted =
                Boolean(cleanSec) && (line.includes(`[${docId} §${cleanSec}]`) || line.includes(`**${cleanSec}`));
              if (line.startsWith("# ")) {
                return (
                  <h3 key={idx} className="pt-2 text-base font-bold text-[#0F4C81]">
                    {line.slice(2)}
                  </h3>
                );
              }
              if (line.startsWith("## ")) {
                return (
                  <h4 key={idx} className="pt-3 text-sm font-semibold text-slate-900 border-b border-slate-100 pb-1">
                    {line.slice(3)}
                  </h4>
                );
              }
              if (!line.trim() || line.trim() === "---") return null;
              return (
                <p
                  key={idx}
                  className={
                    isHighlighted
                      ? "rounded-lg border-l-4 border-[#0D9488] bg-teal-50/80 px-3 py-2 text-slate-900 font-medium"
                      : "text-slate-700"
                  }
                >
                  {line}
                </p>
              );
            })
          )}
        </div>
      </div>
    </div>
  );
}
