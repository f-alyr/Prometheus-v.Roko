from __future__ import annotations

from typing import Protocol, TypeVar


InputT = TypeVar("InputT")
OutputT = TypeVar("OutputT")


class Operator(Protocol[InputT, OutputT]):
    """Small protocol for stateless cognitive operators."""

    def run(self, value: InputT) -> OutputT:
        """Transform an input value into an output value."""

