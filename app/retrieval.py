
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent.parent

DOCUMENTS = [
    "PROBLEM.md",
    "DESIGN.md",
    "DATA_SCHEMA.md",
    "DATA_CARD.md",
    "ADOPTION.md",
]


def load_documents():
    """Load project Markdown documents."""
    documents = []

    for filename in DOCUMENTS:
        file_path = PROJECT_ROOT / filename

        if file_path.exists():
            content = file_path.read_text(encoding="utf-8")
            documents.append({
                "source": filename,
                "content": content,
            })

    return documents


def split_documents(documents, chunk_size=500, overlap=100):
    """Split documents into smaller overlapping chunks."""
    chunks = []

    for document in documents:
        content = document["content"]

        start = 0
        while start < len(content):
            end = start + chunk_size

            chunks.append({
                "source": document["source"],
                "content": content[start:end],
            })

            start += chunk_size - overlap

    return chunks


def retrieve_documents(query, top_k=3):
    """Retrieve the most relevant document chunks."""
    documents = load_documents()
    chunks = split_documents(documents)

    query_words = set(query.lower().split())
    results = []

    for chunk in chunks:
        text = chunk["content"].lower()
        score = sum(1 for word in query_words if word in text)

        if score > 0:
            results.append({
                "source": chunk["source"],
                "content": chunk["content"],
                "score": score,
            })

    results.sort(key=lambda item: item["score"], reverse=True)

    return results[:top_k]
