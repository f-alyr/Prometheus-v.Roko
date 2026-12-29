"""Minimal cognitive operators."""

from micro_cognitive_engine.operators.association import AssociationOperator
from micro_cognitive_engine.operators.cognitive_recognition import CognitiveRecognitionOperator
from micro_cognitive_engine.operators.input import InputOperator
from micro_cognitive_engine.operators.interpretation import InterpretationOperator
from micro_cognitive_engine.operators.pattern_recognition import PatternRecognitionOperator
from micro_cognitive_engine.operators.response import ResponseOperator
from micro_cognitive_engine.operators.transformation import TransformationOperator

__all__ = [
    "AssociationOperator",
    "CognitiveRecognitionOperator",
    "InputOperator",
    "InterpretationOperator",
    "PatternRecognitionOperator",
    "ResponseOperator",
    "TransformationOperator",
]
