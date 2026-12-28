# RAG retrieval: find the document chunks most relevant
# to a question, using embeddings from a local model.

import logging          # prints what the code does (debugging)
import math             # square roots for the similarity formula
import os               # reads environment variables
from pathlib import Path  # modern folder/file handling

import requests         # HTTP requests to Ollama

logger = logging.getLogger(__name__)

# Where Ollama lives. Default: your machine.
# In Docker, the environment variable changes it, not the code.
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
# The model that converts text into vectors.
EMBED_MODEL = os.getenv("EMBED_MODEL", "nomic-embed-text")
# The folder with your knowledge documents.
DOCS_DIR = Path("docs")


def embed(text: str) -> list[float]:
    """Convert text into a vector of numbers (embedding).

    The numbers are the MEANING of the text in mathematical form.
    Similar meanings produce similar numbers, even with different words.
    """
    # Send the text to Ollama's embedding endpoint.
    response = requests.post(
        f"{OLLAMA_BASE_URL}/api/embed",
        json={"model": EMBED_MODEL, "input": text},
        timeout=60,  # wait maximum 60 seconds
    )
    # If Ollama answered with an error, crash loudly.
    # Never continue with garbage data.
    response.raise_for_status()
    # The answer contains a list of vectors; we take the first one.
    return response.json()["embeddings"][0]


def load_chunks() -> list[str]:
    """Split every document in docs/ into chunks by section.

    Why chunks? Retrieval must return the RELEVANT PART,
    not the whole document. Small pieces = precise answers.
    """
    chunks = []
    # Every markdown file in the docs folder.
    for path in DOCS_DIR.glob("*.md"):
        text = path.read_text(encoding="utf-8")
        # Split at each "## " heading: one chunk per section.
        # "Crop coefficient Kc", "Effective rain", etc.
        for section in text.split("\n## "):
            section = section.strip()
            # Skip titles and fragments: not knowledge.
            if len(section) > 40:
                chunks.append(section)
    logger.info("Loaded %d chunks", len(chunks))
    return chunks


def cosine_similarity(a: list[float], b: list[float]) -> float:
    """How similar two vectors are.

    1.0 = identical meaning. 0 = unrelated.
    It measures the ANGLE between the two vectors:
    small angle = similar meaning.
    """
    # Dot product: multiply matching numbers and add them.
    dot = sum(x * y for x, y in zip(a, b))
    # Length of each vector.
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(y * y for y in b))
    # Similarity = dot product / (length a * length b).
    return dot / (norm_a * norm_b)


def retrieve(question: str, top_k: int = 2) -> list[tuple[float, str]]:
    """Return the top_k chunks most relevant to the question."""
    # 1. The question becomes a vector.
    question_vector = embed(question)
    # 2. Every chunk becomes a vector and gets a similarity score.
    scored = [
        (cosine_similarity(question_vector, embed(chunk)), chunk)
        for chunk in load_chunks()
    ]
    # 3. Sort by score, highest first.
    scored.sort(reverse=True)
    # 4. Return only the best ones (default: 2).
    return scored[:top_k]