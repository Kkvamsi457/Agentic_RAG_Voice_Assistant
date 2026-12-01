"""Agent routing public interface."""
from .agent import route, is_python_code_request, is_document_request, is_calculation_request, is_simple_conversation
__all__ = ["route", "is_python_code_request", "is_document_request", "is_calculation_request", "is_simple_conversation"]
