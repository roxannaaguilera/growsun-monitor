# RAG generation: answer questions using retrieved document
# chunks as context. The LLM answers FROM the documents,
# not from its training memory.
import logging
import os

import requests

from src.rag.retriever import retrieve

logger = logging.getLogger(__name__)

OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.2:3b")


def answer_question(question: str, language: str = "en") -> dict:
    """Retrieve relevant chunks and generate a grounded answer."""
    # 1. Retrieval: the 2 chunks closest in meaning to the question.
    chunks = retrieve(question, top_k=2)
    # 2. Build the context block the LLM is allowed to use.
    context = "\n\n".join(chunk for _score, chunk in chunks)

    # 3. Generation: strict instruction, answer only from context.
    prompt = f"""Answer the question using ONLY the context below.
If the context does not contain the answer, say so.
Write in {language}. Maximum 80 words.

Context:
{context}

Question: {question}

Answer:"""

    response = requests.post(
        f"{OLLAMA_BASE_URL}/api/generate",
        json={
            "model": OLLAMA_MODEL,
            "prompt": prompt,
            "stream": False,
            "options": {"temperature": 0.2},
        },
        timeout=120,
    )
    response.raise_for_status()
    text = response.json()["response"].strip()
    logger.info("RAG answer generated from %d chunks", len(chunks))

    # Return the answer AND its sources, so anyone can verify it.
    return {
        "answer": text,
        "sources": [
            {"score": round(score, 3), "chunk": chunk[:120]}
            for score, chunk in chunks
        ],
    }