"""Embedding model lifecycle and batch encoding facade."""
from .ingestion import get_embedding_model, _encode_in_batches
__all__ = ["get_embedding_model", "_encode_in_batches"]
