"""Transform step of the Nimbus ingest pipeline: clean Markdown and cut it into chunks."""
from __future__ import annotations

import re
from dataclasses import dataclass

HTML_COMMENT = re.compile(r"<!--.*?-->", re.DOTALL)
GLOSSARY = re.compile(r"\{\{<\s*glossary_tooltip\s+(.*?)>\}\}", re.DOTALL)
SHORTCODE = re.compile(r"\{\{[<%].*?[%>]\}\}", re.DOTALL)
LINK = re.compile(r"\[([^\]]+)\]\([^)]+\)")
ATTRIBUTE = re.compile(r'(\w+)="([^"]*)"')
HEADING = re.compile(r"^#{2,4}\s+(.+)$", re.MULTILINE)
MANY_BLANK_LINES = re.compile(r"\n{3,}")


@dataclass
class Chunk:
    """One piece of a document, ready to be embedded."""
    index: int
    content: str
    word_count: int


def _glossary_text(match: re.Match) -> str:
    """Return the visible text of a glossary_tooltip shortcode."""
    attrs = dict(ATTRIBUTE.findall(match.group(1)))
    return attrs.get("text") or attrs.get("term_id", "")


def clean_markdown(text: str) -> str:
    """Remove website-only syntax and keep the readable text."""
    text = HTML_COMMENT.sub("", text)
    text = GLOSSARY.sub(_glossary_text, text)
    text = SHORTCODE.sub("", text)
    text = LINK.sub(r"\1", text)
    text = MANY_BLANK_LINES.sub("\n\n", text)
    return text.strip()


def split_sections(text: str) -> list[tuple[str, str]]:
    """Split text at ## to #### headings into (heading, body) pairs."""
    sections: list[tuple[str, str]] = []
    heading = ""
    last_end = 0
    for match in HEADING.finditer(text):
        body = text[last_end:match.start()].strip()
        if body:
            sections.append((heading, body))
        heading = match.group(1).strip()
        last_end = match.end()
    tail = text[last_end:].strip()
    if tail:
        sections.append((heading, tail))
    return sections


def chunk_document(title: str, text: str, max_words: int = 200, overlap: int = 40) -> list[Chunk]:
    """Cut a cleaned document into overlapping chunks of at most max_words words."""
    if overlap >= max_words:
        raise ValueError("overlap must be smaller than max_words")
    chunks: list[Chunk] = []
    for heading, body in split_sections(text):
        words = body.split()
        prefix = f"{title} > {heading}" if heading else title
        start = 0
        while start < len(words):
            window = words[start:start + max_words]
            content = f"{prefix}\n\n{' '.join(window)}"
            chunks.append(Chunk(index=len(chunks), content=content, word_count=len(window)))
            if start + max_words >= len(words):
                break
            start += max_words - overlap
    return chunks


if __name__ == "__main__":
    import logging

    from nimbus_ingest.extract import extract_all

    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    logging.getLogger("httpx").setLevel(logging.WARNING)

    docs = extract_all()
    total = 0
    for doc in docs:
        chunks = chunk_document(doc.title, clean_markdown(doc.text))
        total += len(chunks)
        print(f"{doc.title[:35]:35} {len(chunks):>4} chunks")
    print(f"\n{total} chunks in total")
    print("\nExample chunk:\n" + "-" * 60)
    print(chunk_document(docs[2].title, clean_markdown(docs[2].text))[1].content[:600])