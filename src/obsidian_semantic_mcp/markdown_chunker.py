from __future__ import annotations

from dataclasses import dataclass


@dataclass(slots=True)
class ChunkDraft:
    content: str
    start_line: int
    end_line: int


@dataclass(slots=True)
class Paragraph:
    content: str
    start_line: int
    end_line: int


def _paragraphs(markdown_text: str) -> list[Paragraph]:
    lines = markdown_text.splitlines()
    paragraphs: list[Paragraph] = []

    buf: list[str] = []
    start_line = 1

    for idx, raw_line in enumerate(lines, start=1):
        if raw_line.strip() == "":
            if buf:
                paragraphs.append(
                    Paragraph(
                        content="\n".join(buf).strip(),
                        start_line=start_line,
                        end_line=idx - 1,
                    )
                )
                buf = []
            start_line = idx + 1
            continue

        if not buf:
            start_line = idx
        buf.append(raw_line)

    if buf:
        paragraphs.append(
            Paragraph(
                content="\n".join(buf).strip(),
                start_line=start_line,
                end_line=len(lines) if lines else 1,
            )
        )

    return [p for p in paragraphs if p.content]


def _split_long_text(content: str, max_chars: int, overlap: int) -> list[str]:
    if len(content) <= max_chars:
        return [content]

    chunks: list[str] = []
    start = 0
    step = max(1, max_chars - overlap)

    while start < len(content):
        end = min(len(content), start + max_chars)
        part = content[start:end].strip()
        if part:
            chunks.append(part)
        if end >= len(content):
            break
        start += step

    return chunks


def split_markdown_into_chunks(
    markdown_text: str,
    max_chunk_chars: int,
    chunk_overlap_chars: int,
) -> list[ChunkDraft]:
    if max_chunk_chars <= 0:
        raise ValueError("max_chunk_chars must be > 0")
    if chunk_overlap_chars < 0:
        raise ValueError("chunk_overlap_chars must be >= 0")
    if chunk_overlap_chars >= max_chunk_chars:
        raise ValueError("chunk_overlap_chars must be < max_chunk_chars")

    drafts: list[ChunkDraft] = []

    for p in _paragraphs(markdown_text):
        for sub in _split_long_text(p.content, max_chunk_chars, chunk_overlap_chars):
            drafts.append(
                ChunkDraft(content=sub, start_line=p.start_line, end_line=p.end_line)
            )

    return drafts
