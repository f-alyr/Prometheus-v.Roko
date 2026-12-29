"""The 0.8 public kernel never imports legacy linguistic operators."""
from .associative import AssociativeEngine, Answer

__all__ = ["AssociativeEngine", "Answer"]


def __getattr__(name):
    # Compatibility for applications using the explicit 0.7 API.
    if name == "InputOperator":
        from .operators import InputOperator
        return InputOperator
    if name in ("CognitiveEngine","EngineConfig","EngineMetrics","MicroCognitiveEngine"):
        from . import pipeline
        return getattr(pipeline,name)
    raise AttributeError(name)
