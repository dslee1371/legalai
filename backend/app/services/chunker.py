import re
import uuid
from dataclasses import dataclass, field


@dataclass
class Chunk:
    chunk_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    document_id: str = ""
    article_title: str = ""
    content: str = ""
    chunk_index: int = 0


def chunk_legal_document(
    text: str,
    document_id: str,
    max_length: int = 1000,
    overlap: int = 200,
) -> list[Chunk]:
    articles = _split_by_articles(text)

    if not articles:
        return _split_by_length(text, document_id, max_length, overlap)

    chunks = []
    idx = 0
    for title, body in articles:
        full_text = f"{title}\n{body}".strip()

        if len(full_text) <= max_length:
            chunks.append(Chunk(
                document_id=document_id,
                article_title=title,
                content=full_text,
                chunk_index=idx,
            ))
            idx += 1
        else:
            sub_chunks = _split_by_length(full_text, document_id, max_length, overlap)
            for sc in sub_chunks:
                sc.article_title = title
                sc.chunk_index = idx
                idx += 1
                chunks.append(sc)

    return chunks


_ARTICLE_PATTERN = re.compile(r"(제\s*\d+\s*조[^\n]*)")


def _split_by_articles(text: str) -> list[tuple[str, str]]:
    parts = _ARTICLE_PATTERN.split(text)

    if len(parts) < 3:
        return []

    articles = []
    for i in range(1, len(parts), 2):
        title = parts[i].strip()
        body = parts[i + 1].strip() if i + 1 < len(parts) else ""
        articles.append((title, body))

    return articles


def _split_by_length(
    text: str,
    document_id: str,
    max_length: int,
    overlap: int,
) -> list[Chunk]:
    sentences = re.split(r"(?<=[.!?\n])\s+", text)
    chunks = []
    current = ""
    idx = 0

    for sentence in sentences:
        if len(current) + len(sentence) > max_length and current:
            chunks.append(Chunk(
                document_id=document_id,
                article_title="",
                content=current.strip(),
                chunk_index=idx,
            ))
            idx += 1
            overlap_text = current[-overlap:] if len(current) > overlap else current
            current = overlap_text + " " + sentence
        else:
            current = (current + " " + sentence).strip()

    if current.strip():
        chunks.append(Chunk(
            document_id=document_id,
            article_title="",
            content=current.strip(),
            chunk_index=idx,
        ))

    return chunks
