"""Deterministic BM25 retrieval over the evidence-card corpus."""
from __future__ import annotations

import json
import math
import os
import re
from collections import Counter
from pathlib import Path

from .profiles import using_v4

ROOT = Path(__file__).resolve().parents[2]
CORPUS = Path(os.environ.get("CORPUS_PATH", str(ROOT / "data" / "corpus" / "cards.jsonl")))
if not CORPUS.is_absolute():
    CORPUS = ROOT / CORPUS

_WORD = re.compile(r"[a-z0-9]+")
_CJK = re.compile(r"[\u4e00-\u9fff]")


def _stem(tok: str) -> str:
    """Very small suffix stripper: regimes->regime, stopped->stop, testing->test."""
    if len(tok) > 4 and tok.endswith("ies"):
        tok = tok[:-3] + "y"
    elif len(tok) > 3 and tok.endswith("s") and not tok.endswith("ss"):
        tok = tok[:-1]
    if len(tok) > 5 and tok.endswith("ed"):
        tok = tok[:-2]
    elif len(tok) > 6 and tok.endswith("ing"):
        tok = tok[:-3]
    if len(tok) > 4 and tok[-1] == tok[-2] and tok[-1] not in "lsz":
        tok = tok[:-1]
    return tok


def _tokens(text: str) -> list[str]:
    text = text.lower()
    toks = [_stem(t) for t in _WORD.findall(text)]
    # Character bigrams for CJK text; harmless for English-only corpora.
    cjk = _CJK.findall(text)
    toks.extend("".join(pair) for pair in zip(cjk, cjk[1:]))
    return toks


def _load() -> list[dict]:
    with CORPUS.open(encoding="utf-8") as fh:
        docs = [json.loads(line) for line in fh if line.strip()]
    if using_v4():
        path = ROOT / "data/corpus/cards_v4_overrides.jsonl"
        overrides = {row["chunk_id"]: row for row in map(json.loads, path.read_text(encoding="utf-8").splitlines())}
        return [{**doc, **overrides.get(doc["chunk_id"], {})} for doc in docs]
    return docs


class _BM25:
    def __init__(self, docs: list[dict], k1: float = 1.5, b: float = 0.75):
        self.docs = docs
        self.k1, self.b = k1, b
        self.tfs = [Counter(_tokens(d["text"] + " " + d["section"])) for d in docs]
        self.lengths = [sum(tf.values()) for tf in self.tfs]
        self.avg = sum(self.lengths) / max(len(self.lengths), 1)
        self.df = Counter()
        for tf in self.tfs:
            self.df.update(tf.keys())
        self.n = len(docs)

    def idf(self, term: str) -> float:
        df = self.df.get(term, 0)
        return math.log(1 + (self.n - df + 0.5) / (df + 0.5))

    def search(self, query: str, k: int = 3) -> list[dict]:
        q = _tokens(query)
        scored = []
        for i, tf in enumerate(self.tfs):
            score = 0.0
            dl = self.lengths[i]
            for term in q:
                f = tf.get(term, 0)
                if not f:
                    continue
                denom = f + self.k1 * (1 - self.b + self.b * dl / max(self.avg, 1e-9))
                score += self.idf(term) * f * (self.k1 + 1) / denom
            if score > 0:
                scored.append((score, i))
        scored.sort(reverse=True)
        out = []
        for score, i in scored[:k]:
            d = dict(self.docs[i])
            d["score"] = round(score, 3)
            out.append(d)
        return out


def search_docs(query: str, k: int = 3) -> list[dict]:
    """Return the top-k evidence cards, each with doc, section, page, scope and URL."""
    if not isinstance(query, str) or not query.strip():
        raise ValueError("query must be a non-empty string")
    return _BM25(_load()).search(query, k=max(1, min(int(k), 10)))
