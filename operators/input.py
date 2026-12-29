from __future__ import annotations

from dataclasses import dataclass

from micro_cognitive_engine.core.models import CognitiveObject


@dataclass(frozen=True, slots=True)
class TextChunk:
    raw_text: str
    char_start: int
    char_end: int


class InputOperator:
    """Converts raw text documents into initial cognitive objects."""

    def __init__(self, max_chunk_chars: int = 1_000, source: str = "input") -> None:
        if max_chunk_chars < 1:
            raise ValueError("max_chunk_chars must be greater than zero")
        self.max_chunk_chars = max_chunk_chars
        self.source = source

    def run(self, value: str) -> list[CognitiveObject]:
        chunks = self._chunk_document(value)
        return [
            CognitiveObject(
                raw_text=chunk.raw_text,
                normalized_text=self._normalize_spaces(chunk.raw_text),
                metadata={
                    "source": self.source,
                    "chunk_index": index,
                    "char_start": chunk.char_start,
                    "char_end": chunk.char_end,
                    **({"continued_start": True} if index and
                       chunk.char_start - chunks[index-1].char_end < 2 and
                       not chunks[index-1].raw_text.endswith((".", ";", "!", "?")) else {}),
                    **({"continued_end": True} if index+1 < len(chunks) and
                       chunks[index+1].char_start - chunk.char_end < 2 and
                       not chunk.raw_text.endswith((".", ";", "!", "?")) else {}),
                },
            )
            for index, chunk in enumerate(chunks)
        ]

    def _chunk_document(self, value: str) -> list[TextChunk]:
        chunks: list[TextChunk] = []

        for paragraph in self._paragraphs(value):
            chunks.extend(self._split_by_length(paragraph))

        return chunks

    def _paragraphs(self, value: str) -> list[TextChunk]:
        paragraphs: list[TextChunk] = []
        paragraph_start: int | None = None
        paragraph_end: int | None = None
        offset = 0

        for line in value.splitlines(keepends=True):
            line_start = offset
            line_end = offset + len(line)
            offset = line_end

            if line.strip():
                if paragraph_start is None:
                    paragraph_start = line_start
                paragraph_end = line_end
                continue

            if paragraph_start is not None and paragraph_end is not None:
                paragraphs.append(self._trim_span(value, paragraph_start, paragraph_end))
                paragraph_start = None
                paragraph_end = None

        if paragraph_start is not None and paragraph_end is not None:
            paragraphs.append(self._trim_span(value, paragraph_start, paragraph_end))

        return [paragraph for paragraph in paragraphs if paragraph.raw_text]

    def _split_by_length(self, chunk: TextChunk) -> list[TextChunk]:
        if len(chunk.raw_text) <= self.max_chunk_chars:
            return [chunk]

        chunks: list[TextChunk] = []
        cursor = 0
        raw_text = chunk.raw_text

        while cursor < len(raw_text):
            while cursor < len(raw_text) and raw_text[cursor].isspace():
                cursor += 1

            if cursor >= len(raw_text):
                break

            limit = min(cursor + self.max_chunk_chars, len(raw_text))
            split_at = limit

            if limit < len(raw_text):
                whitespace_index = self._last_whitespace_index(raw_text, cursor, limit + 1)
                if whitespace_index > cursor:
                    split_at = whitespace_index

            raw_piece = raw_text[cursor:split_at]
            if raw_piece:
                chunks.append(
                    TextChunk(
                        raw_text=raw_piece,
                        char_start=chunk.char_start + cursor,
                        char_end=chunk.char_start + split_at,
                    )
                )

            cursor = split_at

        return chunks

    @staticmethod
    def _trim_span(value: str, start: int, end: int) -> TextChunk:
        while start < end and value[start].isspace():
            start += 1
        while end > start and value[end - 1].isspace():
            end -= 1
        return TextChunk(raw_text=value[start:end], char_start=start, char_end=end)

    @staticmethod
    def _normalize_spaces(value: str) -> str:
        return " ".join(value.strip().split())

    @staticmethod
    def _last_whitespace_index(value: str, start: int, end: int) -> int:
        for index in range(end, start, -1):
            if value[index - 1].isspace():
                return index - 1
        return -1
