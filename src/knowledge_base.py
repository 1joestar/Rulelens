import os
from typing import List, Dict, Any
from collections import Counter
import math


def _load_text_file(path: str) -> str:
    try:
        with open(path, "r", encoding="utf-8") as f:
            return f.read()
    except UnicodeDecodeError:
        try:
            with open(path, "r", encoding="gbk") as f:
                return f.read()
        except Exception:
            return ""


def _split_chunks(text: str, max_chars: int = 800) -> List[str]:
    chunks: List[str] = []
    current: List[str] = []
    length = 0
    for line in text.splitlines():
        if not line.strip() and length > 0:
            chunks.append("\n".join(current))
            current = []
            length = 0
            continue
        if length + len(line) > max_chars and length > 0:
            chunks.append("\n".join(current))
            current = [line]
            length = len(line)
        else:
            current.append(line)
            length += len(line)
    if current:
        chunks.append("\n".join(current))
    return chunks


def _build_vector(text: str) -> Counter:
    chars = [c for c in text if not c.isspace()]
    return Counter(chars)


def _cosine(a: Counter, b: Counter) -> float:
    if not a or not b:
        return 0.0
    common = set(a.keys()) & set(b.keys())
    num = sum(a[c] * b[c] for c in common)
    sa = math.sqrt(sum(v * v for v in a.values()))
    sb = math.sqrt(sum(v * v for v in b.values()))
    if sa == 0 or sb == 0:
        return 0.0
    return num / (sa * sb)


class KnowledgeBaseRetriever:
    def __init__(self, kb_dir: str) -> None:
        self.kb_dir = kb_dir
        self.index: List[Dict[str, Any]] = []
        self._built = False

    def _build_index(self) -> None:
        self.index = []
        if not os.path.exists(self.kb_dir):
            return
        for name in os.listdir(self.kb_dir):
            path = os.path.join(self.kb_dir, name)
            if not os.path.isfile(path):
                continue
            ext = os.path.splitext(name)[1].lower()
            if ext not in [".txt", ".csv"]:
                continue
            text = _load_text_file(path)
            if not text.strip():
                continue
            chunks = _split_chunks(text)
            for i, chunk in enumerate(chunks):
                vec = _build_vector(chunk)
                self.index.append(
                    {
                        "filename": name,
                        "chunk_id": i,
                        "content": chunk,
                        "vector": vec,
                    }
                )
        self._built = True

    def search(self, query: str, top_k: int = 3) -> List[Dict[str, Any]]:
        if not query.strip():
            return []
        if not self._built:
            self._build_index()
        if not self.index:
            return []
        q_vec = _build_vector(query)
        scores = []
        for item in self.index:
            score = _cosine(q_vec, item["vector"])
            if score > 0:
                scores.append((score, item))
        scores.sort(key=lambda x: x[0], reverse=True)
        result = []
        for score, item in scores[:top_k]:
            result.append(
                {
                    "filename": item["filename"],
                    "content": item["content"],
                    "score": score,
                }
            )
        return result

