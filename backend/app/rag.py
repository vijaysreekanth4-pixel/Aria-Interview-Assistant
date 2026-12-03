"""RAG: one FAISS index per interview, built from the resume, the job description and the
interview knowledge base. Aria retrieves from it before every question and every evaluation."""
import json
import re
from pathlib import Path

import faiss
import numpy as np
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

from .config import settings
from .llm import embeddings

_splitter = RecursiveCharacterTextSplitter(chunk_size=700, chunk_overlap=100)


def _kb_sections() -> list[tuple[str, str]]:
    """Knowledge base: '## Skill' sections of interview guidance and model-answer points."""
    text = settings.KNOWLEDGE_FILE.read_text(encoding="utf-8") if settings.KNOWLEDGE_FILE.exists() else ""
    parts = re.split(r"^## ", text, flags=re.M)[1:]
    return [(p.split("\n", 1)[0].strip(), p.split("\n", 1)[1].strip() if "\n" in p else "") for p in parts]


def _relevant_kb(skills: list[str], domain: str = "") -> list[Document]:
    docs, wanted = [], [s.lower() for s in skills] + ["communication", "problem solving", "behavioral", f"domain: {domain.lower()}"]
    for title, body in _kb_sections():
        t = title.lower()
        if any(w in t or t in w for w in wanted):
            docs.append(Document(page_content=f"{title}\n{body}", metadata={"source": "knowledge", "skill": title}))
    return docs


class FaissStore:
    """Tiny FAISS vector store (cosine similarity) persisted to disk."""

    def __init__(self, index, docs: list[Document]):
        self.index, self.docs = index, docs

    @classmethod
    def build(cls, docs: list[Document]) -> "FaissStore":
        vecs = np.array(embeddings().embed_documents([d.page_content for d in docs]), dtype="float32")
        faiss.normalize_L2(vecs)
        index = faiss.IndexFlatIP(vecs.shape[1])
        index.add(vecs)
        return cls(index, docs)

    def save(self, folder: Path) -> None:
        folder.mkdir(parents=True, exist_ok=True)
        faiss.write_index(self.index, str(folder / "index.faiss"))
        (folder / "docs.json").write_text(json.dumps([{"text": d.page_content, "meta": d.metadata} for d in self.docs]), encoding="utf-8")

    @classmethod
    def load(cls, folder: Path) -> "FaissStore":
        index = faiss.read_index(str(folder / "index.faiss"))
        docs = [Document(page_content=d["text"], metadata=d["meta"]) for d in json.loads((folder / "docs.json").read_text(encoding="utf-8"))]
        return cls(index, docs)

    def search(self, query: str, k: int = 6) -> list[Document]:
        q = np.array([embeddings().embed_query(query)], dtype="float32")
        faiss.normalize_L2(q)
        _, ids = self.index.search(q, min(k, len(self.docs)))
        return [self.docs[i] for i in ids[0] if i >= 0]


def _folder(interview_id: int) -> Path:
    return settings.FAISS_DIR / f"interview_{interview_id}"


def build_index(interview_id: int, resume: str, job_title: str, job_description: str, skills: list[str], domain: str = "") -> None:
    docs = [Document(page_content=c, metadata={"source": "resume"}) for c in _splitter.split_text(resume)]
    jd = f"Domain: {domain}\nRole: {job_title}\nSkills: {', '.join(skills)}\n{job_description}"
    docs += [Document(page_content=c, metadata={"source": "job"}) for c in _splitter.split_text(jd)]
    for d in _relevant_kb(skills, domain):
        docs += [Document(page_content=c, metadata=d.metadata) for c in _splitter.split_text(d.page_content)]
    FaissStore.build(docs).save(_folder(interview_id))


def retrieve(interview_id: int, query: str, k: int = 6) -> str:
    folder = _folder(interview_id)
    if not (folder / "index.faiss").exists() and not _rebuild(interview_id):
        return ""
    hits = FaissStore.load(folder).search(query, k)
    return "\n---\n".join(f"[{d.metadata.get('source')}{(': ' + d.metadata['skill']) if d.metadata.get('skill') else ''}]\n{d.page_content}" for d in hits)


def _rebuild(interview_id: int) -> bool:
    """Free hosting wipes the disk on restart: rebuild the index from the resume and job saved in the database."""
    from .db import SessionLocal
    from .models import Interview
    with SessionLocal() as db:
        iv = db.get(Interview, interview_id)
        if not iv or not iv.job:
            return False
        build_index(iv.id, iv.resume_text, iv.job.title, iv.job.description, iv.job.skills or [], getattr(iv.job, "domain", "") or "")
    return (_folder(interview_id) / "index.faiss").exists()


def delete_index(interview_id: int) -> None:
    folder = _folder(interview_id)
    for f in folder.glob("*"):
        f.unlink()
    if folder.exists():
        folder.rmdir()
