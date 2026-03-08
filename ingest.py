# ingest.py
import uuid
from typing import List, Dict, BinaryIO
from config import index
from embeddings import embed_texts
from pypdf import PdfReader
from docx import Document

CHUNK_SIZE = 1000
CHUNK_OVERLAP = 200

def extract_text_from_pdf(file: BinaryIO) -> str:
    reader = PdfReader(file)
    return "\n".join(page.extract_text() or "" for page in reader.pages)

def extract_text_from_docx(file: BinaryIO) -> str:
    doc = Document(file)
    return "\n".join(p.text for p in doc.paragraphs)

def extract_text_from_txt(file: BinaryIO) -> str:
    return file.read().decode("utf-8", errors="ignore")

def chunk_text(text: str) -> List[str]:
    words = text.split()
    chunks = []
    start = 0
    while start < len(words):
        end = start + CHUNK_SIZE
        chunk = " ".join(words[start:end])
        chunks.append(chunk)
        start += CHUNK_SIZE - CHUNK_OVERLAP
    return chunks

def build_vectors(user_id: str, doc_id: str, chunks: List[str]) -> List[Dict]:
    embeddings = embed_texts(chunks)
    vectors = []
    for i, (chunk, emb) in enumerate(zip(chunks, embeddings)):
        vectors.append({
            "id": f"{user_id}_{doc_id}_chunk_{i}",
            "values": emb,
            "metadata": {
                "user_id": user_id,
                "doc_id": doc_id,
                "chunk_index": i,
                "text": chunk,
            },
        })
    return vectors

def ingest_uploaded_file(uploaded_file, user_id: str) -> str:
    filename = uploaded_file.name.lower()
    if filename.endswith(".pdf"):
        raw_text = extract_text_from_pdf(uploaded_file)
    elif filename.endswith(".docx"):
        raw_text = extract_text_from_docx(uploaded_file)
    else:
        raw_text = extract_text_from_txt(uploaded_file)

    doc_id = str(uuid.uuid4())
    chunks = chunk_text(raw_text)
    vectors = build_vectors(user_id, doc_id, chunks)
    index.upsert(vectors=vectors)
    return doc_id
