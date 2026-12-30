"""The 0.8 public kernel never imports legacy linguistic operators."""
from micro_cognitive_engine.associative import AssociativeEngine, Answer

from .cycle import Cycle

__all__ = ["AssociativeEngine", "Answer", "Cycle"]


def __getattr__(name):
    # Compatibility for applications using the explicit 0.7 API.
    if name == "InputOperator":
        from micro_cognitive_engine.operators import InputOperator
        return InputOperator
    if name in ("CognitiveEngine","EngineConfig","EngineMetrics","MicroCognitiveEngine"):
        from micro_cognitive_engine import pipeline
        return getattr(pipeline,name)
    raise AttributeError(name)
