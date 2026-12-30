"""Camada 3A — Hybrid RAG (`BM25 + Dense LSA` com Fusão RRF) sobre FMEAs eólicos.

Indexa `knowledge_base/fmea/FMEA-*.md` com *structure-aware chunking* por cláusula `§N.M`,
preservando metadados RDS-PP (`doc_id`, `subsystem_key`, `rds_pp_code`, `primary_tags`),
combinando busca lexical exata (`BM25Okapi`) e busca densa semântica (`TF-IDF + TruncatedSVD`)
via *Reciprocal Rank Fusion* (`RRF`, `k=60`) + auditoria determinística de citações.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
import yaml
from rank_bm25 import BM25Okapi
from sklearn.decomposition import TruncatedSVD
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.preprocessing import normalize

DEFAULT_FMEA_DIR = Path(__file__).resolve().parents[3] / "knowledge_base" / "fmea"

_TOKEN_RE = re.compile(r"[a-z0-9à-ÿ§_]+(?:-[a-z0-9à-ÿ_]+)*", re.IGNORECASE)
_H2_RE = re.compile(r"^##\s+(\d+)\.\s+(.+)$")
_CLAUSE_RE = re.compile(r"^-\s+\*\*(\d+\.\d+)\b(.*)$")
_BRACKET_REF_RE = re.compile(r"\[FMEA-\d+\s+§\d+(?:\.\d+)?\]\s*")


def clean_markdown_inline(text: str) -> str:
    """Remove marcações Markdown/LaTeX cruas preservando termos técnicos para leitura limpa na UI."""
    cleaned = re.sub(r"^\*\*\d+\.\d+\s*\*\*\s*", "", text.strip())
    cleaned = re.sub(r"^\d+\.\d+\s+", "", cleaned)
    cleaned = (
        cleaned.replace(r"$\text{N}_2$", "N₂")
        .replace(r"\Delta T / \Delta t \approx 0", "ΔT/Δt ≈ 0")
        .replace(r"\Delta T", "ΔT")
        .replace(r"\Delta t", "Δt")
    )
    cleaned = re.sub(r"\$([^$]+)\$", r"\1", cleaned)
    cleaned = cleaned.replace("**", "").replace("`", "")
    cleaned = re.sub(r"\*([^*]+)\*", r"\1", cleaned)
    return re.sub(r"\s{2,}", " ", cleaned).strip()


def _tokenize(text: str) -> list[str]:
    return [tok.lower() for tok in _TOKEN_RE.findall(text)]


@dataclass(frozen=True)
class FmeaChunk:
    chunk_id: str
    doc_id: str
    section: str  # ex.: "§3.1" ou "§2"
    section_title: str
    subsystem_key: str
    rds_pp_code: str
    domain: str
    primary_tags: tuple[str, ...]
    excerpt: str
    contextual_text: str
    source_file: str


@dataclass(frozen=True)
class RetrievedFmeaChunk:
    chunk: FmeaChunk
    rrf_score: float
    bm25_rank: int
    dense_rank: int


def parse_fmea_markdown(path: Path) -> list[FmeaChunk]:
    """Fatia um arquivo FMEA `.md` em chunks estruturados por cláusula `§N.M` ou seção `§N`."""
    raw = path.read_text(encoding="utf-8")
    meta: dict[str, Any] = {}
    body = raw

    if raw.startswith("---"):
        parts = raw.split("---", 2)
        if len(parts) == 3:
            meta = yaml.safe_load(parts[1]) or {}
            body = parts[2]

    doc_id = str(meta.get("doc_id") or "-".join(path.stem.split("-")[:2]))
    subsystem_key = str(meta.get("subsystem_key") or "GENERAL")
    rds_pp_code = str(meta.get("rds_pp_code") or "WT-00")
    domain = str(meta.get("domain") or "Wind O&M")
    primary_tags = tuple(str(t) for t in (meta.get("primary_tags") or []))

    doc_title = doc_id
    sections: list[tuple[str, str, list[str]]] = []
    curr_num: str | None = None
    curr_title = ""
    curr_lines: list[str] = []

    for raw_line in body.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if line.startswith("# ") and not line.startswith("## "):
            doc_title = line.lstrip("# ").strip()
            continue
        m_h2 = _H2_RE.match(line)
        if m_h2:
            if curr_num is not None:
                sections.append((curr_num, curr_title, curr_lines))
            curr_num = m_h2.group(1)
            curr_title = m_h2.group(2).strip()
            curr_lines = []
        elif curr_num is not None:
            curr_lines.append(line)

    if curr_num is not None:
        sections.append((curr_num, curr_title, curr_lines))

    chunks: list[FmeaChunk] = []
    tags_str = ", ".join(primary_tags)

    for sec_num, sec_title, lines in sections:
        clauses: list[tuple[str, list[str]]] = []
        intro_lines: list[str] = []
        active_clause_num: str | None = None
        active_clause_lines: list[str] = []

        for ln in lines:
            m_cl = _CLAUSE_RE.match(ln)
            if m_cl:
                if active_clause_num is not None:
                    clauses.append((active_clause_num, active_clause_lines))
                active_clause_num = m_cl.group(1)
                cleaned = _BRACKET_REF_RE.sub("", ln).lstrip("- ").strip()
                active_clause_lines = [cleaned]
            elif active_clause_num is not None:
                active_clause_lines.append(ln)
            else:
                intro_lines.append(ln)

        if active_clause_num is not None:
            clauses.append((active_clause_num, active_clause_lines))

        if clauses:
            for cl_num, cl_lines in clauses:
                section_ref = f"§{cl_num}"
                raw_excerpt = " ".join(cl_lines).strip()
                excerpt = clean_markdown_inline(raw_excerpt)
                contextual = (
                    f"{doc_id} {section_ref} | {doc_title} | {subsystem_key} | "
                    f"RDS-PP {rds_pp_code} | {domain} | {sec_title} | tags: {tags_str} | {excerpt}"
                )
                chunks.append(
                    FmeaChunk(
                        chunk_id=f"{doc_id}:{section_ref}",
                        doc_id=doc_id,
                        section=section_ref,
                        section_title=sec_title,
                        subsystem_key=subsystem_key,
                        rds_pp_code=rds_pp_code,
                        domain=domain,
                        primary_tags=primary_tags,
                        excerpt=excerpt,
                        contextual_text=contextual,
                        source_file=path.name,
                    )
                )
        elif intro_lines:
            section_ref = f"§{sec_num}"
            excerpt = clean_markdown_inline(" ".join(intro_lines).strip())
            contextual = (
                f"{doc_id} {section_ref} | {doc_title} | {subsystem_key} | "
                f"RDS-PP {rds_pp_code} | {domain} | {sec_title} | tags: {tags_str} | {excerpt}"
            )
            chunks.append(
                FmeaChunk(
                    chunk_id=f"{doc_id}:{section_ref}",
                    doc_id=doc_id,
                    section=section_ref,
                    section_title=sec_title,
                    subsystem_key=subsystem_key,
                    rds_pp_code=rds_pp_code,
                    domain=domain,
                    primary_tags=primary_tags,
                    excerpt=excerpt,
                    contextual_text=contextual,
                    source_file=path.name,
                )
            )

    return chunks


class HybridFmeaIndex:
    """Índice híbrido (`BM25Okapi + Dense LSA` com `RRF`) sobre os FMEAs de O&M eólico."""

    def __init__(
        self,
        fmea_dir: Path = DEFAULT_FMEA_DIR,
        svd_components: int = 24,
        rrf_k: int = 60,
    ) -> None:
        self.fmea_dir = Path(fmea_dir)
        self.rrf_k = int(rrf_k)
        self.chunks: list[FmeaChunk] = []
        self._by_key: dict[tuple[str, str], FmeaChunk] = {}
        self._doc_files: dict[str, Path] = {}

        for path in sorted(self.fmea_dir.glob("FMEA-*.md")):
            parsed = parse_fmea_markdown(path)
            if not parsed:
                continue
            self._doc_files[parsed[0].doc_id] = path
            for ch in parsed:
                self.chunks.append(ch)
                self._by_key[(ch.doc_id, ch.section)] = ch

        if not self.chunks:
            raise FileNotFoundError(f"Nenhum documento FMEA-*.md indexado em {self.fmea_dir}")

        corpus_tokens = [_tokenize(ch.contextual_text) for ch in self.chunks]
        self._bm25 = BM25Okapi(corpus_tokens)

        texts = [ch.contextual_text for ch in self.chunks]
        self._vectorizer = TfidfVectorizer(
            ngram_range=(1, 2),
            sublinear_tf=True,
            token_pattern=r"(?u)[a-zA-Z0-9à-ÿ§_][a-zA-Z0-9à-ÿ§_-]+",
        )
        tfidf = self._vectorizer.fit_transform(texts)
        n_comp = min(int(svd_components), max(2, min(tfidf.shape) - 1))
        self._svd = TruncatedSVD(n_components=n_comp, random_state=42)
        self._dense_matrix = normalize(self._svd.fit_transform(tfidf))

    def has_citation(self, doc_id: str, section: str) -> bool:
        return (doc_id, section) in self._by_key

    def get_chunk(self, doc_id: str, section: str) -> FmeaChunk | None:
        return self._by_key.get((doc_id, section))

    def get_document_markdown(self, doc_id: str) -> str:
        path = self._doc_files.get(doc_id)
        if path is None or not path.exists():
            raise KeyError(f"Documento FMEA não encontrado: {doc_id}")
        return path.read_text(encoding="utf-8")

    def list_documents(self) -> list[dict[str, Any]]:
        seen: dict[str, dict[str, Any]] = {}
        for ch in self.chunks:
            if ch.doc_id not in seen:
                seen[ch.doc_id] = {
                    "doc_id": ch.doc_id,
                    "subsystem_key": ch.subsystem_key,
                    "rds_pp_code": ch.rds_pp_code,
                    "domain": ch.domain,
                    "source_file": ch.source_file,
                    "sections": [],
                }
            seen[ch.doc_id]["sections"].append(ch.section)
        return list(seen.values())

    def search(
        self,
        query: str,
        top_k: int = 5,
        subsystem_key: str | None = None,
        rds_pp_code: str | None = None,
        include_scada_quality_doc: bool = False,
    ) -> list[RetrievedFmeaChunk]:
        """Executa busca híbrida BM25 + Dense LSA fundida por RRF com filtros opcionais."""
        q_tokens = _tokenize(query)
        bm25_scores = np.asarray(self._bm25.get_scores(q_tokens), dtype=float)

        q_tfidf = self._vectorizer.transform([query])
        q_dense = normalize(self._svd.transform(q_tfidf))
        dense_scores = (self._dense_matrix @ q_dense.T).ravel()

        candidate_indices: list[int] = []
        for idx, ch in enumerate(self.chunks):
            if subsystem_key is not None:
                allowed = {subsystem_key}
                if include_scada_quality_doc:
                    allowed.add("NORMAL")
                if ch.subsystem_key not in allowed:
                    continue
            if rds_pp_code is not None and rds_pp_code.upper() not in ch.rds_pp_code.upper():
                continue
            candidate_indices.append(idx)

        if not candidate_indices:
            candidate_indices = list(range(len(self.chunks)))

        bm25_order = sorted(candidate_indices, key=lambda i: bm25_scores[i], reverse=True)
        dense_order = sorted(candidate_indices, key=lambda i: dense_scores[i], reverse=True)

        bm25_rank = {idx: rank for rank, idx in enumerate(bm25_order, start=1)}
        dense_rank = {idx: rank for rank, idx in enumerate(dense_order, start=1)}

        fused: list[RetrievedFmeaChunk] = []
        for idx in candidate_indices:
            r_b = bm25_rank[idx]
            r_d = dense_rank[idx]
            rrf = (1.0 / (self.rrf_k + r_b)) + (1.0 / (self.rrf_k + r_d))
            fused.append(
                RetrievedFmeaChunk(
                    chunk=self.chunks[idx],
                    rrf_score=round(float(rrf), 6),
                    bm25_rank=r_b,
                    dense_rank=r_d,
                )
            )

        fused.sort(key=lambda item: item.rrf_score, reverse=True)
        return fused[:top_k]
