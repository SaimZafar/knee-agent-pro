"""Tiny retrieval over markdown notes in kb/ (TF-IDF). Each file: optional front matter with title and source."""
from pathlib import Path
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


class KB:
    def __init__(self, folder="kb"):
        self.docs = []
        for p in sorted(Path(folder).glob("*.md")):
            text, meta = p.read_text(encoding="utf-8"), {}
            if text.startswith("---"):
                _, fm, body = text.split("---", 2)
                for line in fm.strip().splitlines():
                    if ":" in line:
                        k, v = line.split(":", 1); meta[k.strip()] = v.strip()
                text = body.strip()
            self.docs.append({"id": p.stem, "title": meta.get("title", p.stem), "source": meta.get("source", "local note"), "text": text})
        self.vec = TfidfVectorizer(stop_words="english").fit([d["title"] + " " + d["text"] for d in self.docs]) if self.docs else None
        self.mat = self.vec.transform([d["title"] + " " + d["text"] for d in self.docs]) if self.docs else None

    def search(self, query, k=3):
        if not self.docs:
            return []
        s = cosine_similarity(self.vec.transform([query]), self.mat)[0]
        return [{"id": self.docs[i]["id"], "title": self.docs[i]["title"], "source": self.docs[i]["source"],
                 "snippet": self.docs[i]["text"][:700], "score": round(float(s[i]), 3)} for i in s.argsort()[::-1][:k] if s[i] > 0]
