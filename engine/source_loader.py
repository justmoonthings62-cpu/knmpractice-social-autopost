#!/usr/bin/env python3
"""
Document Grounding Loader + Cloud Semantic RAG (via Gemini Embedding 2 / 1 — 2,000 RPD Free!).
Reads .md, .txt, .json, or .pdf. When a document exceeds max_chars and GEMINI_API_KEY is
configured, chunks the document and retrieves the top semantically relevant chunks using
cloud embeddings (zero local RAM / vector DB dependencies). Falls back cleanly to truncation offline.
"""

from __future__ import annotations

import json
import math
import shutil
import subprocess
import urllib.request
from pathlib import Path

EMBEDDING_MODELS = ["gemini-embedding-001", "text-embedding-004"]


def chunk_text(text: str, chunk_size: int = 1800, overlap: int = 200) -> list[str]:
    paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
    chunks: list[str] = []
    buf = ""
    for para in paragraphs:
        if len(buf) + len(para) + 2 <= chunk_size:
            buf = f"{buf}\n\n{para}".strip()
        else:
            if buf:
                chunks.append(buf)
            tail = buf[-overlap:] if overlap and len(buf) > overlap else ""
            buf = f"{tail}\n\n{para}".strip() if tail else para[:chunk_size]
    if buf:
        chunks.append(buf)
    return chunks or [text[:chunk_size]]


def cosine_similarity(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    return dot / (na * nb) if na and nb else 0.0


def _embed_text_cloud(text: str, api_key: str) -> list[float]:
    last_err: Exception | None = None
    for model_name in EMBEDDING_MODELS:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:embedContent"
        payload = {"content": {"parts": [{"text": text[:6000]}]}}
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json", "x-goog-api-key": api_key},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=20) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            return [float(v) for v in data["embedding"]["values"]]
        except Exception as exc:
            last_err = exc
    raise RuntimeError(f"Cloud embedding unavailable: {last_err}")


def select_relevant_chunks(text: str, query: str, api_key: str, *, max_chars: int = 14000, top_k: int = 6) -> str:
    """Use Gemini Embedding 2/1 (free 2,000 RPD) to pull the most relevant sections of a large document."""
    chunks = chunk_text(text)
    if len(chunks) <= top_k or not api_key or not query:
        return text[:max_chars].rstrip() + ("\n\n[...truncated...]" if len(text) > max_chars else "")

    try:
        q_vec = _embed_text_cloud(query, api_key)
        scored = []
        for idx, ch in enumerate(chunks[:30]):  # cap at 30 chunks per doc for speed
            c_vec = _embed_text_cloud(ch, api_key)
            scored.append((cosine_similarity(q_vec, c_vec), idx, ch))
        scored.sort(key=lambda x: x[0], reverse=True)
        top = sorted(scored[:top_k], key=lambda x: x[1])  # preserve original document order
        combined = "\n\n---\n\n".join(ch for _, _, ch in top)
        print(f"  🧲 Cloud Semantic RAG selected top {len(top)}/{len(chunks)} chunks via Gemini Embedding.")
        return combined[:max_chars]
    except Exception:
        return text[:max_chars].rstrip() + "\n\n[...truncated for prompt budget...]"


def load_source_document(
    doc_path: str | Path,
    *,
    query: str = "",
    api_key: str = "",
    max_chars: int = 14000,
) -> str:
    """Extract clean plain text (with Cloud Semantic RAG for large docs) for LLM grounding."""
    p = Path(doc_path).expanduser().resolve()
    if not p.exists() or not p.is_file():
        raise FileNotFoundError(f"Source document not found: {p}")

    suffix = p.suffix.lower()
    if suffix == ".pdf":
        pdftotext = shutil.which("pdftotext")
        if pdftotext:
            text = subprocess.check_output([pdftotext, str(p), "-"], text=True, errors="replace")
        else:
            try:
                from pypdf import PdfReader  # type: ignore

                reader = PdfReader(str(p))
                text = "\n\n".join((page.extract_text() or "") for page in reader.pages)
            except ImportError as exc:
                raise RuntimeError(
                    "Reading PDF files requires either 'pdftotext' or 'pypdf' (BSD-3-Clause)."
                ) from exc
    else:
        text = p.read_text(encoding="utf-8", errors="replace")

    cleaned = "\n".join(line.rstrip() for line in text.splitlines()).strip()
    if len(cleaned) <= max_chars:
        return cleaned
    return select_relevant_chunks(cleaned, query=query, api_key=api_key, max_chars=max_chars)
