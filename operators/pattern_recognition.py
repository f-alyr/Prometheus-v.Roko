from __future__ import annotations

import re

from micro_cognitive_engine.core.models import CognitiveObject, Pattern


class PatternRecognitionOperator:
    """Detects simple linguistic patterns without model dependencies."""

    _definition_re = re.compile(
        r"\b(?P<subject>[A-Za-zÁÉÍÓÚÜÑáéíóúüñ0-9][^.;:\n]{0,80}?)\s+"
        r"(?P<marker>es|se\s+define\s+como)\s+"
        r"(?P<predicate>[^.;\n]{1,120})",
        re.IGNORECASE,
    )
    _causality_re = re.compile(
        r"\b(?P<cause>[A-Za-zÁÉÍÓÚÜÑáéíóúüñ0-9][^.;:\n]{0,80}?)\s+"
        r"(?P<marker>causa|produce|genera)\s+"
        r"(?P<effect>[^.;\n]{1,120})",
        re.IGNORECASE,
    )
    _contrast_re = re.compile(r"\b(pero|sin\s+embargo|aunque)\b", re.IGNORECASE)
    _bullet_re = re.compile(r"(?m)^\s*(?:[-*]|\d+[.)])\s+(?P<item>.+?)\s*$")
    _word_re = re.compile(r"\b[A-Za-zÁÉÍÓÚÜÑáéíóúüñ][\wÁÉÍÓÚÜÑáéíóúüñ'-]*\b")
    _instruction_re = re.compile(
        r"^\s*(implementa|crea|define|explica|lista|incluye|usa|evita|convierte|"
        r"detecta|genera|agrega|actualiza|no\s+uses|debe|debes)\b",
        re.IGNORECASE,
    )
    _question_start_re = re.compile(
        r"^\s*(qué|que|cómo|como|cuándo|cuando|dónde|donde|por\s+qué|porque|"
        r"cuál|cual|quién|quien|what|how|when|where|why|which|who)\b",
        re.IGNORECASE,
    )
    _stopwords = {
        "aunque",
        "como",
        "con",
        "cuando",
        "debe",
        "desde",
        "donde",
        "este",
        "esta",
        "esto",
        "para",
        "pero",
        "porque",
        "produce",
        "genera",
        "causa",
        "como",
        "that",
        "this",
        "with",
        "from",
        "into",
        "input",
        "text",
    }

    def run(self, value: CognitiveObject) -> CognitiveObject:
        text = value.raw_text
        normalized = value.normalized_text or self._normalize_spaces(text)
        patterns: list[Pattern] = []

        patterns.extend(self._definitions(text))
        patterns.extend(self._causalities(text))
        patterns.extend(self._contrasts(text))
        patterns.extend(self._enumerations(text, normalized))
        patterns.extend(self._questions(text, normalized))
        patterns.extend(self._instructions(text))
        patterns.extend(self._candidate_concepts(text))

        return value.enrich(patterns=value.patterns + tuple(patterns))

    def _definitions(self, text: str) -> list[Pattern]:
        patterns: list[Pattern] = []
        for match in self._definition_re.finditer(text):
            subject = self._clean(match.group("subject"))
            predicate = self._clean(match.group("predicate"))
            evidence = self._clean(match.group(0))
            if subject and predicate:
                patterns.append(
                    Pattern(
                        type="definition",
                        value=f"{subject} -> {predicate}",
                        evidence=(evidence,),
                        confidence=0.86 if "define" in match.group("marker").lower() else 0.78,
                        span=match.span(),
                        metadata={"subject": subject, "predicate": predicate},
                    )
                )
        return patterns

    def _causalities(self, text: str) -> list[Pattern]:
        patterns: list[Pattern] = []
        for match in self._causality_re.finditer(text):
            cause = self._clean(match.group("cause"))
            effect = self._clean(match.group("effect"))
            evidence = self._clean(match.group(0))
            if cause and effect:
                patterns.append(
                    Pattern(
                        type="causality",
                        value=f"{cause} -> {effect}",
                        evidence=(evidence,),
                        confidence=0.82,
                        span=match.span(),
                        metadata={"cause": cause, "effect": effect, "marker": match.group("marker")},
                    )
                )
        return patterns

    def _contrasts(self, text: str) -> list[Pattern]:
        return [
            Pattern(
                type="contrast",
                value=self._clean(match.group(0)).lower(),
                evidence=(self._clean(match.group(0)),),
                confidence=0.75,
                span=match.span(),
            )
            for match in self._contrast_re.finditer(text)
        ]

    def _enumerations(self, text: str, normalized: str) -> list[Pattern]:
        bullet_items = [self._clean(match.group("item")) for match in self._bullet_re.finditer(text)]
        bullet_items = [item for item in bullet_items if item]
        if len(bullet_items) >= 2:
            first = self._bullet_re.search(text)
            last = tuple(self._bullet_re.finditer(text))[-1]
            return [
                Pattern(
                    type="enumeration",
                    value=f"{len(bullet_items)} items",
                    evidence=tuple(bullet_items),
                    confidence=0.88,
                    span=(first.start(), last.end()) if first else None,
                    metadata={"style": "bullet"},
                )
            ]

        comma_items = [self._clean(item) for item in re.split(r",|\s+y\s+|\s+and\s+", normalized)]
        comma_items = [item for item in comma_items if item]
        if "," in normalized and len(comma_items) >= 3:
            return [
                Pattern(
                    type="enumeration",
                    value=f"{len(comma_items)} items",
                    evidence=tuple(comma_items[:8]),
                    confidence=0.68,
                    span=(0, len(text)),
                    metadata={"style": "inline"},
                )
            ]

        return []

    def _questions(self, text: str, normalized: str) -> list[Pattern]:
        if "?" not in text and not self._question_start_re.search(normalized):
            return []

        confidence = 0.9 if "?" in text else 0.7
        span = self._first_question_span(text)
        evidence = text[span[0] : span[1]] if span else normalized
        return [
            Pattern(
                type="question",
                value=self._clean(evidence),
                evidence=(self._clean(evidence),),
                confidence=confidence,
                span=span,
            )
        ]

    def _instructions(self, text: str) -> list[Pattern]:
        match = self._instruction_re.search(text)
        if not match:
            return []

        line_end = text.find("\n", match.start())
        end = len(text) if line_end == -1 else line_end
        evidence = self._clean(text[match.start() : end])
        return [
            Pattern(
                type="instruction",
                value=match.group(1).lower(),
                evidence=(evidence,),
                confidence=0.78,
                span=(match.start(), end),
            )
        ]

    def _candidate_concepts(self, text: str) -> list[Pattern]:
        patterns: list[Pattern] = []
        seen: set[str] = set()

        for match in self._word_re.finditer(text):
            token = match.group(0)
            normalized = token.lower()
            if len(normalized) < 4 or normalized in self._stopwords or normalized in seen:
                continue

            score = 0.46
            if token[:1].isupper():
                score += 0.12
            if "_" in token or "-" in token:
                score += 0.08

            seen.add(normalized)
            patterns.append(
                Pattern(
                    type="candidate_concept",
                    value=token,
                    evidence=(token,),
                    confidence=min(score, 0.7),
                    span=match.span(),
                )
            )

            if len(patterns) >= 8:
                break

        return patterns

    @staticmethod
    def _first_question_span(text: str) -> tuple[int, int] | None:
        question_index = text.find("?")
        if question_index == -1:
            return (0, len(text)) if text.strip() else None

        start = max(text.rfind(".", 0, question_index), text.rfind("\n", 0, question_index)) + 1
        while start < question_index and text[start].isspace():
            start += 1
        return (start, question_index + 1)

    @staticmethod
    def _normalize_spaces(text: str) -> str:
        return " ".join(text.strip().split())

    @staticmethod
    def _clean(text: str) -> str:
        return " ".join(text.strip().split())
